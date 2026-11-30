"""0.27.1 – the maintainer's decisions of 30.11. (example data only)."""

import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sim import META, SIDES

from bifrost_app import alarm, blocks, evidence, optimize, timing
from bifrost_app import hindsight as hs
from bifrost_app.classifier import is_window
from bifrost_app.engine import AWAY, UNKNOWN, Settings, Signal, decide
from bifrost_app.outlet import Outlet

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[1]


def sig(eid, cat, role, state, mins_ago=60):
    return Signal(eid, eid, cat, role, state, NOW - timedelta(minutes=mins_ago))


# --- 1 windows are safety only ---------------------------------------------------------------------
def test_window_words_and_classes():
    assert is_window("binary_sensor.kitchen_window", "Kitchen window", None)
    assert is_window("binary_sensor.a", "Contact", "window")
    assert not is_window("binary_sensor.front_door", "Front door", "door")
    assert not is_window("binary_sensor.door_and_window", "Door and window contact", None)


def test_a_window_is_no_activity():
    base = [sig("person.a", "devices", "Evidence", "not_home", 120), sig("binary_sensor.hall", "motion", "Evidence", "off", 120)]
    s = Settings(windows=frozenset({"binary_sensor.window"}))
    d = decide([*base, sig("binary_sensor.window", "openings", "Trigger", "on", 0)], s, NOW)
    assert d.state == AWAY
    # before 0.27.1 the same window was activity: Bifrost waited ("leaving") instead of saying "away"
    assert decide([*base, sig("binary_sensor.window", "openings", "Trigger", "on", 0)], Settings(), NOW).state != AWAY


def test_windows_are_no_door_in_hindsight_and_no_evidence():
    meta = {**META, "binary_sensor.window": {"category": "openings", "window": True}}
    assert evidence.signal_key({"entity_id": "binary_sensor.window", "kind": "on"}, meta) is None
    t0 = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
    ev = [{"ts": (t0 + timedelta(minutes=m)).isoformat(), "entity_id": "binary_sensor.window", "kind": "on", "state": "on", "category": "openings"} for m in range(0, 300, 30)]
    r = hs.label(ev, meta, SIDES)
    assert not r["departures"] and not r["arrivals"]


# --- 2 + 3 shell at night ------------------------------------------------------------------------------
def test_shell_only_while_asleep_and_held_through_a_short_wake_up():
    t = NOW
    asleep_since = t - timedelta(minutes=30)
    assert alarm.recommend("home", False, None, None, t) == alarm.OFF  # evening: no shell before sleep
    assert alarm.recommend("asleep", False, asleep_since, None, t) == alarm.SHELL
    # bathroom: "home" for 5 min – the shell stays
    assert alarm.recommend("home", False, None, t, t, prev=alarm.SHELL, awake_since=t - timedelta(minutes=5)) == alarm.SHELL
    # 25 min of activity or the morning end it
    assert alarm.recommend("home", False, None, t, t, prev=alarm.SHELL, awake_since=t - timedelta(minutes=25)) == alarm.OFF
    assert alarm.recommend("home", False, None, t, t, prev=alarm.SHELL, awake_since=t - timedelta(minutes=5), morning=True) == alarm.OFF
    # somebody leaves at night: no shell
    assert alarm.recommend("leaving", False, None, t, t, prev=alarm.SHELL, awake_since=t) == alarm.OFF


# --- 4 mode away ---------------------------------------------------------------------------------------
def test_mode_away_by_a_person_is_a_strong_hint():
    s = Settings(away_mode="Away", away_mode_since=NOW - timedelta(minutes=30))
    d = decide([sig("binary_sensor.hall", "motion", "Evidence", "off", 40)], s, NOW)
    assert d.state == AWAY and "strong hint" in d.reasons[0]
    d2 = decide([sig("binary_sensor.hall", "motion", "Evidence", "off", 10)], s, NOW)
    assert d2.state == UNKNOWN  # motion after the mode: careful again


# --- 5 door answers ----------------------------------------------------------------------------------------
def test_the_owner_answer_is_a_strong_hint_that_much_new_data_can_change():
    learned = {"binary_sensor.garden": {"role": "inside_only", "entry": 0, "exit": 1, "inside_only": 9, "unknown": 0}}
    owner = [{"door": "binary_sensor.garden", "role": "entrance", "counts": {"entry": 0, "exit": 1, "inside_only": 9, "unknown": 0}}]
    assert blocks.with_owner_roles(learned, owner)["binary_sensor.garden"]["role"] == "entrance"
    later = {"binary_sensor.garden": {"role": "inside_only", "entry": 0, "exit": 1, "inside_only": 40, "unknown": 0}}
    r = blocks.with_owner_roles(later, owner)["binary_sensor.garden"]
    assert r["role"] == "inside_only" and r["owner_outweighed"]


