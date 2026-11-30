"""0.26.2 – the fixes from the full review (example data only)."""

from datetime import UTC, datetime, timedelta

from sim import META, SIDES

from bifrost_app import everyday, evidence, optimize, routines, scorecard
from bifrost_app import hindsight as hs
from bifrost_app.engine import ASLEEP, AWAY, HOME, UNKNOWN, Settings, Signal, decide, parse_time
from bifrost_app.outlet import Outlet
from bifrost_app.people import ledger, person_sleep_switches, validate

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def sig(eid, cat, role, state, mins_ago=60):
    return Signal(eid, eid, cat, role, state, NOW - timedelta(minutes=mins_ago))


# --- B: learning never stops on an all-day calendar entry --------------------------------------
def test_an_all_day_date_is_local_midnight_with_a_time_zone():
    t = parse_time("2026-11-30", NOW)
    assert t.tzinfo is not None and (t.hour, t.minute) == (0, 0)
    assert t < NOW.replace(year=2027)  # comparable with aware timestamps – no TypeError


# --- people without a device ----------------------------------------------------------------
def test_sleep_switch_of_a_person_or_a_group_is_no_house_sleep():
    people = [validate({"name": "Kind A"}), validate({"name": "Person B", "trackers": ["device_tracker.b"]})]
    items = [("switch.kind_a_sleep", "Kind A sleep"), ("switch.children_sleep", "Children sleep"), ("switch.night_mode", "Night mode"), ("switch.kind_a_light", "Kind A light")]
    assert person_sleep_switches(items, people) == {"switch.kind_a_sleep", "switch.children_sleep"}


def test_people_without_a_device_never_block_away():
    r = ledger([validate({"name": "Person A", "trackers": ["device_tracker.a"]}), validate({"name": "Kind A"})], {"device_tracker.a": "not_home"})
    assert r["all_away"] is True and r["no_device"] == ["Kind A"]


# --- pets ---------------------------------------------------------------------------------------
def test_with_every_device_away_pet_motion_is_no_person():
    s = Settings(phone_away_minutes=10, no_motion_minutes=15, pets="cat")
    sigs = [sig("person.a", "devices", "Evidence", "not_home", 120), sig("binary_sensor.hall", "motion", "Evidence", "on", 0), sig("binary_sensor.door", "openings", "Trigger", "off", 120)]
    d = decide(sigs, s, NOW)
    assert d.state == AWAY and any("pets cannot open doors" in r for r in d.reasons)
    # motion where pets cannot get is a person
    s2 = Settings(phone_away_minutes=10, no_motion_minutes=15, pets="cat", pet_free=frozenset({"binary_sensor.upstairs"}))
    d2 = decide([*sigs, sig("binary_sensor.upstairs", "motion", "Evidence", "on", 0)], s2, NOW)
    assert d2.state == HOME


def test_pets_without_any_device_stay_careful():
    s = Settings(pets="dog")
    d = decide([sig("binary_sensor.hall", "motion", "Evidence", "on", 0)], s, NOW)
    assert d.state == UNKNOWN  # nobody with a device: motion where pets get is "pet or person?"


def test_pet_motion_does_not_turn_an_absence_into_home_in_hindsight():
    t0 = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)

    def e(eid, kind, minutes):
        return {"ts": (t0 + timedelta(minutes=minutes)).isoformat(), "entity_id": eid, "kind": kind, "state": kind, "category": META[eid]["category"]}

    events = [
        e("binary_sensor.motion_living", "on", 0),
        e("binary_sensor.motion_living", "on", 5),
        e("device_tracker.phone_a", "away", 9),
        e("binary_sensor.front_door", "on", 10),
        e("binary_sensor.motion_outside_front", "on", 10.5),
    ]
    # a cat walks through the hallway again and again while nobody is home
    events += [e("binary_sensor.motion_hallway", "on", m) for m in range(60, 600, 20)]
    events += [e("binary_sensor.motion_outside_front", "on", 700), e("binary_sensor.front_door", "on", 701), e("device_tracker.phone_a", "home", 700), e("binary_sensor.motion_living", "on", 703)]
    without = hs.label(events, META, SIDES)
    with_pets = hs.label(events, META, SIDES, pet_sensors={"binary_sensor.motion_hallway"})
    assert not without["departures"]  # today's bug: the cat makes the whole day "home"
    assert len(with_pets["departures"]) == 1 and with_pets["stats"]["empty_h"] > 8


