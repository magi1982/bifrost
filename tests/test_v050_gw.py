"""0.50 package P5: gateway health, gateways at one place, passive scan, traffic week, weekly full read,
backup of map and settings, demo cleanup. Example data only.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[1] / "bifrost" / "app"))

from test_v049_traffic import _svc  # noqa: E402

from bifrost_app import gwhealth as gwh  # noqa: E402
from bifrost_app import svc_backup  # noqa: E402
from bifrost_app.blehub import BleHub  # noqa: E402
from bifrost_app.bluetooth import Device, Tracker  # noqa: E402
from bifrost_app.service import PUSH_TOPICS  # noqa: E402
from bifrost_app.store import Store  # noqa: E402
from bifrost_app.traffichist import TrafficHistory  # noqa: E402
from bifrost_app.web import ThreadingHTTPServer, make_handler  # noqa: E402

ROOT = Path(__file__).parents[1]
HTML = ROOT / "bifrost/app/bifrost_app/static/index.html"
T0 = 1_764_000_000.0  # a fixed moment; the day boundaries are UTC
A, B, C = "AA:BB:CC:00:00:01", "AA:BB:CC:00:00:02", "AA:BB:CC:00:00:03"


# --- 18 · gateway health ---------------------------------------------------------------------------
def _run(h: gwh.GatewayHealth, last: dict[str, float], start: float, end: float, step: float = 60) -> list[str]:
    out, t = [], start
    while t <= end:
        out += h.tick({s: {"last": v if v <= t else t} for s, v in last.items()}, t)
        t += step
    return out


def test_health_counts_heard_time_and_gaps():
    h = gwh.GatewayHealth()
    t = T0 - T0 % 86400 + 3600  # 01:00 UTC
    for i in range(60):  # one hour: A always heard, B silent for the last 20 minutes
        now = t + i * 60
        h.tick({A: {"last": now}, B: {"last": now if i < 40 else t + 39 * 60}}, now)
    day = datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%d")
    a, b = h.days[A][day], h.days[B][day]
    assert a["seen"] == a["up"] == 59 * 60 and a["gaps"] == 0
    assert b["gaps"] == 1 and b["seen"] < b["up"] and b["long"] >= 15 * 60
    strip = h.strip(B, t + 3600)
    assert len(strip) == 7 and strip[-1]["day"] == day and 60 <= strip[-1]["pct"] < 80 and strip[0]["pct"] is None


def test_silence_push_once_per_gap_after_30_minutes():
    h = gwh.GatewayHealth()
    pushed = _run(h, {A: T0 + 10_000, B: T0}, T0, T0 + 3000)
    assert pushed == [B]  # once, after more than 30 minutes, never for A
    h.tick({A: {"last": T0 + 3060}, B: {"last": T0 + 3060}}, T0 + 3060)  # B is back
    assert B not in h.gap and B not in h.pushed
    assert _run(h, {A: T0 + 10_000, B: T0 + 3060}, T0 + 3120, T0 + 3120 + 1900) == [B]  # a new gap: a new push


def test_no_push_when_no_gateway_is_heard_at_all():
    h = gwh.GatewayHealth()
    assert _run(h, {A: T0, B: T0}, T0, T0 + 4000) == []  # the stream or the bridge is down, not a gateway
    assert all(d["up"] <= 180 for days in h.days.values() for d in days.values())  # only the first 2 minutes count


def test_health_keeps_7_days_and_survives_a_restart():
    h = gwh.GatewayHealth()
    for d in range(10):
        t = T0 + d * 86400
        h.tick({A: {"last": t}}, t)
        h.tick({A: {"last": t + 60}}, t + 60)
    assert len(h.days[A]) <= 7
    h2 = gwh.GatewayHealth(json.loads(json.dumps(h.data())))
    assert h2.days == h.days
    assert gwh.GatewayHealth({"days": "bad", "pairs": 5}).days == {}


# --- 19 · two gateways at one place -----------------------------------------------------------------
def _devices(rssi_a: float, diff: float, n: int, now: float) -> list[Device]:
    out = []
    for i in range(n):
        d = Device(f"11:22:33:44:55:{i:02X}", now)
        d.rssi = {A: rssi_a - i * 3, B: rssi_a - i * 3 + diff, C: -95.0 + i}
        d.seen = {A: now, B: now, C: now}
        out.append(d)
    return out


def test_two_gateways_that_hear_the_same_are_found():
    h = gwh.GatewayHealth()
    for k in range(25):
        h.pair_tick(_devices(-60, 1.5, 6, T0 + k), T0 + k)
    assert (A, B) in h.same_place()
    assert (A, C) not in h.same_place() and (B, C) not in h.same_place()
    assert h.same_place({frozenset((A, B))}) == []  # the map already shows them at one place


def test_pairs_need_enough_devices_and_ticks():
    h = gwh.GatewayHealth()
    for k in range(25):
        h.pair_tick(_devices(-60, 1.0, 4, T0 + k), T0 + k)  # only 4 common devices
    assert h.same_place() == []
    h = gwh.GatewayHealth()
    for k in range(10):
        h.pair_tick(_devices(-60, 1.0, 6, T0 + k), T0 + k)  # too few ticks
    assert h.same_place() == []


# --- 20 · passive scan ------------------------------------------------------------------------------
def test_passive_scanner_found_from_the_data():
    src = {A: {"kn": 400, "nm": 300}, B: {"kn": 500, "nm": 40}, C: {"kn": 300, "nm": 250}}
    assert gwh.passive_scanners(src) == [B]
    assert gwh.passive_scanners({**src, B: {"kn": 50, "nm": 0}}) == []  # too few adverts to say
    assert gwh.passive_scanners({A: {"kn": 400, "nm": 10}, B: {"kn": 400, "nm": 10}}) == []  # all low: no comparison


def test_tracker_counts_names_of_known_devices():
    tr = Tracker()
    adv = {"address": "11:22:33:44:55:66", "rssi": -60, "time": T0}
    tr.ingest([{**adv, "source": A, "name": "Example tag"}], T0)
    tr.ingest([{**adv, "source": B}, {**adv, "source": B}], T0 + 1)
    assert tr.sources[A]["kn"] == 1 and tr.sources[A]["nm"] == 1
    assert tr.sources[B]["kn"] == 2 and tr.sources[B]["nm"] == 0


def test_blehub_view_has_week_passive_and_close(tmp_path):
    hub = BleHub(Store(str(tmp_path / "h.db")))
    now = T0
    hub.tracker.ingest([{"address": "11:22:33:44:55:66", "rssi": -60, "time": now, "source": A, "name": "Tag"}], now)
    hub.health_tick(now)
    hub.health_tick(now + 60)
    v = hub.view([], {}, now + 60)
    s = v["scanners"][0]
    assert len(s["week"]) == 7 and s["passive"] is False and v["close"] == []
    hub.persist(now + 400)
    hub2 = BleHub(hub.store)
    assert hub2.health.days == hub.health.days


def test_gateway_push_topic_and_texts(tmp_path):
    assert "gateways" in PUSH_TOPICS
    svc, client = _svc(tmp_path)
    assert svc.push_topics()["gateways"] is True
    assert svc.set_push_topic({"topic": "gateways", "on": False})["topics"]["gateways"] is False
    svc.store.set_value("notify_target", "mobile_app_example_phone")
    assert svc.send_notification("x", topic="gateways") is False  # switched off: no push
    html = HTML.read_text(encoding="utf-8")
    for key in ("nt48_gateways", "nt48_gateways_d", "gw50_week", "gw50_x", "gw50_read", "gw50_close", "gw50_passive"):
        assert len(re.findall(key + r':"', html)) == 2, key  # German and English
    assert '"sources","gateways"]' in html


# --- 26 · traffic week --------------------------------------------------------------------------------
def test_traffic_hours_and_bytes():
    h = TrafficHistory()
    t = T0 - T0 % 3600
    h.roll(t, total_bytes=1000)
    for i in range(30):
        h.note("sensor.example_power", t + i)
    h.roll(t + 3600, total_bytes=1000 + 50 * 1024)
    v = h.view(t + 3600)
    assert v["hours"] == [{"t": int(t), "events": 30, "kb": 50}]
    h2 = TrafficHistory(json.loads(json.dumps(h.data())))
    assert h2.hours == h.hours


def test_chatty_sensor_found_against_its_usual_rate():
    h = TrafficHistory()
    t = T0 - T0 % 600
    for slot in range(8):  # usual: 10 changes per 10 minutes
        for i in range(10):
            h.note("sensor.example_power", t + slot * 600 + i)
    assert h.view(t + 8 * 600)["chatty"] == []
    for i in range(120):  # now 12 per minute
        h.note("sensor.example_power", t + 8 * 600 + i)
    h.roll(t + 9 * 600 + 1)
    c = h.view(t + 9 * 600 + 1)["chatty"]
    assert c and c[0]["entity_id"] == "sensor.example_power" and c[0]["per_min"] == 12.0 and c[0]["usual"] is not None
    assert h.view(t + 9 * 600 + 4000)["chatty"] == []  # shown for one hour


def test_sudden_rise_of_all_messages():
    h = TrafficHistory()
    t = T0 - T0 % 3600
    for hr in range(26):
        n = 2000 if hr == 25 else 100
        for i in range(n):
            h.note(f"sensor.example_{i % 50}", t + hr * 3600 + i)
    h.roll(t + 26 * 3600)
    r = h.view(t + 26 * 3600)["rise"]
    assert r and r["events"] == 2000 and r["usual"] == 100


def test_traffic_view_has_week_and_sweep(tmp_path):
    svc, client = _svc(tmp_path)
    svc.on_state_changed("binary_sensor.motion_hallway", "on", datetime.now(UTC))
    svc.traffic_tick()
    v = svc.traffic_view()
    assert "hours" in v["week"] and "chatty" in v["week"] and v["last_sweep"]  # the first full read counts as a sweep
    html = HTML.read_text(encoding="utf-8")
    for key in ("tr50_week", "tr50_x", "tr50_y", "tr50_read", "tr50_chatty", "tr50_rise", "tr50_sweep"):
        assert len(re.findall(key + r':"', html)) == 2, key


# --- 27 · weekly full read for entities without a registry entry --------------------------------------
def test_weekly_sweep_finds_state_only_entities(tmp_path):
    svc, client = _svc(tmp_path)
    client.states.append({"entity_id": "binary_sensor.yaml_example", "state": "off", "last_changed": client.now.isoformat(), "attributes": {"friendly_name": "YAML example"}})
    svc._last_sync = datetime.now(UTC) - timedelta(days=1, hours=1)
    full = client.full_reads
    svc._sweep_ok = True
    svc.scan()  # the last sweep was the first start: not due
    assert client.full_reads == full and "binary_sensor.yaml_example" not in svc.snap.entities
    svc.store.set_value("last_states_sweep", (datetime.now(UTC) - timedelta(days=8)).isoformat())
    svc._sweep_ok = False
    svc.scan()  # due, but not the nightly sync ("Scan now"): no full read
    assert client.full_reads == full
    svc._sweep_ok = True
    svc.scan()
    assert client.full_reads == full + 1
    e = svc.snap.entities["binary_sensor.yaml_example"]
    assert e.new and e.status == "unknown"
    assert not svc.sweep_due() and svc.traffic_view()["sweep_added"] == 1
    svc.scan()  # once a week at most
    assert client.full_reads == full + 1


# --- 28 · backup of map and settings -------------------------------------------------------------------
def _settings_svc(tmp_path, name="k.db"):
    svc, client = _svc(tmp_path, name)
    svc.brain.people.save({"name": "Person A"})
    svc.store.set_value("notify_target", "mobile_app_example_phone")
    svc.set_push_topic({"topic": "gateways", "on": False})
    svc.store.set_override("binary_sensor.motion_hallway", "included", "motion", None)
    svc.store.put_obj("model", "evidence", {"learned": True})  # learned: never in the backup
    return svc


def test_backup_roundtrip(tmp_path):
    src = _settings_svc(tmp_path)
    b = json.loads(json.dumps(src.export_backup()))
    assert b["kind"] == "backup" and b["house"]["kind"] == "house"
    st = b["settings"]
    assert "evidence" not in st["objects"].get("model", {}) and st["values"]["notify_target"] == "mobile_app_example_phone"
    dst, _ = _svc(tmp_path, "d.db")
    r = dst.import_backup(b)
    assert r["restart"] is True and r["settings"]["sensors"] >= 1
    assert [p.name for p in dst.brain.people.all()] == ["Person A"]
    assert dst.push_topics()["gateways"] is False and dst.store.get_value("notify_target") == "mobile_app_example_phone"
    assert dst.store.get_overrides()["binary_sensor.motion_hallway"]["status"] == "included"
    assert "notify_target" not in json.loads(dst.store.get_value(svc_backup.BEFORE_KEY))["values"]  # the copy before the restore


@pytest.mark.parametrize(
    "bad",
    [
        {"kind": "other"},
        {"kind": "backup", "settings": []},
        {"kind": "backup", "settings": {"objects": {"secrets": {"x": {}}}}},
        {"kind": "backup", "settings": {"objects": {"model": {"evidence": {}}}}},
        {"kind": "backup", "settings": {"objects": {"person": {"a": "not a dict"}}}},
        {"kind": "backup", "settings": {"objects": {"person": {"a\n": {}}}}},
        {"kind": "backup", "settings": {"objects": {"person": {"a": {"x": "y" * 300_000}}}}},
        {"kind": "backup", "settings": {"values": {"ha_token": "x"}}},
        {"kind": "backup", "settings": {"values": {"notify_target": 5}}},
        {"kind": "backup", "settings": {"overrides": {"../etc": {"status": "included"}}}},
        {"kind": "backup", "settings": {"overrides": {"light.x": {"status": "root"}}}},
        {"kind": "backup", "settings": {"overrides": {"light.x": {"status": "included", "category": "<script>"}}}},
        {"kind": "backup", "settings": {}, "house": {"kind": "other"}},
    ],
)
def test_backup_import_rejects_and_writes_nothing(tmp_path, bad):
    svc, _ = _svc(tmp_path)
    before = svc.store.get_overrides()
    with pytest.raises(ValueError):
        svc.import_backup(bad)
    assert svc.store.get_value(svc_backup.BEFORE_KEY) is None and svc.store.get_overrides() == before


def test_backup_import_takes_a_house_export_too(tmp_path):
    svc, _ = _svc(tmp_path)
    r = svc.import_backup({"kind": "house", "floors": {}})
    assert r["settings"] is None and r["house"]["floors"] == []


class _BkSvc:
    def export_backup(self):
        return {"kind": "backup"}

    def import_backup(self, b):
        return {"got": b.get("kind")}


def test_backup_routes_need_the_request_header_and_limit_the_size():
    from bifrost_app import web

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(_BkSvc(), True))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        with urllib.request.urlopen(url + "/api/backup") as r:
            assert json.loads(r.read())["kind"] == "backup"
        data = json.dumps({"kind": "backup"}).encode()
        req = urllib.request.Request(url + "/api/backup/import", data=data, headers={"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 403
        req = urllib.request.Request(url + "/api/backup/import", data=data, headers={"Content-Type": "application/json", "X-Bifrost-Request": "1"})
        with urllib.request.urlopen(req) as r:
            assert json.loads(r.read()) == {"got": "backup"}
    finally:
        httpd.shutdown()
    assert web.MAX_BODY < web.BACKUP_BODY <= 32_000_000
    src = (ROOT / "bifrost/app/bifrost_app/web.py").read_text(encoding="utf-8")
    assert 'if route == "/api/backup/import"' in src
    html = HTML.read_text(encoding="utf-8")
    for key in ("bk50_title", "bk50_hint", "bk50_dl", "bk50_up", "bk50_done", "bk50_bad"):
        assert len(re.findall(key + r':"', html)) == 2, key


# --- 29 · demo data --------------------------------------------------------------------------------------
def test_demo_history_stops_at_now(tmp_path):
    import demo

    svc = demo.build(str(tmp_path / "demo.db"))
    now = datetime.now(UTC)
    last_ev = svc.store._db.execute("SELECT MAX(ts) FROM events").fetchone()[0]
    last_dec = svc.store._db.execute("SELECT MAX(ts) FROM decisions").fetchone()[0]
    assert datetime.fromisoformat(last_ev) <= now + timedelta(seconds=5)
    assert datetime.fromisoformat(last_dec) <= now + timedelta(seconds=5)
    first = svc.store._db.execute("SELECT MIN(ts) FROM events").fetchone()[0]
    assert now - datetime.fromisoformat(first) >= timedelta(days=25)  # still about 4 weeks


def test_demo_room_names_follow_the_language(monkeypatch):
    import demo

    monkeypatch.setattr(demo, "DEMO_LANG", "de")
    reg = demo.DemoClient(datetime.now(UTC)).registries()
    names = {a["area_id"]: a["name"] for a in reg["areas"]}
    assert names["hallway"] == "Flur" and names["kitchen"] == "Küche" and names["living"] == "Wohnzimmer"
    assert {f["name"] for f in reg["floors"]} == {"Aussenbereich", "Erdgeschoss", "Obergeschoss"}
    assert demo.DemoClient(datetime.now(UTC)).get_config()["language"] == "de"
    monkeypatch.setattr(demo, "DEMO_LANG", "en")
    reg = demo.DemoClient(datetime.now(UTC)).registries()
    assert {a["name"] for a in reg["areas"]} >= {"Hallway", "Kitchen"} and "Ground floor" in {f["name"] for f in reg["floors"]}
    assert demo.DemoClient(datetime.now(UTC)).get_config()["language"] == "en"


def test_demo_server_defaults_to_german_names():
    src = (ROOT / "tools/demo_server.py").read_text(encoding="utf-8")
    assert 'os.environ.setdefault("BIFROST_DEMO_LANG", "de")' in src


def test_demo_german_build_places_gateways(tmp_path, monkeypatch):
    import demo

    monkeypatch.setattr(demo, "DEMO_LANG", "de")
    svc = demo.build(str(tmp_path / "de.db"))
    demo.demo_bluetooth(svc)
    floors = {f["name"] for f in svc.live_view()["floors"]}
    assert "Erdgeschoss" in floors and "Ground floor" not in floors
