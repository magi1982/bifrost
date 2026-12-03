"""0.49 "Read only what Bifrost needs": state cache, subscribe_entities, registry events, nightly sync.

Demo data only. A fake WebSocket plays Home Assistant and records every frame Bifrost sends.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import types
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "bifrost" / "app"))

from demo import DemoClient  # noqa: E402

from bifrost_app import __version__  # noqa: E402
from bifrost_app.ha_client import HAClient  # noqa: E402
from bifrost_app.live import SCHEDULED, classify_origin, origin_of  # noqa: E402
from bifrost_app.service import BifrostService  # noqa: E402
from bifrost_app.statecache import StateCache, TrafficMeter, WantSet, origin_of_ctx  # noqa: E402
from bifrost_app.store import Store  # noqa: E402

ROOT = Path(__file__).parents[1]
T0 = 1_764_000_000.0


# --- a fake Home Assistant -------------------------------------------------------------------------
class FakeLive(DemoClient):
    """The demo household plus the 0.49 reads: one state, some registry entries, the stream with a list."""

    def __init__(self, now: datetime) -> None:
        super().__init__(now)
        self.full_reads = 0
        self.single: list[str] = []
        self.reg_reads: list[tuple] = []
        self.entries_reads: list[list[str]] = []
        self.extra_reg: list[dict] = []
        self.meter = TrafficMeter()

    def get_states(self):
        self.full_reads += 1
        return self.states

    def get_state(self, entity_id):
        self.single.append(entity_id)
        return next((dict(s) for s in self.states if s["entity_id"] == entity_id), None)

    def registries(self):
        self.reg_reads.append(("all",))
        r = super().registries()
        r["entities"] = r["entities"] + self.extra_reg
        return r

    def registry_parts(self, keys):
        self.reg_reads.append(tuple(keys))
        r = self.registries()
        self.reg_reads.pop()
        return {k: r[k] for k in keys}

    def entity_entries(self, ids):
        self.entries_reads.append(list(ids))
        regs = {e["entity_id"]: e for e in self.registries()["entities"]}
        self.reg_reads.pop()
        return {i: regs.get(i) for i in ids}

    def stream_state_changes(self, on_change, stop, on_connected=None, idle_seconds=30, on_registry=None, on_action=None, want=None, cache=None, on_seed=None):  # noqa: ARG002
        stop.wait()

    def add_entity(self, eid: str, name: str, state: str = "off", attrs: dict | None = None, disabled_by: str | None = None) -> None:
        self.extra_reg.append({"entity_id": eid, "platform": "zha", "area_id": "hallway", "disabled_by": disabled_by})
        if not disabled_by:  # HA has no state for a disabled entity
            self.states.append({"entity_id": eid, "state": state, "last_changed": self.now.isoformat(), "attributes": {"friendly_name": name, **(attrs or {})}})


def _svc(tmp_path: Path, name: str = "b.db") -> tuple[BifrostService, FakeLive]:
    client = FakeLive(datetime.now(UTC))
    svc = BifrostService(client, Store(str(tmp_path / name)), {"publish_entities": False})
    svc.scan()
    svc.want._debounce = 0
    return svc, client


def _new_event(svc: BifrostService, data: dict, event_type: str = "entity_registry_updated") -> None:
    svc.registry_event(event_type, data)
    if svc._registry_timer is not None:
        svc._registry_timer.cancel()  # the test applies at once instead of after REGISTRY_WAIT_S
    svc.apply_registry_events()


# --- a fake WebSocket for HAClient._stream_entities -------------------------------------------------
def comp(state: str, ts: float, ctx: object = "c0", attrs: dict | None = None) -> dict:
    return {"s": state, "a": attrs or {}, "c": ctx, "lc": ts}


class FakeWS:
    """Answers like HA's websocket_api: subscribe_entities → result, then one event with all states ("a")."""

    def __init__(self, states: dict[str, dict], stop: threading.Event) -> None:
        self.states = states
        self.stop = stop
        self.sent: list[dict] = []
        self.inbox: list[dict] = []
        self.subs: dict[int, set[str]] = {}
        self.steps: list = []
        self.hold_init = False  # keep back the full answer of the next subscription
        self.held: list[dict] = []
        self.sock = types.SimpleNamespace(settimeout=lambda s: None)
        self.last_size = 0

    def send_json(self, o: dict) -> None:
        self.sent.append(o)
        t = o.get("type")
        if t == "subscribe_entities":
            if self.hold_init:  # HA has not handled it yet
                self.held.append(o)
                return
            self.handle(o)
        elif t == "unsubscribe_events":
            self.subs.pop(o["subscription"], None)
            self.inbox.append({"id": o["id"], "type": "result", "success": True, "result": None})
        elif t in ("subscribe_events", "ping"):
            self.inbox.append({"id": o["id"], "type": "result" if t != "ping" else "pong", "success": True, "result": None})

    def handle(self, o: dict) -> None:
        ids = set(o["entity_ids"])
        self.subs[o["id"]] = ids
        self.inbox.append({"id": o["id"], "type": "result", "success": True, "result": None})
        self.inbox.append({"id": o["id"], "type": "event", "event": {"a": {e: self.states[e] for e in sorted(ids) if e in self.states}}})

    def release(self) -> None:
        self.hold_init = False
        for o in self.held:
            self.handle(o)
        self.held.clear()

    def recv_json(self) -> dict:
        if not self.inbox:
            if self.steps:
                self.steps.pop(0)(self)
            else:
                self.stop.set()
            raise TimeoutError
        m = self.inbox.pop(0)
        self.last_size = len(json.dumps(m))
        return m

    def close(self) -> None:
        pass

    def diff(self, eid: str, d: dict) -> None:
        """HA sends a change to every subscription that holds the entity."""
        for sid, ids in self.subs.items():
            if eid in ids:
                self.inbox.append({"id": sid, "type": "event", "event": {"c": {eid: d}}})