# --- safety: never replay a cached "on" ----------------------------------------------------------
class _Client:
    def __init__(self):
        self.written = []

    def set_state(self, eid, state, attrs):
        self.written.append((eid, state))


class _Store:
    def __init__(self):
        self.v, self.o = {}, {}

    def get_value(self, k):
        return self.v.get(k)

    def set_value(self, k, v):
        self.v[k] = v

    def get_obj(self, kind, oid):
        return self.o.get((kind, oid))

    def put_obj(self, kind, oid, data):
        self.o[(kind, oid)] = data


class _Mqtt:
    connected = True

    def __init__(self):
        self.sent = []

    def publish(self, topic, payload, retain=False):
        self.sent.append((topic, payload))
        return True


def test_fail_safe_clears_the_cache_and_a_reconnect_never_replays_on():
    out = Outlet(_Client(), _Store())
    m = _Mqtt()
    out.mqtt = m
    out.set_state("binary_sensor.bifrost_empty_confirmed", "on", {})
    out.set_state("sensor.bifrost_alarm_recommendation", "armed", {})
    out.fail_safe("test")
    assert out.entities["binary_sensor.bifrost_empty_confirmed"]["state"] == "off"
    assert out.entities["sensor.bifrost_alarm_recommendation"]["state"] == "off"
    m.sent.clear()
    out._on_connect()
    states = {t: p for t, p in m.sent if t.endswith("/state")}
    assert states["bifrost/binary_sensor/bifrost_empty_confirmed/state"] == "off"
    assert states["bifrost/sensor/bifrost_alarm_recommendation/state"] == "off"
    out.set_state("sensor.bifrost_alarm_recommendation", "armed", {})  # still failed safe: not written
    assert all(p != "armed" for _, p in m.sent)


# --- suggestions -----------------------------------------------------------------------------------
def _ent(eid, **kw):
    return {"entity_id": eid, "name": kw.pop("name", eid), "domain": eid.split(".")[0], "status": "included", **kw}


def test_no_wrong_suggestions_for_windows_robots_and_person_sleep_switches():
    ents = [
        _ent("binary_sensor.window", category="openings", device_class="window", area="Room A"),
        _ent("vacuum.robot", category="devices"),
        _ent("switch.kind_a_sleep", name="Kind A sleep", category="devices"),
    ]
    values = {"binary_sensor.window": {"verdict": "nothing", "reason": "hardly_changes", "changes_per_day": 0.0}}
    doctor = [{"entity_id": "binary_sensor.window", "problem": "dead", "detail": "no activity in 3 days"}]
    items = optimize.suggestions(ents, doctor=doctor, values=values, person_sleep={"switch.kind_a_sleep"})
    keys = {(i["entity_id"], i["key"]) for i in items}
    assert ("vacuum.robot", "robot") in keys and next(i for i in items if i["key"] == "robot")["suggest"]["category"] == "noise"
    assert not any(e == "binary_sensor.window" for e, _ in keys)
    assert not any(e == "switch.kind_a_sleep" for e, _ in keys)


def test_a_slow_motion_zone_becomes_a_floor_group_with_facts():
    ents = [_ent("binary_sensor.floor_a", category="motion", device_class="occupancy", area="Floor A", state="on")]
    items = optimize.suggestions(ents, values={"binary_sensor.floor_a": {"verdict": "slow", "reason": "long_hold", "hold_s": 900, "changes_per_day": 12}})
    assert items[0]["key"] == "floor_group" and items[0]["action"]["type"] == "floor_group"
    assert items[0]["facts"]["area"] == "Floor A" and items[0]["facts"]["hold_s"] == 900


