"""0.24 Bluetooth moves while everybody is away – still devices, known devices, unknown devices."""

from datetime import UTC, datetime, timedelta

from bifrost_app.blemoves import MoveWatch
from bifrost_app.engine import HOME, UNKNOWN, Settings, Signal, decide

T = datetime(2026, 11, 2, 10, tzinfo=UTC)


def _row(room, x=1.0, person=None, fixed=True, irk=False, key="k1", scanners=3, label="Watch"):
    return {"key": key, "address": "C1:00:00:00:00:01", "label": label, "person": person, "fixed": fixed, "irk": irk, "scanners": scanners, "room": room, "pos": {"floor": "F", "x": x, "y": 1.0}}


def _walk(w, rows_a, rows_b, away=True, motion=True, mode="normal"):
    w.update(rows_a, T, away, [], mode)
    m = [T + timedelta(seconds=40)] if motion else []
    return w.update(rows_b, T + timedelta(seconds=40), away, m, mode)


def test_a_known_device_moving_inside_while_away_is_somebody_home():
    ev = _walk(MoveWatch(), [_row("Kitchen", person="Person A", irk=True)], [_row("Hall", x=4, person="Person A", irk=True)])
    assert [e["kind"] for e in ev] == ["known"]


def test_an_unknown_fixed_device_moving_inside_is_a_suspicion():
    w = MoveWatch()
    ev = _walk(w, [_row("Kitchen")], [_row("Hall", x=4)])
    assert [e["kind"] for e in ev] == ["unknown"] and w.suspicion["room"] == "Hall"


def test_safeguards_info_only_or_nothing():
    assert [e["kind"] for e in _walk(MoveWatch(), [_row("Kitchen")], [_row("Hall", x=4)], motion=False)] == ["info"]  # no motion nearby
    assert [e["kind"] for e in _walk(MoveWatch(), [_row("Kitchen", fixed=False)], [_row("Hall", x=4, fixed=False)])] == ["info"]  # rotating address
    assert _walk(MoveWatch(), [_row("Kitchen")], [_row("Hall", x=4)], away=False) == []  # somebody is home anyway
    assert _walk(MoveWatch(), [_row("Kitchen", scanners=1)], [_row("Hall", x=4, scanners=1)]) == []  # one gateway only
    assert _walk(MoveWatch(), [_row("Kitchen")], [_row("Hall", x=4)], mode="off") == []
    assert [e["kind"] for e in _walk(MoveWatch(), [_row("Kitchen")], [_row("Hall", x=4)], mode="info")] == ["info"]
    w = MoveWatch()  # a quick jitter (room held < 30 s) is no move
    w.update([_row("Kitchen")], T, True, [])
    assert w.update([_row("Hall", x=4)], T + timedelta(seconds=10), True, [T]) == []


def test_a_still_device_is_asked_after_24_hours():
    w = MoveWatch()
    assert w.still_devices([_row("Living")], T) == []
    assert w.still_devices([_row("Living", x=1.3)], T + timedelta(hours=12)) == []
    assert [r["key"] for r in w.still_devices([_row("Living", x=1.2)], T + timedelta(hours=25))] == ["k1"]
    assert w.still_devices([_row("Living", x=5.0)], T + timedelta(hours=26)) == []  # it moved: starts again


def test_engine_never_says_empty_while_a_known_device_moves():
    sigs = [Signal("binary_sensor.hall", "Hall", "motion", "Evidence", "off", T - timedelta(hours=2)), Signal("device_tracker.p", "P", "devices", "Evidence", "not_home", T - timedelta(hours=2))]
    assert decide(sigs, Settings(), T).state not in (HOME, UNKNOWN)
    assert decide(sigs, Settings(ble_home=("Person A",)), T).state == UNKNOWN