def _run_stream(ws: FakeWS, want: WantSet, cache: StateCache, stop: threading.Event) -> tuple[list, list]:
    c = HAClient("http://localhost:8123", "x")
    c._ws_open = lambda: ws
    changes: list = []
    seeds: list = []
    c.stream_state_changes(
        lambda eid, st, ts, origin="device", attrs=None: changes.append((eid, st, origin)),
        stop,
        want=want,
        cache=cache,
        on_seed=lambda eid, st, ts: seeds.append((eid, st)),
    )
    return changes, seeds


# --- 1. a registry event → one snapshot, status New, not in the subscription ----------------------
def test_registry_create_reads_one_snapshot_new_status_not_streamed(tmp_path):
    svc, client = _svc(tmp_path)
    full = client.full_reads
    client.add_entity("binary_sensor.motion_attic_new", "Attic motion", "off", {"device_class": "motion"})
    _new_event(svc, {"action": "create", "entity_id": "binary_sensor.motion_attic_new"})
    e = svc.snap.entities["binary_sensor.motion_attic_new"]
    assert client.single == ["binary_sensor.motion_attic_new"]  # exactly one snapshot
    assert client.full_reads == full  # no full scan
    assert client.reg_reads[-1] == ("all",) and len(client.entries_reads) == 1  # only the changed entry
    assert e.guess.status in ("included", "suggested")  # the guess would read it …
    assert e.status == "unknown" and e.new  # … but a new entity waits for the owner
    assert e.state == "off" and e.guess.category == "motion"
    assert "binary_sensor.motion_attic_new" not in svc._wanted_ids()
    # an update of the same entity (a rename) reads no second snapshot
    _new_event(svc, {"action": "update", "entity_id": "binary_sensor.motion_attic_new", "changes": {"name": "x"}})
    assert client.single == ["binary_sensor.motion_attic_new"]
    # a removed entity leaves the list; nothing is read
    _new_event(svc, {"action": "remove", "entity_id": "binary_sensor.motion_attic_new"})
    assert "binary_sensor.motion_attic_new" not in svc.snap.entities
    assert client.full_reads == full and len(client.single) == 1