# --- 7 timing ----------------------------------------------------------------------------------------------
def test_arriving_soon_from_typical_times_also_after_a_restart():
    local = NOW.astimezone()
    m = local.hour * 60 + local.minute + 10
    model = {"Person A": {"arrive": {str(local.weekday()): {"typical": "x", "minute": m, "spread": 10, "n": 5}}, "leave": {}}}
    soon = timing.arriving_soon(model, ["Person A"], NOW)
    assert soon and soon[0]["name"] == "Person A" and soon[0]["in_min"] == 10


# --- 8 option removed ------------------------------------------------------------------------------------
def test_use_learning_is_no_option_any_more():
    cfg = (ROOT / "bifrost" / "config.yaml").read_text(encoding="utf-8")
    assert "use_learning: true" not in cfg and "use_learning: bool?" in cfg  # an old value is still accepted


# --- 6 + 9 entities through the bridge --------------------------------------------------------------------
class _Client:
    def __init__(self, fail=False):
        self.sent, self.rest, self.fail = [], [], fail

    def bridge_entities(self, payload):
        if self.fail:
            raise OSError("gone")
        self.sent.append(payload)
        return {}

    def set_state(self, eid, state, attrs):
        self.rest.append((eid, state))

    def delete_state(self, eid):
        pass


class _Store:
    def __init__(self):
        self.v = {}

    def get_value(self, k):
        return self.v.get(k)

    def set_value(self, k, v):
        self.v[k] = v

    def get_obj(self, *a):
        return None

    def put_obj(self, *a):
        pass


def test_entities_go_through_the_bridge_with_a_fixed_key_and_fail_closed():
    c = _Client()
    out = Outlet(c, _Store())
    out.set_bridge(True)
    out._bridge_since = datetime.now(UTC) - timedelta(seconds=10)
    out.uids["binary_sensor.bifrost_cooking"] = "pattern_ed_abc"
    out.set_state("binary_sensor.bifrost_cooking", "on", {"friendly_name": "Bifrost pattern cooking"})
    out.set_state("binary_sensor.bifrost_house_empty", "off", {"friendly_name": "Bifrost house empty", "device_class": "occupancy"})
    rows = [p["entities"][0] for p in c.sent]
    assert rows[0]["uid"] == "pattern_ed_abc" and rows[0]["state"] == "on"
    assert rows[1]["uid"] == "bifrost_house_empty" and rows[1]["expire"] >= 10 and rows[1]["device_class"] == "occupancy"
    out.remove("binary_sensor.bifrost_cooking")
    assert {"remove": ["pattern_ed_abc"]} in c.sent
    assert not c.rest and out.mode == "bridge"
    # the bridge goes away: Bifrost falls back for this release and checks again
    bad = Outlet(_Client(fail=True), _Store())
    bad.set_bridge(True)
    bad._bridge_since = datetime.now(UTC) - timedelta(seconds=10)
    bad.set_state("binary_sensor.bifrost_house_empty", "off", {})
    assert bad.bridge_ready is False


def test_the_bridge_validates_rows():
    sys.path.insert(0, str(ROOT / "custom_components" / "bifrost_bridge"))
    try:
        import ents  # noqa: PLC0415
    finally:
        sys.path.pop(0)
    rows, remove = ents.accept({"entities": [{"uid": "bifrost_house_empty", "entity_id": "binary_sensor.bifrost_house_empty", "state": "off", "expire": 90}], "remove": ["pattern_x", "BAD ID"]})
    assert rows[0]["domain"] == "binary_sensor" and rows[0]["expire"] == 90 and remove == ["pattern_x"]
    with pytest.raises(ents.EntityDataError):
        ents.accept({"entities": [{"uid": "x", "entity_id": "light.kitchen", "state": "on"}]})


def test_a_missing_bridge_is_a_red_suggestion():
    red = optimize.blockers({"bridge_entities": False, "outlet_mode": "mqtt"}, NOW)
    assert red and red[0]["key"] == "bridge_missing" and red[0]["level"] == "blocker"
