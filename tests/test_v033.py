"""0.33: awake at night, short way out, slow motion sensors, rating incidents, inside/outside from the map (example data)."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from bifrost_app import blocks, ratings
from bifrost_app import sides as sd
from bifrost_app.engine import ASLEEP, HOME, Decision
from bifrost_app.exits import ExitWatch

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")
NIGHT = datetime(2026, 12, 2, 23, 42, tzinfo=UTC)  # a night in the example house
SLEEPY = {"home": 10, "asleep": 85, "away": 5, "source": "rules"}


def m(minutes):
    return NIGHT + timedelta(minutes=minutes)


@pytest.fixture
def svc(tmp_path):
    from demo import build

    s = build(str(tmp_path / "x.db"))
    return s


# --- Part 0: awake at night ---------------------------------------------------------------------------
def test_real_night_order_stays_home(svc):
    b = svc.brain
    b._motion_restored = True
    b.motion_last, b.motion_last_eid = m(-4), "binary_sensor.motion_living"  # living room 4 min ago
    b.manual_on = {"light.kitchen": m(-18)}  # switched on by hand, still on
    d = b.sleep_or_awake(Decision(HOME, 90, ["Phone A is home"]), SLEEPY, {}, NIGHT)
    assert d.state == HOME and any(r.startswith("Not asleep: Motion inside at") for r in d.reasons)
    b.motion_last = m(-40)  # no motion for 40 min, but the light is still on (switched by hand)
    d = b.sleep_or_awake(Decision(HOME, 90, []), SLEEPY, {}, NIGHT)
    assert d.state == HOME and "switched on by hand" in d.reasons[-1]


def test_asleep_says_the_last_motion_and_someone_outside_keeps_the_house_awake(svc):
    b = svc.brain
    b._motion_restored, b.manual_on = True, {}
    b.motion_last = m(-50)
    d = b.sleep_or_awake(Decision(HOME, 90, []), SLEEPY, {}, NIGHT)
    assert d.state == ASLEEP and d.reasons[0].startswith("Night time, last motion inside at")
    b.outside = {"opening": "binary_sensor.terrace_window", "since": m(-3), "outside": "binary_sensor.motion_garden"}
    d = b.sleep_or_awake(Decision(HOME, 90, []), SLEEPY, {}, NIGHT)
    assert d.state == HOME and any("briefly outside" in r for r in d.reasons)


def test_last_motion_is_restored_after_a_restart(svc):
    eid = next(e for e, x in svc.brain.meta.items() if x.get("category") == "motion")
    now = datetime.now(UTC)
    svc.store.add_event(now - timedelta(minutes=10), eid, eid, "motion", "", "on", kind="on")
    b = svc.brain
    b.motion_last, b._motion_restored = None, False
    b.detector.model = {**(b.detector.model or {}), "sides": {eid: {"side": "inside"}}}
    b.restore_motion(now)
    assert b.motion_last is not None and now - b.motion_last <= timedelta(minutes=11)


def test_motion_on_an_upper_floor_terrace_is_never_inside(svc):
    b = svc.brain
    eid = next(e for e, x in b.meta.items() if x.get("category") == "motion")
    b.detector.model = {**(b.detector.model or {}), "sides": {eid: {"side": "outside"}}}
    b.motion_last = None
    b.on_edge({"ts": NIGHT, "entity_id": eid, "kind": "on", "state": "on"})
    assert b.motion_last is None


# --- Part 2: short way out ---------------------------------------------------------------------------
def test_smoking_break_with_a_slow_outside_sensor_is_explained():
    w = ExitWatch()
    w.motion("binary_sensor.motion_garden", "outside", m(-12), True)  # slow radio sensor, still on from before
    w.motion("binary_sensor.motion_living", "inside", m(-4), True)
    w.opening("binary_sensor.terrace_window", m(-3))  # out
    assert w.outside_now(m(-2))["opening"] == "binary_sensor.terrace_window"
    w.opening("binary_sensor.terrace_window", m(7))  # back through the same window
    ex = w.explained("binary_sensor.terrace_window", m(7))
    assert ex and ex["still_on"] and w.outside_now(m(8)) is None


def test_no_way_out_no_explanation_and_another_door_spoils_it():
    w = ExitWatch()
    w.opening("binary_sensor.terrace_window", m(0))  # opened from outside – no inside motion before
    assert w.explained("binary_sensor.terrace_window", m(1)) is None
    w.motion("binary_sensor.motion_living", "inside", m(10), True)
    w.opening("binary_sensor.terrace_window", m(11))
    w.motion("binary_sensor.motion_garden", "outside", m(12), True)
    w.opening("binary_sensor.front_door", m(15))  # somebody else may have come in
    assert w.explained("binary_sensor.terrace_window", m(20)) is None


def test_window_rule_gives_info_not_alarm_after_a_way_out(svc):
    win = "binary_sensor.terrace_window"
    svc.exits.motion("binary_sensor.motion_living", "inside", m(-4), True)
    svc.exits.opening(win, m(-3))
    svc.exits.motion("binary_sensor.motion_garden", "outside", m(-2), True)
    before = len(svc.brain.inbox.deviations())
    svc.windows.alarm = {"window": win, "ts": m(7), "sensor": "binary_sensor.motion_living", "at": m(8)}
    svc._window_events([{"kind": "entry", "window": win, "ts": m(7), "sensor": "binary_sensor.motion_living"}])
    assert len(svc.brain.inbox.deviations()) == before and svc.windows.alarm is None


def test_burglary_without_a_way_out_stays_an_alarm_even_with_an_exception(svc):
    win = "binary_sensor.terrace_window"
    svc.store.put_obj("incident_exc", f"Smoking break|{win}|1", {"name": "Smoking break", "door": win, "night": True})
    t = datetime(2026, 12, 2, 1, 30).astimezone()  # 01:30 local – night
    before = len(svc.brain.inbox.deviations())
    svc._window_events([{"kind": "entry", "window": win, "ts": t, "sensor": "binary_sensor.motion_living"}])
    assert len(svc.brain.inbox.deviations()) == before + 1


# --- Part 3: slow motion sensors ------------------------------------------------------------------------
def test_stuck_only_far_beyond_its_own_hold_time():
    meta = {"binary_sensor.slow": {"category": "motion"}, "binary_sensor.stuck": {"category": "motion"}}
    ev = []
    t0 = NIGHT - timedelta(days=5)
    for i in range(20):
        t = t0 + timedelta(hours=5 * i)
        ev += [{"ts": t.isoformat(), "entity_id": "binary_sensor.slow", "kind": "on"}, {"ts": (t + timedelta(minutes=15)).isoformat(), "entity_id": "binary_sensor.slow", "kind": "off"}]
        ev += [{"ts": t.isoformat(), "entity_id": "binary_sensor.stuck", "kind": "on"}, {"ts": (t + timedelta(minutes=2)).isoformat(), "entity_id": "binary_sensor.stuck", "kind": "off"}]
    end = t0 + timedelta(hours=100)
    ev += [{"ts": (end - timedelta(minutes=20)).isoformat(), "entity_id": "binary_sensor.slow", "kind": "on"}]  # slow, normal
    ev += [{"ts": (end - timedelta(hours=3)).isoformat(), "entity_id": "binary_sensor.stuck", "kind": "on"}]  # 3 h on
    ev += [{"ts": end.isoformat(), "entity_id": "sensor.other", "kind": "change"}]
    probs = {(p["entity_id"], p["problem"]) for p in blocks.sensor_doctor(ev, meta, 5, {"binary_sensor.slow": "on", "binary_sensor.stuck": "on"})}
    assert ("binary_sensor.stuck", "stuck") in probs and ("binary_sensor.slow", "stuck") not in probs
    assert blocks.motion_hold([2, 15, 15, 16, 18])["p90"] == 18


# --- Part 1: rate incidents --------------------------------------------------------------------------------
def make_incident(svc, days_ago, way_out=True):
    t = (datetime.now(UTC).astimezone() - timedelta(days=days_ago)).replace(hour=1, minute=0, second=0, microsecond=0)  # 01:00 – night
    win, living = "binary_sensor.terrace_window", next(e for e, x in svc.brain.meta.items() if x.get("category") == "motion")
    svc.brain.detector.model = {**(svc.brain.detector.model or {}), "sides": {living: {"side": "inside"}}}
    if way_out:
        svc.store.add_event(t - timedelta(minutes=11), living, "Living", "motion", "", "on", kind="on")
        svc.store.add_event(t - timedelta(minutes=10), win, "Terrace window", "openings", "", "on", kind="on")
    d = svc.brain.inbox.deviation(
        "unexplained", f"window|{win}|{t.isoformat()[:16]}", {"door": win, "sensor": living, "ts": t.isoformat(), "detail": "window opened in a quiet house, then motion inside"}, t
    )
    return d["id"]


def test_rating_explains_counts_and_proposes_after_three(svc):
    iid = make_incident(svc, 4)
    with pytest.raises(ValueError):
        svc.rate_incident({"incident": iid, "verdict": "maybe"})
    res = svc.rate_incident({"incident": iid, "verdict": "me", "name": "Smoking break"})
    assert res["false_alarms"]["false"] == 1 and res["label"] == "Smoking break"
    view = svc.incidents_view()
    it = next(x for x in view["items"] if x["id"] == iid)
    assert it["status"] == "explained" and it["rating"]["verdict"] == "me"
    assert any(lab.get("source") == "incident" for lab in svc.brain.labels())  # a learning label
    for ago in (3, 2):
        svc.rate_incident({"incident": make_incident(svc, ago), "verdict": "me", "name": "Smoking break"})
    view = svc.incidents_view()
    prop = view["proposals"]
    assert prop and prop[0]["name"] == "Smoking break" and prop[0]["n"] == 3
    out = svc.incident_exception({"name": "Smoking break", "door": prop[0]["door"], "night": prop[0]["night"], "on": True})
    assert out["exceptions"] and not svc.incidents_view()["proposals"]
    nxt = make_incident(svc, 1)
    like = next(x for x in svc.incidents_view()["items"] if x["id"] == nxt)
    assert like["looks_like"]["name"] == "Smoking break" and like["looks_like"]["n"] == 3


def test_ratings_logic():
    assert ratings.false_alarms([{"verdict": "me", "at": NIGHT.isoformat()}] * 4 + [{"verdict": "suspicious", "at": NIGHT.isoformat()}], NIGHT)["quieter"]
    assert not ratings.exception_applies({"door": "binary_sensor.w", "night": True}, "binary_sensor.w", datetime(2026, 12, 2, 1).astimezone(), way_out=False)
    with pytest.raises(ValueError):
        ratings.validate({"incident": "dev_000000000000", "verdict": "me", "name": "<script>"})


def test_push_action_rates_an_incident(svc):
    iid = make_incident(svc, 1)
    svc.on_action("mobile_app_notification_action", {"action": f"BIFROST_RATE|{iid}|visitor"})
    assert svc.store.get_obj("incident_rating", iid)["verdict"] == "visitor"
    svc.on_action("bifrost_rate_incident", {"incident": iid, "verdict": "nonsense"})  # ignored, no crash
    assert svc.store.get_obj("incident_rating", iid)["verdict"] == "visitor"


# --- Part 5: inside, outside, transition from the map ----------------------------------------------------
GROUND = {
    "rooms": [{"area": "Living", "rects": [[0, 0, 6, 5]]}, {"area": "Garage", "rects": [[6, 0, 4, 5]], "transition": True}, {"area": "Garden South", "rects": [[0, 5.5, 10, 4]], "outside": True}],
    "hull": [],
    "devices": [],
}
UPPER = {"rooms": [{"area": "Bed", "rects": [[0, 0, 6, 5]]}, {"area": "Terrace Upper", "rects": [[6, 0, 4, 5]], "outside": True}], "hull": [], "devices": []}


def test_sides_from_the_map_and_the_area():
    g = {**GROUND, "devices": [{"id": "binary_sensor.m_living", "x": 2, "y": 2}, {"id": "binary_sensor.m_garage", "x": 8, "y": 2}, {"id": "binary_sensor.m_garden", "x": 3, "y": 7}]}
    u = {**UPPER, "devices": [{"id": "binary_sensor.m_terrace", "x": 8, "y": 2}]}  # above the garage of the ground floor
    sensors = {
        "binary_sensor.m_living": "Living",
        "binary_sensor.m_garage": "Garage",
        "binary_sensor.m_garden": "Garden South",
        "binary_sensor.m_terrace": "Terrace Upper",
        "binary_sensor.m_cellar": "Cellar",
        "binary_sensor.m_shed": "Shed",
        "binary_sensor.m_living2": "Living",
        "binary_sensor.m_nothing": "Store room",
    }
    areas = {"Cellar": {"labels": ["inside"]}, "Shed": {"floor": "Outside", "floor_icon": "mdi:tree"}}
    out = sd.geo_sides(sensors, {"Ground": g, "Upper": u}, areas, {})
    assert out["binary_sensor.m_living"] == {"side": "inside", "source": "hull", "room": "Living"}
    assert out["binary_sensor.m_garage"]["side"] == "transition"
    assert out["binary_sensor.m_garden"]["side"] == "outside" and out["binary_sensor.m_terrace"]["side"] == "outside"
    assert out["binary_sensor.m_cellar"] == {"side": "inside", "source": "label"}
    assert out["binary_sensor.m_shed"] == {"side": "outside", "source": "floor"}
    assert out["binary_sensor.m_living2"] == {"side": "inside", "source": "map"} or out["binary_sensor.m_living2"]["side"] == "inside"
    assert "binary_sensor.m_nothing" not in out  # neither map nor area says anything → learned
    own = sd.geo_sides({"binary_sensor.m_living": "Living"}, {"Ground": g}, {}, {"Living": "transition"})
    assert own["binary_sensor.m_living"] == {"side": "transition", "source": "owner"}


def test_learned_behaviour_never_overrides_the_map_only_asks():
    learned = {"binary_sensor.m_living": {"side": "outside", "why": "fires while nobody is home", "votes_inside": 1, "votes_outside": 9}, "binary_sensor.x": {"side": "unknown"}}
    merged, conflicts = sd.merge(learned, {"binary_sensor.m_living": {"side": "inside", "source": "hull"}})
    assert merged["binary_sensor.m_living"]["side"] == "inside" and merged["binary_sensor.m_living"]["learned"] == "outside"
    assert conflicts and conflicts[0]["sensor"] == "binary_sensor.m_living"
    assert merged["binary_sensor.x"]["source"] == "learned"


def test_service_applies_sides_and_answers_the_question(svc):
    v = svc.sides_view()
    assert "sensors" in v and "areas" in v
    area = v["areas"][0]
    svc.set_area_side({"area": area, "side": "transition"})
    assert svc.sides_view()["override"][area] == "transition"
    with pytest.raises(ValueError):
        svc.set_area_side({"area": area, "side": "roof"})
    svc.set_area_side({"area": area, "side": "auto"})
    assert area not in svc.sides_view()["override"]


def test_ui_parts():
    for part in ("function incRate", "function incTop", "data-incv", "api/incidents/rate", "api/incidents/exception", "function sidesCard", "api/area_side", 'id="peAsTrans"', ".hmroom.trans"):
        assert part in HTML, part
    for key in ("inc_rate", "inc_v_me", "inc_v_suspicious", "inc_quieter", "inc_prop", "inc_like", "sd_title", "sd_src_hull", "hm_as_trans", "q_side_conflict", "opt_doctor_stuck"):
        assert HTML.count(key + ":") == 2, key