def test_device_and_area_events_read_only_that_registry(tmp_path):
    svc, client = _svc(tmp_path)
    full, n = client.full_reads, len(client.reg_reads)
    _new_event(svc, {"action": "update", "device_id": "x"}, "device_registry_updated")
    _new_event(svc, {"action": "create", "area_id": "y"}, "area_registry_updated")
    _new_event(svc, {"action": "update", "floor_id": "z"}, "floor_registry_updated")
    assert client.reg_reads[n:] == [("devices",), ("areas",), ("floors",)]
    assert client.full_reads == full and client.single == []


def test_log_names_only_entities_found_for_the_first_time(tmp_path, caplog):
    svc, client = _svc(tmp_path)
    client.add_entity("binary_sensor.motion_attic_new", "Attic motion", "off", {"device_class": "motion"})
    with caplog.at_level("INFO", logger="bifrost_app.service"):
        _new_event(svc, {"action": "create", "entity_id": "binary_sensor.motion_attic_new"})
        svc.scan()  # still waiting – but not found for the first time
    logs = [r.getMessage() for r in caplog.records if "New entities waiting" in r.getMessage()]
    assert logs == ["New entities waiting for a look in Setup: binary_sensor.motion_attic_new"]


# --- 2. Activate → in, Off → out, the data stays ---------------------------------------------------
def test_activate_reads_live_off_stops_reading_data_stays(tmp_path):
    svc, client = _svc(tmp_path)
    client.add_entity("binary_sensor.motion_attic_new", "Attic motion", "off", {"device_class": "motion"})
    _new_event(svc, {"action": "create", "entity_id": "binary_sensor.motion_attic_new"})
    eid = "binary_sensor.motion_attic_new"
    svc.update_entity(eid, "included", "motion", None)
    assert eid in svc._wanted_ids()
    svc.store.add_event(datetime.now(UTC), eid, "Attic motion", "motion", "Activity", "on", kind="on")
    svc.update_entity(eid, "ignored", "motion", None)
    assert eid not in svc._wanted_ids()
    assert [x["entity_id"] for x in svc.store.events_since(datetime.now(UTC) - timedelta(hours=1))].count(eid) == 1
    assert svc.snap.entities[eid].status == "ignored"


def test_set_owner_activates_and_reads_live(tmp_path):
    svc, client = _svc(tmp_path)
    client.add_entity("device_tracker.tablet_new", "Tablet", "home", {"source_type": "router"})
    _new_event(svc, {"action": "create", "entity_id": "device_tracker.tablet_new"})
    assert "device_tracker.tablet_new" not in svc._wanted_ids()
    pid = svc.brain.people.save({"name": "Person C"}).id
    res = svc.set_owner("device_tracker.tablet_new", pid)
    assert res.get("switched_on") and "device_tracker.tablet_new" in svc._wanted_ids()


# --- 3. disabled in HA → never read, Setup text -----------------------------------------------------
def test_disabled_in_ha_is_never_read(tmp_path):
    svc, client = _svc(tmp_path)
    client.add_entity("binary_sensor.motion_cellar_off", "Cellar motion", disabled_by="user")
    _new_event(svc, {"action": "create", "entity_id": "binary_sensor.motion_cellar_off"})
    assert client.single == []
    e = svc.snap.entities["binary_sensor.motion_cellar_off"]
    assert e.info.disabled and e.info.disabled_by == "user"
    svc.update_entity("binary_sensor.motion_cellar_off", "included", "motion", None)
    assert "binary_sensor.motion_cellar_off" not in svc._wanted_ids()  # even when switched on in Bifrost
    svc.scan()  # the nightly sync does not read it either
    assert "binary_sensor.motion_cellar_off" not in client.single
    row = next(x for x in svc.entities_view()["entities"] if x["entity_id"] == "binary_sensor.motion_cellar_off")
    assert row["disabled_by"] == "user"
    html = (ROOT / "bifrost/app/bifrost_app/static/index.html").read_text(encoding="utf-8")
    assert 'se49_dis_by:"Deaktiviert von {by}"' in html and 'se49_dis_by:"Disabled by {by}"' in html


