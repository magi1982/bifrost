"""0.48 package B: true sleep at night, people not devices, doors on the 24 h bar, guest mode and house type gone,
calm sensor suggestions, pets yes/no, "New" and "Archive" for events, the 3 percentages as one chart."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from bifrost_app import blocks, gridloc
from bifrost_app.brain import Brain
from bifrost_app.engine import ASLEEP, HOME, UNKNOWN, Decision
from bifrost_app.store import Store

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")


def _p(home, asleep, away):
    return {"home": home, "asleep": asleep, "away": away, "source": "evidence"}


def _local(hour: int) -> datetime:
    return datetime.now().astimezone().replace(hour=hour, minute=0, second=0, microsecond=0).astimezone(UTC)


# --- the cause of "nobody asleep last night" -------------------------------------------------------------------
def test_asleep_when_the_learned_scale_is_less_sure_somebody_is_home():
    # real night: p(home) 75 % from the learned scale, sleep likely 85 % → 11 / 64 / 25. Before 0.48 "asleep" needed
    # 64 ≥ 70 and the whole night stayed "home" (all green). Now the share of the people home counts: 64 / 75 = 85 %.
    prob = _p(11, 64, 25)
    d = Brain._derive_sleep(Decision(HOME, 75, ["Phone A is home"]), prob)
    assert d.state == ASLEEP
    assert Brain._apply_certainty(d, prob).state == ASLEEP  # somebody there: 75 % ≥ 70 %
    assert Brain._apply_certainty(Decision(ASLEEP, 60, []), _p(10, 50, 40)).state == UNKNOWN  # 60 % – unclear


def _brain(tmp_path, meta=None):
    b = Brain(Store(str(tmp_path / "b.db")), {})
    b.meta = meta or {}
    b.started_at = datetime.now(UTC) - timedelta(days=1)  # 0.50: the app runs for a while – the quiet hold counts from the start
    return b


def _tick(b, states, now):
    d, _ = b.tick(Decision(HOME, 92, ["Phone A is home"], 100, ["Phone A"], now), states, now)
    return d


def test_an_open_window_or_an_old_open_door_does_not_keep_the_night_awake(tmp_path):
    meta = {
        "binary_sensor.bedroom_window": {"category": "openings", "window": True, "name": "Bedroom window"},
        "binary_sensor.garage_door": {"category": "openings", "name": "Garage door"},
    }
    b = _brain(tmp_path, meta)
    now = _local(2)
    states = {
        "device_tracker.phone_a": {"state": "home"},
        "binary_sensor.bedroom_window": {"state": "on", "last_changed": (now - timedelta(hours=3)).isoformat()},
        "binary_sensor.garage_door": {"state": "on", "last_changed": (now - timedelta(hours=4)).isoformat()},
    }
    assert b.awake_hints(states, now) == []
    assert _tick(b, states, now).state == ASLEEP
    # a door opened just now: somebody is up
    states["binary_sensor.garage_door"]["last_changed"] = (now - timedelta(minutes=5)).isoformat()
    assert any("Garage door" in x for x in b.awake_hints(states, now))


def test_a_light_switched_on_long_ago_does_not_keep_the_night_awake(tmp_path):
    b = _brain(tmp_path)
    now = _local(2)
    b.manual_on = {"light.hall": now - timedelta(minutes=50)}
    assert b.awake_hints({}, now) == []
    b.manual_on = {"light.hall": now - timedelta(minutes=10)}
    assert b.awake_hints({}, now)


def _ev(eid, kind, t):
    return {"entity_id": eid, "kind": kind, "ts": t.isoformat()}


def test_presence_zones_are_found_from_their_hold_time_and_never_wake_the_night(tmp_path):
    t0 = datetime(2026, 12, 1, 8, tzinfo=UTC)
    meta = {"binary_sensor.zone_upstairs": {"category": "motion"}, "binary_sensor.hall": {"category": "motion"}}
    ev = []
    for i in range(6):
        t = t0 + timedelta(hours=i)
        ev += [_ev("binary_sensor.zone_upstairs", "on", t), _ev("binary_sensor.zone_upstairs", "off", t + timedelta(minutes=25))]
        ev += [_ev("binary_sensor.hall", "on", t), _ev("binary_sensor.hall", "off", t + timedelta(minutes=1))]
    assert blocks.presence_zones(ev, meta) == ["binary_sensor.zone_upstairs"]
    b = _brain(tmp_path, meta)
    b.auto_zones = frozenset({"binary_sensor.zone_upstairs"})
    now = _local(2)
    b.on_edge({"entity_id": "binary_sensor.zone_upstairs", "kind": "on", "ts": (now - timedelta(minutes=3)).isoformat()})
    assert b.motion_last is None or now - b.motion_last > timedelta(minutes=30)
    assert _tick(b, {"device_tracker.phone_a": {"state": "home"}}, now).state == ASLEEP


# --- people, not devices ----------------------------------------------------------------------------------------
def test_three_devices_of_one_person_are_one_person(tmp_path):
    from bifrost_app.people import Person

    b = _brain(tmp_path, {"device_tracker.a1": {"name": "Phone A"}, "device_tracker.a2": {"name": "Watch A"}, "device_tracker.a3": {"name": "Laptop A"}})
    pa = Person(id="person_a", name="Person A", trackers=["device_tracker.a1", "device_tracker.a2", "device_tracker.a3"])
    b.people.all = lambda: [pa]
    led = {"people": [{"id": "person_a", "name": "Person A", "state": "home"}]}
    assert b.people_home(["Phone A", "Watch A", "Laptop A"], led) == ["Person A"]
    assert b.unassigned_home == []
    # a device that belongs to nobody is named apart, never as a person
    assert b.people_home(["Phone A", "Tablet X"], led) == ["Person A"] and b.unassigned_home == ["Tablet X"]
    # no people set up yet: the devices are all Bifrost knows
    assert b.people_home(["Phone A"], {"people": []}) == ["Phone A"]


def test_status_has_moves_and_door_used_is_stored(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "s.db"))
    now = datetime.now(UTC)
    svc.store.add_event(now - timedelta(hours=2), "bifrost.block", "door_used front", "blocks", "Evidence", "door_used:binary_sensor.front_door", kind="block")
    svc.store.add_event(now - timedelta(hours=30), "bifrost.block", "exit front", "blocks", "Evidence", "exit:binary_sensor.front_door", kind="block")
    st = svc.status_view()
    outs = [m for m in st["moves"] if m["door"] and m["kind"] == "out"]
    assert len([m for m in outs if m["ts"] >= (now - timedelta(hours=3)).isoformat()]) == 1  # the 30 h old one is not there
    assert "guest_mode" not in st and "unassigned_home" in st
    assert "h24Card(st)" in HTML and "function h24Card(st)" in HTML  # 0.51: flags and lanes replace the arrow row


def test_events_of_uses_only_parameters(tmp_path):
    s = Store(str(tmp_path / "e.db"))
    now = datetime.now(UTC)
    s.add_event(now, "x.a", "a", "c", "r", "on", "on")
    s.add_event(now, "x.b", "b", "c", "r", "on", "on")
    assert [e["entity_id"] for e in s.events_of(["x.a", "x.a' OR '1'='1"], now - timedelta(minutes=1))] == ["x.a"]
    assert s.events_of([], now) == []


# --- clean-up ---------------------------------------------------------------------------------------------------
def test_guest_mode_is_gone_everywhere():
    app = ROOT / "bifrost" / "app" / "bifrost_app"
    for f in ("engine.py", "guard.py", "service.py", "web.py", "brain.py", "outlet.py"):
        assert "guest_mode" not in (app / f).read_text(encoding="utf-8"), f
    assert "guestSw" not in HTML and "api/guest" not in HTML


def test_learning_has_no_button_and_says_it_learns():
    assert "learnNow" not in HTML and "api/learn" not in HTML and "learn2" not in HTML
    assert 'learning_title:"Bifrost lernt"' in HTML and 'learning_title:"Bifrost learns"' in HTML
    assert '"/api/learn"' not in (ROOT / "bifrost" / "app" / "bifrost_app" / "web.py").read_text(encoding="utf-8")


def test_house_type_is_gone_and_damping_starts_neutral():
    assert not hasattr(gridloc, "BUILD") and set(gridloc.LOSS_START) == {"ceiling", "wall", "inner"}
    assert "loc_build" not in HTML and "data-locb" not in HTML and "loc_loss_learned" in HTML


def test_events_new_and_archive():
    assert 'function incIsNew(x){return !x.rating&&x.status==="open";}' in HTML
    assert 'V4.incF==="archive"?"archive":"new"' in HTML and "inc_f_arch" in HTML and "inc_f_all" not in HTML


def test_pets_one_switch_without_kind():
    assert 'id="petsSw"' in HTML and "pets_cat" not in HTML and '["none","cat","dog","other"]' not in HTML


def test_three_percentages_are_one_chart_and_match_the_ring():
    assert "function probBlock(st,d)" in HTML and 'class="pseg"' in HTML and "p_there" in HTML
    assert 'asleep:"home",away:"away"}[d.state]' in HTML  # ring and bracket: home + asleep
    assert "var(--c-sleep)" in HTML[HTML.index("var PCOL=") : HTML.index("var PCOL=") + 120]


# --- calm suggestions -------------------------------------------------------------------------------------------
def _doc(meta, ev, days=7):
    return {(x["entity_id"], x["problem"]) for x in blocks.sensor_doctor(ev, meta, days)}


def test_a_window_that_stays_shut_is_no_sensor_problem():
    t0 = datetime(2026, 12, 1, 8, tzinfo=UTC)
    meta = {"binary_sensor.w1": {"category": "openings", "window": True}, "binary_sensor.w2": {"category": "openings", "window": True}}
    ev = [_ev("binary_sensor.w2", "on", t0), _ev("binary_sensor.w2", "off", t0 + timedelta(minutes=5))]
    assert ("binary_sensor.w1", "dead") not in _doc(meta, ev)


def test_a_busy_motion_sensor_is_no_sensor_problem_but_a_flapping_one_is():
    t0 = datetime(2026, 12, 1, 0, tzinfo=UTC)
    meta = {f"binary_sensor.m{i}": {"category": "motion"} for i in range(4)}
    ev = []
    for d in range(7):
        for k in range(12):
            for i in range(1, 4):
                t = t0 + timedelta(days=d, hours=k, minutes=i)
                ev += [_ev(f"binary_sensor.m{i}", "on", t), _ev(f"binary_sensor.m{i}", "off", t + timedelta(minutes=2))]
        for k in range(69):  # the hallway: 69 a day, each on for a minute – busy, not broken
            t = t0 + timedelta(days=d, minutes=10 * k)
            ev += [_ev("binary_sensor.m0", "on", t), _ev("binary_sensor.m0", "off", t + timedelta(minutes=1))]
    assert ("binary_sensor.m0", "chatty") not in _doc(meta, ev)
    flap = [e for e in ev if e["entity_id"] != "binary_sensor.m0"]
    for d in range(7):
        for k in range(69):
            t = t0 + timedelta(days=d, minutes=10 * k)
            flap += [_ev("binary_sensor.m0", "on", t), _ev("binary_sensor.m0", "off", t + timedelta(seconds=3))]
    assert ("binary_sensor.m0", "chatty") in _doc(meta, flap)


def test_old_stored_settings_load(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "o.db"))
    svc.store.set_value("guest_mode", "on")
    svc.store.set_value("pets", json.dumps({"kind": "dog", "pet_free": []}))
    svc._load_pets()
    assert svc.settings.pets == "yes"
    assert svc.set_bluetooth({"build": "solid"})  # an old client is not refused
