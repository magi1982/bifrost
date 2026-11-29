"""0.23: a window while everybody sleeps (the order decides) and every everyday pattern as an entity."""

from datetime import UTC, datetime, timedelta

from bifrost_app import everyday
from bifrost_app.windowwatch import AFTER, WindowWatch

T = datetime(2026, 11, 3, 2, 0, tzinfo=UTC)


def test_inside_first_then_window_is_fine():
    w = WindowWatch()
    w.motion_inside("binary_sensor.hall", T)
    ev = w.window_open("binary_sensor.window_living", T + timedelta(seconds=40), asleep=True)
    assert [e["kind"] for e in ev] == ["inside_first"]
    assert w.motion_inside("binary_sensor.living", T + timedelta(seconds=60)) == []  # walking back is no alarm
    assert not w.alarm_on(T + timedelta(minutes=2))


def test_quiet_house_window_then_motion_is_an_alarm():
    w = WindowWatch()
    assert w.window_open("binary_sensor.window_living", T, asleep=True) == []
    ev = w.motion_inside("binary_sensor.living", T + timedelta(seconds=50))
    assert [e["kind"] for e in ev] == ["entry"] and ev[0]["window"] == "binary_sensor.window_living"
    assert w.alarm_on(T + timedelta(minutes=5)) and not w.alarm_on(T + timedelta(minutes=40))


def test_quiet_house_window_and_nothing_after_is_important_not_alarm():
    w = WindowWatch()
    w.window_open("binary_sensor.window_living", T, asleep=True)
    assert w.tick(T + timedelta(seconds=30)) == []
    ev = w.tick(T + AFTER + timedelta(seconds=1))
    assert [e["kind"] for e in ev] == ["quiet_open"] and not w.alarm_on(T + AFTER + timedelta(seconds=2))


def test_awake_nothing_and_pet_motion_before_does_not_count():
    w = WindowWatch()
    assert w.window_open("binary_sensor.window_living", T, asleep=False) == [] and not w.pending
    # with pets: motion at a sensor pets reach is not "a person walked to the window"
    w.motion_inside("binary_sensor.hall", T)
    assert w.window_open("binary_sensor.window_living", T + timedelta(seconds=30), asleep=True, pet_reach={"binary_sensor.hall"}) == []
    assert [e["kind"] for e in w.motion_inside("binary_sensor.hall", T + timedelta(seconds=60))] == ["entry"]  # after it: alarm


def test_every_everyday_pattern_kind_has_a_live_state():
    now = datetime(2026, 11, 3, 9, 30).astimezone()  # a Tuesday
    phase = {"kind": "phase", "group": "weekdays", "from": 9, "to": 11, "area": "Office", "days": 10}
    weekly = {"kind": "weekly", "group": "1", "from": 9, "to": 10, "area": "Bath", "days": 4}
    seq = {"kind": "sequence", "at": 9 * 60 + 25, "spread": 10, "weekdays": [0, 1, 2, 3, 4], "rooms": ["Kitchen"], "days": 8}
    machine = {"kind": "machine", "at": 9 * 60 + 31, "spread": 2, "entity_id": "switch.pump", "days": 20}
    coupling = {"kind": "coupling", "a": "switch.oven", "b": "switch.dishwasher", "delay": 40, "days": 6}
    a_event = [{"entity_id": "switch.oven", "kind": "on", "ts": (now - timedelta(minutes=20)).isoformat()}]
    assert everyday.active_now(phase, now, [])[0]
    assert everyday.active_now(weekly, now, [])[0]
    assert everyday.active_now(seq, now, [])[0]
    assert everyday.active_now(machine, now, [])[0]
    assert everyday.active_now(coupling, now, a_event)[0]
    b_done = [*a_event, {"entity_id": "switch.dishwasher", "kind": "on", "ts": (now - timedelta(minutes=5)).isoformat()}]
    assert not everyday.active_now(coupling, now, b_done)[0]
    assert not everyday.active_now({**phase, "group": "weekend"}, now, [])[0]


def test_everyday_patterns_can_be_switched_to_entities(tmp_path):
    from demo import build

    svc = build(str(tmp_path / "e.db"))
    svc.store.put_obj("model", "everyday", {"patterns": [{"id": "ed_0123456789", "kind": "phase", "group": "weekdays", "from": 9, "to": 11, "area": "Office", "days": 10}]})
    res = svc.set_pattern_entity({"id": "ed_0123456789", "on": True})
    assert res["on"] and res["entity_id"].startswith("binary_sensor.bifrost_everyday_")
    assert svc.everyday_view()["entities"]["ed_0123456789"]
    svc.publish_pattern_entities(datetime.now(UTC))
    assert svc.out.entities[res["entity_id"]]["state"] in ("on", "off")