# --- 4. Suggested → in (setting off → not) -----------------------------------------------------------
def test_suggested_read_live_unless_setting_off(tmp_path):
    svc, _ = _svc(tmp_path)
    sug = next(k for k, e in svc.snap.entities.items() if e.status == "suggested" and not e.info.disabled and k.split(".")[0] not in ("person", "sun", "zone", "weather", "calendar", "vacuum"))
    assert sug in svc._wanted_ids()
    assert svc.traffic_cfg()["read_suggested"] is True  # default on
    svc.set_traffic({"read_suggested": False})
    assert sug not in svc._wanted_ids()
    svc.set_traffic({"read_suggested": True})
    assert sug in svc._wanted_ids()


def test_traffic_settings_are_validated(tmp_path):
    svc, _ = _svc(tmp_path)
    for bad in ({"read_suggested": "yes"}, {"full_sync_time": "25:00"}, {"full_sync_time": "3:30"}, {"other": 1}, [], {}):
        with pytest.raises(ValueError):
            svc.set_traffic(bad)
    v = svc.set_traffic({"full_sync_time": "02:45"})
    assert v["full_sync_time"] == "02:45" and v["mode"] == "live"
    assert set(v["read"]) == {"active", "suggested", "referenced"}


# --- 5. origin app / automation / device / timer as before ------------------------------------------
def test_origin_from_compressed_context_string_and_object():
    stop = threading.Event()
    ws = FakeWS({"light.kitchen": comp("off", T0, "c0")}, stop)
    ws.steps = [
        lambda w: w.diff("light.kitchen", {"+": {"s": "on", "lc": T0 + 1, "c": {"id": "c1", "user_id": "u1"}}}),  # app
        lambda w: w.diff("light.kitchen", {"+": {"s": "off", "lc": T0 + 2, "c": "c2"}}),  # same user again: only the id
        lambda w: w.diff("light.kitchen", {"+": {"s": "on", "lc": T0 + 3, "c": {"id": "c3", "parent_id": "p1", "user_id": None}}}),  # automation
        lambda w: w.diff("light.kitchen", {"+": {"s": "off", "lc": T0 + 4, "c": {"id": "c4", "parent_id": None}}}),  # device
        lambda w: w.diff("light.kitchen", {"+": {"a": {"brightness": 10}}}),  # attributes only: no change of state
    ]
    want = WantSet(lambda: {"light.kitchen"}, debounce_s=0)
    cache = StateCache()
    changes, seeds = _run_stream(ws, want, cache, stop)
    assert seeds == [("light.kitchen", "off")]
    assert [c[2] for c in changes] == ["app", "app", "automation", "device", "device"]
    assert cache.get("light.kitchen")["attributes"] == {"brightness": 10}
    # the same rule as the old state_changed stream
    for ctx in ({"id": "a"}, {"id": "a", "user_id": "u"}, {"id": "a", "parent_id": "p", "user_id": "u"}):
        msg = {"event": {"data": {"new_state": {"context": ctx}}}}
        assert origin_of_ctx({"parent_id": None, "user_id": None, **ctx}) == origin_of(msg)
    # a timer is a device change at the same minute each day – unchanged since 0.24
    assert classify_origin("device", "manual", scheduled=True) == SCHEDULED


def test_empty_list_is_never_sent_as_all_entities():
    stop = threading.Event()
    ws = FakeWS({"light.kitchen": comp("off", T0)}, stop)
    _run_stream(ws, WantSet(set, debounce_s=0), StateCache(), stop)
    assert not [o for o in ws.sent if o.get("type") == "subscribe_entities"]


# --- 6. no full scan from registry events, no /api/states in evaluate ------------------------------
def _go_live(svc: BifrostService) -> None:
    for eid in svc._wanted_ids():
        st = next((s for s in svc.client.states if s["entity_id"] == eid), None)
        if st:
            svc.cache.add(eid, {"s": st["state"], "a": st.get("attributes") or {}, "c": "c0", "lc": T0})
    svc.cache.ready = True
    svc.stream["connected"] = True


