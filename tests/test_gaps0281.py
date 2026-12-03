"""0.28.1 gaps and source outages, 0.28.2 sensor check and doorbell (example data only)."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from bifrost_app import blocks, outages, sensorcheck, special
from bifrost_app.engine import AWAY, HOME, UNKNOWN, Decision
from bifrost_app.live import NumericEvents
from bifrost_app.preprocess import EdgeFilter

T0 = datetime(2026, 12, 1, 20, 0, tzinfo=UTC)


def s(sec):
    return T0 + timedelta(seconds=sec)


# --- edges ----------------------------------------------------------------------------------------------
def test_same_value_after_a_gap_is_no_edge_a_real_change_counts_once():
    f = EdgeFilter()
    assert f.feed("binary_sensor.flur", "off", s(0)) == []
    assert [e.kind for e in f.feed("binary_sensor.flur", "unavailable", s(10))] == ["gap"]
    assert f.feed("binary_sensor.flur", "off", s(30)) == []  # back with the old value
    f.feed("binary_sensor.flur", "unavailable", s(40))
    assert [e.kind for e in f.feed("binary_sensor.flur", "on", s(60))] == ["on"]  # really changed during the gap
    f.feed("sensor.user", "Person A", s(0))
    f.feed("sensor.user", "unavailable", s(5))
    assert f.feed("sensor.user", "Person A", s(20)) == []  # the old text is nothing new
    f.feed("sensor.user", "unavailable", s(25))
    assert [e.state for e in f.feed("sensor.user", "Person B", s(40))] == ["Person B"]


def test_a_gap_does_not_end_a_mode():
    ev = [{"ts": s(0), "entity_id": "switch.abwesend", "kind": "on", "state": "on"}, {"ts": s(60), "entity_id": "switch.abwesend", "kind": "gap", "state": "unavailable"}]
    assert special.periods(ev, {"switch.abwesend"}, until=s(600))["switch.abwesend"] == [(s(0), s(600))]


# --- source outages ---------------------------------------------------------------------------------------
def test_miniserver_restart_is_one_outage_and_comes_back_complete():
    w = outages.OutageWatch()
    ids = [f"light.l{i}" for i in range(30)]
    for i, e in enumerate(ids):
        w.gone(e, "loxone", 113, s(i * 0.3))
    assert "loxone" in w.open and w.holding("light.l3", s(15))
    done = [w.back(e, s(20)) for e in ids]
    fin = [d for d in done if d][0]
    assert fin["source"] == "loxone" and fin["entities"] == 30 and fin["seconds"] == 20 and not w.open


def test_one_shaky_sensor_is_no_outage_and_a_long_outage_stops_holding():
    w = outages.OutageWatch()
    w.gone("sensor.co2", "zha", 40, s(0))
    assert not w.open and not w.holding("sensor.co2", s(5))
    for i in range(6):
        w.gone(f"binary_sensor.b{i}", "loxone", 50, s(i), access=i == 0)
    assert w.holding("binary_sensor.b1", s(500)) and not w.holding("binary_sensor.b1", s(700))
    assert [o.source for o in w.long_access(s(700))] == ["loxone"] and w.long_access(s(800)) == []  # push once


def test_ha_restart_is_an_outage_of_home_assistant():
    w = outages.OutageWatch()
    w.ha_down(s(0))
    fin = w.ha_up(s(90))
    assert fin["source"] == outages.HA and fin["seconds"] == 90


def test_summary_per_source():
    o = [{"source": "loxone", "start": s(i * 600).isoformat(), "end": s(i * 600 + 12).isoformat(), "seconds": 12, "entities": 30} for i in range(20)]
    r = outages.summary(o, s(20 * 600))[0]
    assert r["source"] == "loxone" and r["n24"] == 20 and r["s24"] == 240 and r["longest"] == 12


# --- sensor doctor ------------------------------------------------------------------------------------------
def test_gaps_of_an_outage_never_make_a_sensor_problem_own_drops_do():
    meta = {"binary_sensor.flur": {"category": "motion", "integration": "loxone"}, "binary_sensor.bad": {"category": "motion", "integration": "zha"}}
    ev, outs = [], []
    for d in range(4):
        for k in range(6):  # 6 Loxone restarts a day
            t = T0 + timedelta(days=d, hours=k)
            outs.append({"source": "loxone", "start": t.isoformat(), "end": (t + timedelta(seconds=20)).isoformat(), "seconds": 20, "entities": 30})
            ev += [{"ts": t.isoformat(), "entity_id": "binary_sensor.flur", "kind": "gap"}, {"ts": (t + timedelta(seconds=20)).isoformat(), "entity_id": "binary_sensor.flur", "kind": "off"}]
            tb = t + timedelta(minutes=30)  # the shaky one drops on its own
            ev += [{"ts": tb.isoformat(), "entity_id": "binary_sensor.bad", "kind": "gap"}, {"ts": (tb + timedelta(minutes=2)).isoformat(), "entity_id": "binary_sensor.bad", "kind": "on"}]
    doc = {p["entity_id"]: p for p in blocks.sensor_doctor(ev, meta, 4.0, {}, outs) if p["problem"] == "gaps"}
    assert "binary_sensor.flur" not in doc
    assert doc["binary_sensor.bad"]["count"] == 24 and "min in total" in doc["binary_sensor.bad"]["detail"]


# --- numbers -------------------------------------------------------------------------------------------------
def test_numbers_through_a_gap_give_no_event():
    n = NumericEvents()
    assert n.feed("sensor.co2", "600", s(0), "carbon_dioxide", "ppm") is None
    assert n.feed("sensor.co2", "unavailable", s(30), "carbon_dioxide", "ppm") is None
    assert n.feed("sensor.co2", "600", s(60), "carbon_dioxide", "ppm") is None


# --- access ---------------------------------------------------------------------------------------------------
def _svc(tmp_path):
    from demo import build

    return build(str(tmp_path / "g.db"))


def _ent(eid, area="Entrance"):
    dom = eid.split(".")[0]
    return SimpleNamespace(info=SimpleNamespace(entity_id=eid, domain=dom, name=eid, area=area, integration="loxone", text=eid), category="access", role="Identity")


def test_old_user_text_after_a_restart_is_no_access(tmp_path):
    svc = _svc(tmp_path)
    got = []
    svc.store.add_event = lambda *a, **k: got.append((a[5], k.get("kind")))
    txt, ev, ok = _ent("sensor.door_user"), _ent("event.door_access"), _ent("binary_sensor.door_access_ok")
    svc._on_identity(txt, "Person A", s(0), {})
    svc._on_identity(txt, "unavailable", s(10), {})
    svc._on_identity(txt, "Person A", s(30), {})  # back after the gap
    svc._on_identity(txt, "Person A", s(40), {"friendly_name": "x"})  # only an attribute changed
    assert sum(1 for g in got if g[1] == "access") == 1
    svc._on_identity(ev, "2026-12-01T19:26:05", s(50), {})  # restored event time stamp after a restart
    svc._on_identity(ev, "2026-12-01T19:26:05", s(70), {})
    svc._on_identity(ok, "on", s(51), {})  # the same door, within 10 s: counted once
    svc._on_identity(ok, "on", s(80), {})
    svc._on_identity(txt, "Person B", s(400), {})  # a real new user
    assert sum(1 for g in got if g[1] == "access") == 3


def test_outage_holds_the_decision_and_never_makes_the_house_empty(tmp_path):
    svc = _svc(tmp_path)
    svc.snap.decision = Decision(HOME, 90, ["Motion in the kitchen"], 100)
    for i in range(6):
        svc.outages.gone(f"binary_sensor.b{i}", "loxone", 50, s(i))
    d = svc._hold_for_outage(Decision(UNKNOWN, 30, ["Only 40% of signals are available"], 40), 6, s(30))
    assert d.state == HOME and d.confidence == 80 and d.reasons[0].startswith("Source out: loxone")
    d2 = svc._hold_for_outage(Decision(AWAY, 95, ["Proof says away"], 100), 0, s(30))
    assert d2.state == HOME and not d2.house_empty


# --- sensor check ------------------------------------------------------------------------------------------------
def _hind(start, end, label):
    return {"start": start, "end": end, "label": label}


def test_sensor_check_finds_harm_wrong_category_and_little_use():
    now = T0 + timedelta(days=10)
    meta = {
        "binary_sensor.flur": {"category": "motion", "name": "Flur"},
        "binary_sensor.praesenz_eg": {"category": "motion", "name": "Präsenz EG"},
        "light.aussen": {"category": "manual", "name": "Licht Weg"},
        "binary_sensor.kueche": {"category": "motion", "name": "Küche"},
        "calendar.birthdays": {"category": "calendar", "name": "Geburtstage"},
        "binary_sensor.keller": {"category": "motion", "name": "Keller"},
    }
    hind = {"segments": [_hind(T0 + timedelta(days=d, hours=1), T0 + timedelta(days=d, hours=4), "empty") for d in range(10)]}
    ev = []

    def onoff(eid, a, b):
        return [{"ts": a.isoformat(), "entity_id": eid, "kind": "on"}, {"ts": b.isoformat(), "entity_id": eid, "kind": "off"}]

    for d in range(10):
        day = T0 + timedelta(days=d)
        if d < 3:  # the hall sensor fires while the house is certainly empty (a rat?)
            ev += onoff("binary_sensor.flur", day + timedelta(hours=2), day + timedelta(hours=2, minutes=1))
        ev += onoff("binary_sensor.praesenz_eg", day + timedelta(hours=5), day + timedelta(hours=23))
        ev += onoff("binary_sensor.kueche", day + timedelta(hours=7), day + timedelta(hours=7, minutes=2))
    timers = {"light.aussen": [(f"2026-12-{d:02d}", 17 * 60 + 30) for d in range(1, 8)]}
    judged = {"binary_sensor.kueche": {"verdict": "valuable"}, "binary_sensor.keller": {"verdict": "nothing", "reason": "no_information"}}
    res = sensorcheck.check(ev, meta, hind, judged, 10, now, timers)
    by = {f["entity_id"]: f for f in res["findings"]}
    assert by["binary_sensor.flur"]["kind"] == "harm" and by["binary_sensor.flur"]["count"] == 3
    assert by["binary_sensor.praesenz_eg"]["key"] == "presence_group"
    assert by["light.aussen"]["key"] == "timer"
    assert by["calendar.birthdays"]["key"] == "says_nothing"
    assert by["binary_sensor.keller"]["kind"] == "little"
    assert "binary_sensor.kueche" not in by and res["counts"]["good"] == 1
    assert res["findings"][0]["kind"] == "harm"  # harm first
    again = sensorcheck.check(ev, meta, hind, judged, 10, now, timers, dismissed={"binary_sensor.flur": "fires_when_empty"})
    assert "binary_sensor.flur" not in {f["entity_id"] for f in again["findings"]}
    assert sensorcheck.check(ev, meta, hind, judged, 3, now)["ready"] is False


# --- doorbell -------------------------------------------------------------------------------------------------------
def test_doorbell_while_away_sends_a_push_and_explains_the_next_entry(tmp_path):
    svc = _svc(tmp_path)
    sent = []
    svc.send_notification = lambda m, test=False, **kw: sent.append(m) or True
    svc.snap.decision = Decision(AWAY, 90, [], 100)
    info = SimpleNamespace(entity_id="event.front_doorbell", domain="event", name="Klingel", area="Entrance", integration="loxone", text="event.front_doorbell klingel")
    bell = SimpleNamespace(info=info, category="openings", role="Noise")
    svc._doorbell(bell, s(0))
    svc._doorbell(bell, s(5))  # the same ring through a second entity
    assert len(sent) == 1 and svc.brain.rings == [s(0)]