def test_blockers_are_red_and_say_what_they_block():
    ctx = {
        "learn_steps": {"routines": {"ok": False, "since": NOW.isoformat(), "error": "TypeError"}},
        "pets": {"kind": "cat", "floors": {"Floor A": {"sensors": 3, "pet_free": 0}}},
        "people": [{"id": "person_b", "name": "Person B", "kind": "household", "home_share": 0.01, "home_min": 35, "days": 4, "source": "Flag B"}],
        "timers": [{"entity_id": "switch.night", "name": "Night", "time": "22:59", "days": 4, "category": "mode_learn"}],
    }
    red = optimize.blockers(ctx, NOW)
    keys = {b["key"] for b in red}
    assert {"learn_failed", "pets_everywhere", "source_never_home", "timer_mode"} <= keys
    assert all(b["level"] == "blocker" and b["goal"] for b in red)
    assert next(b for b in red if b["key"] == "pets_everywhere")["action"] == {"type": "pets_floor", "floor": "Floor A"}


def test_timer_modes_are_found_from_the_minute_of_day():
    seen = {"switch.night": [(f"2026-01-0{d}", 22 * 60 + 59) for d in range(1, 5)], "switch.guest": [("2026-01-01", 600), ("2026-01-02", 900)]}
    meta = {"switch.night": {"category": "mode_learn"}, "switch.guest": {"category": "mode_home"}}
    t = optimize.timer_modes(seen, meta, {})
    assert [x["entity_id"] for x in t] == ["switch.night"] and t[0]["time"] == "22:59"


# --- learned scale and patterns -----------------------------------------------------------------
def test_off_edges_and_in_use_count_but_energy_sources_never():
    meta = {"light.a": {"category": "manual"}, "sensor.tv_power": {"category": "energy", "name": "TV power"}, "sensor.pv_power": {"category": "energy", "name": "PV power"}}
    assert evidence.signal_key({"entity_id": "light.a", "kind": "off"}, meta) == "light.a:off"
    assert evidence.signal_key({"entity_id": "light.a", "kind": "auto"}, meta) is None
    assert evidence.signal_key({"entity_id": "sensor.tv_power", "kind": "on", "state": "in_use"}, meta) == "sensor.tv_power"
    assert evidence.signal_key({"entity_id": "sensor.pv_power", "kind": "on", "state": "in_use"}, meta) is None


def test_off_steps_are_routine_tokens():
    assert routines.token_of({"entity_id": "light.upstairs", "kind": "off", "category": "manual"}) == "light.upstairs:off"
    assert routines.token_of({"entity_id": "binary_sensor.motion", "kind": "off", "category": "motion"}) is None


def test_bedtimes_come_from_three_quiet_hours_at_night():
    t = datetime(2026, 1, 5, 22, 40).astimezone()
    ev = [{"ts": (t - timedelta(minutes=m)).isoformat(), "entity_id": "light.a", "kind": "off", "category": "manual"} for m in (30, 0)]
    ev.append({"ts": (t + timedelta(hours=8)).isoformat(), "entity_id": "light.a", "kind": "on", "category": "manual"})
    assert routines.bedtimes_from_events(ev, lambda _t: "home") == [t]
    assert routines.bedtimes_from_events(ev, lambda _t: "empty") == []


def test_a_relearned_everyday_pattern_keeps_its_id():
    old = [{"id": "ed_old", "kind": "phase", "area": "Kitchen", "group": "weekdays", "from": 18, "to": 21}]
    new = [{"id": "ed_new", "kind": "phase", "area": "Kitchen", "group": "weekdays", "from": 18, "to": 22}]
    assert everyday.keep_ids(new, old)[0]["id"] == "ed_old"


def test_probably_away_is_judged_like_away():
    assert scorecard.judge("probably_away", "home") == "wrong_empty"
    assert scorecard.judge("probably_away", "empty") == "right"


def test_area_names_and_phone_names_are_not_misread():
    from bifrost_app.classifier import EntityInfo, classify

    heater = classify(EntityInfo("input_boolean.heater_auto", "Heater auto", area="Schlafzimmer"))
    assert heater.role != "Blocker"
    assert classify(EntityInfo("input_boolean.night_mode", "Night mode", area="Office")).role == "Blocker"
    assert classify(EntityInfo("device_tracker.jonas_iphone", "Jonas iPhone")).category == "devices"
    assert classify(EntityInfo("device_tracker.my_nas", "My NAS")).relevant is False


def test_asleep_from_a_person_switch_is_a_hard_rule():
    d = decide([sig("input_boolean.sleep_mode", "modes", "Blocker", "on")], Settings(), NOW)
    assert d.state == ASLEEP and d.hard