def test_evaluate_and_seed_read_the_cache_never_all_states(tmp_path):
    svc, client = _svc(tmp_path)
    _go_live(svc)
    full = client.full_reads
    for _ in range(3):
        svc.evaluate()
    svc._seed_edges()
    svc.entity_detail("binary_sensor.front_door")
    assert client.full_reads == full
    assert svc.snap.decision is not None


def test_second_start_uses_the_snapshot_not_all_states(tmp_path):
    svc, client = _svc(tmp_path, "s.db")
    assert client.full_reads == 1  # the very first start: one full read
    svc2 = BifrostService(FakeLive(datetime.now(UTC)), svc.store, {"publish_entities": False})
    svc2.scan()
    assert svc2.client.full_reads == 0 and svc2.client.single == []
    assert set(svc2.snap.entities) == set(svc.snap.entities)
    assert svc2.snap.entities["light.living_all"].info.name == "Living all lights"


def test_old_clients_keep_the_full_read(tmp_path):
    client = DemoClient(datetime.now(UTC))
    svc = BifrostService(client, Store(str(tmp_path / "o.db")), {"publish_entities": False})
    assert not svc._stream_mode()
    svc.scan()
    svc.evaluate()
    assert svc.traffic_view()["mode"] == "full"


# --- 7. the nightly sync finds missed entities -------------------------------------------------------
def test_nightly_sync_finds_missed_entities(tmp_path):
    svc, client = _svc(tmp_path)
    client.add_entity("binary_sensor.window_attic_new", "Attic window", "off", {"device_class": "window"})  # no event came
    svc._last_sync = datetime.now(UTC) - timedelta(days=1, hours=1)
    assert svc.sync_due()
    full = client.full_reads
    svc.scan()
    svc._mark_synced()
    assert client.full_reads == full and client.single == ["binary_sensor.window_attic_new"]
    e = svc.snap.entities["binary_sensor.window_attic_new"]
    assert e.new and e.status == "unknown"
    assert not svc.sync_due()


def test_sync_time_setting():
    class S:
        _last_sync = datetime(2026, 12, 2, 3, 31).astimezone()

        def traffic_cfg(self):
            return {"full_sync_time": "03:30"}

    from bifrost_app.svc_traffic import TrafficMixin

    s = S()
    nxt = TrafficMixin._next_sync(s, datetime(2026, 12, 2, 12, 0).astimezone())
    assert (nxt.day, nxt.hour, nxt.minute) == (3, 3, 30)
    s._last_sync = datetime(2026, 12, 2, 1, 0).astimezone()
    nxt = TrafficMixin._next_sync(s, datetime(2026, 12, 2, 2, 0).astimezone())
    assert (nxt.day, nxt.hour, nxt.minute) == (2, 3, 30)


# --- 8. a new subscription loses no event ------------------------------------------------------------
def test_rebuilding_the_subscription_loses_no_event():
    stop = threading.Event()
    states = {"binary_sensor.door_a": comp("off", T0), "binary_sensor.motion_b": comp("off", T0)}
    ws = FakeWS(states, stop)
    wanted = {"binary_sensor.door_a"}
    want = WantSet(lambda: set(wanted), debounce_s=0)

    def add_b(w: FakeWS) -> None:
        wanted.add("binary_sensor.motion_b")
        want.touch()
        w.hold_init = True  # HA handles the new subscription a moment later …

    def change_while_pending(w: FakeWS) -> None:
        states["binary_sensor.door_a"] = comp("on", T0 + 5)
        w.diff("binary_sensor.door_a", {"+": {"s": "on", "lc": T0 + 5}})  # … a change meanwhile: only the old one has it
        w.release()  # the new full answer already holds "on" – it must not count twice
        states["binary_sensor.door_a"] = comp("off", T0 + 7)
        w.diff("binary_sensor.door_a", {"+": {"s": "off", "lc": T0 + 7}})  # both subscriptions get this one

    def change_after(w: FakeWS) -> None:
        w.diff("binary_sensor.motion_b", {"+": {"s": "on", "lc": T0 + 9}})

    ws.steps = [add_b, lambda w: None, change_while_pending, lambda w: None, change_after]
    cache = StateCache()
    changes, seeds = _run_stream(ws, want, cache, stop)
    assert [(c[0], c[1]) for c in changes] == [("binary_sensor.door_a", "on"), ("binary_sensor.door_a", "off"), ("binary_sensor.motion_b", "on")]
    assert ("binary_sensor.motion_b", "off") in seeds  # the new entity starts without an edge
    subs = [o for o in ws.sent if o.get("type") == "subscribe_entities"]
    unsubs = [o for o in ws.sent if o.get("type") == "unsubscribe_events"]
    assert [s["entity_ids"] for s in subs] == [["binary_sensor.door_a"], ["binary_sensor.door_a", "binary_sensor.motion_b"]]
    assert unsubs and unsubs[0]["subscription"] == subs[0]["id"]  # the old one ends after the new one answered
    assert ws.sent.index(unsubs[0]) > ws.sent.index(subs[1])


def test_off_leaves_the_subscription_and_the_cache():
    stop = threading.Event()
    states = {"binary_sensor.door_a": comp("off", T0), "binary_sensor.motion_b": comp("off", T0)}
    ws = FakeWS(states, stop)
    wanted = {"binary_sensor.door_a", "binary_sensor.motion_b"}
    want = WantSet(lambda: set(wanted), debounce_s=0)

    def off_b(w: FakeWS) -> None:
        wanted.discard("binary_sensor.motion_b")
        want.touch()

    ws.steps = [off_b, lambda w: None, lambda w: w.diff("binary_sensor.motion_b", {"+": {"s": "on", "lc": T0 + 3}})]
    cache = StateCache()
    changes, _ = _run_stream(ws, want, cache, stop)
    assert cache.ids() == {"binary_sensor.door_a"} and want.current == {"binary_sensor.door_a"}
    assert changes == []  # HA sends nothing more for it (and an old frame would be ignored)


def test_debounce_waits_for_quiet():
    w = WantSet(lambda: {"a.b"}, debounce_s=2.0)
    w.force()
    w.current = set()
    w.touch()
    import time as _t

    now = _t.monotonic()
    assert w.due(now) is None  # still busy
    assert w.due(now + 2.1) == {"a.b"}
    assert w.due(now + 5) is None  # nothing new


def test_traffic_meter_per_minute():
    m = TrafficMeter()
    for i in range(60):
        m.add("stream", 512, now=1000 + i * 10)
    pm = m.per_minute(now=1600)
    assert pm["stream"]["frames"] == pytest.approx(6.0, abs=0.2)
    assert pm["stream"]["kb"] == pytest.approx(3.0, abs=0.2)


# --- web API and UI -----------------------------------------------------------------------------------
def test_traffic_api_and_ui_texts():
    web = (ROOT / "bifrost/app/bifrost_app/web.py").read_text(encoding="utf-8")
    assert '"/api/traffic": "traffic_view"' in web and '"/api/traffic": lambda svc, b: svc.set_traffic(b)' in web
    html = (ROOT / "bifrost/app/bifrost_app/static/index.html").read_text(encoding="utf-8")
    for key in ("tr49_title", "tr49_read_sug", "tr49_sync_time", "tr49_next", "f49_new"):
        assert len(re.findall(key + r':"', html)) == 2, key  # German and English


# --- release ------------------------------------------------------------------------------------------
def test_version_049_and_changelog():
    major, minor = (int(x) for x in __version__.split(".")[:2])
    assert (major, minor) >= (0, 49)
    cfg = (ROOT / "bifrost/config.yaml").read_text(encoding="utf-8")
    assert f'version: "{__version__}"' in cfg
    top = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.49.0] – 2026-12-03" in top
    assert top == (ROOT / "bifrost/CHANGELOG.md").read_text(encoding="utf-8")
    docs = (ROOT / "bifrost/DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.49" in docs and "### Neu in 0.49" in docs
