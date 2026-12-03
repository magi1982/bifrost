"""0.50 package P3 · Patterns: asleep only after a quiet hold inside the learned window (13), workday / weekend /
holiday habits (14), usual return per person with a push when much later (15), routines as one sentence (16),
the alarm system as a learning label – hindsight only, never the live decision (17)."""

from datetime import UTC, datetime, timedelta

from sim import household

from bifrost_app import alarm, calwords, hindsight, returns
from bifrost_app import routines as rt
from bifrost_app.brain import Brain, in_sleep_window
from bifrost_app.engine import ASLEEP, HOME, Decision
from bifrost_app.store import Store

MOTION = {"binary_sensor.hall_motion": {"category": "motion", "name": "Hall motion"}}


def _local(hour: int, minute: int = 0, days: int = 0) -> datetime:
    base = datetime.now().astimezone().replace(hour=hour, minute=minute, second=0, microsecond=0) + timedelta(days=days)
    return base.astimezone(UTC)


def _brain(tmp_path, meta=None, started=None):
    b = Brain(Store(str(tmp_path / "b.db")), {})
    b.meta = meta if meta is not None else dict(MOTION)
    b.started_at = started or _local(12, days=-1)
    return b


def _tick(b, now, states=None):
    d, _ = b.tick(Decision(HOME, 92, ["Phone A is home"], 100, ["Phone A"], now), states or {}, now)
    return d


# --- 13: asleep only after a quiet hold, inside the learned sleep window ------------------------------------------
def test_a_normal_night_is_asleep_after_the_quiet_hold(tmp_path):
    b = _brain(tmp_path)
    b.motion_last, b.motion_last_eid = _local(22, 50), "binary_sensor.hall_motion"
    assert _tick(b, _local(23, 5)).state == HOME  # motion 15 min ago: somebody is up
    d = _tick(b, _local(23, 25))  # 35 min quiet, inside the window
    assert d.state == ASLEEP
    assert _tick(b, _local(23, 40)).state == ASLEEP  # once named it stays


def test_a_nap_in_the_afternoon_stays_home(tmp_path):
    b = _brain(tmp_path)
    b.motion_last = _local(13, 0)
    for m in (0, 30, 59):
        assert _tick(b, _local(14, m)).state == HOME  # an hour without motion at 14:00 is no night


def test_a_late_night_is_asleep(tmp_path):
    b = _brain(tmp_path)
    b.motion_last, b.motion_last_eid = _local(1, 0), "binary_sensor.hall_motion"
    assert _tick(b, _local(1, 15)).state == HOME  # still up at 01:15
    assert _tick(b, _local(1, 35)).state == ASLEEP  # bed at 01:00, quiet for 35 min


def test_after_somebody_was_awake_the_hold_counts_again(tmp_path):
    b = _brain(tmp_path, meta={})
    b.manual_on = {"light.hall": _local(22, 59)}  # a light switched on by hand: somebody is up
    d = _tick(b, _local(23, 0))
    assert d.state == HOME and any("Not asleep" in r for r in d.reasons)
    b.manual_on = {}
    d = _tick(b, _local(23, 5))
    assert d.state == HOME and any("asleep in 15 min" in r for r in d.reasons)  # no stripes: it waits
    assert _tick(b, _local(23, 21)).state == ASLEEP


def test_after_a_restart_a_long_quiet_house_is_asleep_at_once(tmp_path):
    b = _brain(tmp_path, started=_local(2, 0))
    b.motion_last = _local(0, 30)  # restored from the store: quiet since 00:30
    assert _tick(b, _local(2, 0)).state == ASLEEP


def test_the_learned_window_has_a_margin_only_when_learned():
    default = {"from": 22 * 60 + 30, "to": 6 * 60 + 30}
    learned = {**default, "learned": True}
    assert not in_sleep_window(default, 7 * 60 + 30)
    assert in_sleep_window(learned, 7 * 60 + 30)  # a long weekend morning
    assert in_sleep_window(learned, 21 * 60 + 45)  # an early night
    assert not in_sleep_window(learned, 21 * 60)  # evening TV without motion is no night
    assert not in_sleep_window(learned, 14 * 60)


def test_the_048_fix_still_holds():
    prob = {"home": 11, "asleep": 64, "away": 25, "source": "evidence"}
    assert Brain._derive_sleep(Decision(HOME, 75, []), prob).state == ASLEEP


# --- 14: workday / weekend / holiday habits ----------------------------------------------------------------------
def _cal(words: dict) -> dict:
    return {"words": {w: {"effects": e} for w, e in words.items()}}


def test_day_type_from_calendar_words():
    learned = _cal({"ferien": {"day_type": "weekend", "holiday": True}, "training": {"person": "A"}})
    monday = datetime(2026, 11, 30, 9, tzinfo=UTC)
    saturday = datetime(2026, 12, 5, 9, tzinfo=UTC)
    assert calwords.day_type(monday, [], learned) == calwords.WORKDAY
    assert calwords.day_type(saturday, [], learned) == calwords.WEEKEND
    assert calwords.day_type(monday, ["Ferien Herbst"], learned) == calwords.HOLIDAY
    assert calwords.day_type(monday, ["Training"], learned) == calwords.WORKDAY


def test_holiday_days_from_spans_end_is_exclusive_at_midnight():
    learned = _cal({"ferien": {"holiday": True}})
    a = datetime(2026, 10, 5, 0, 0).astimezone()
    b = datetime(2026, 10, 8, 0, 0).astimezone()
    days = calwords.holiday_days({"ferien": [(a, b)]}, learned)
    assert days == {a.date(), a.date() + timedelta(days=1), a.date() + timedelta(days=2)}


def test_learn_marks_a_long_day_type_word_as_holiday():
    s = household(28)
    first = s.t - timedelta(days=20)
    cals = {"calendar.family": [{"summary": "Ferien", "start": (first + timedelta(days=7 * k)).isoformat(), "end": (first + timedelta(days=7 * k + 3)).isoformat()} for k in range(3)]}
    w = calwords.learn(cals, s.decisions, {}, {}, lambda v: datetime.fromisoformat(v) if isinstance(v, str) else v)
    ferien = (w.get("words") or {}).get("ferien")
    if ferien and (ferien.get("effects") or {}).get("day_type"):
        assert ferien["effects"].get("holiday") is True


def test_holiday_moments_get_their_own_habit():
    base = datetime(2026, 11, 2, 7, 30).astimezone()  # a Monday
    work = [base + timedelta(days=d) for d in range(0, 28) if (base + timedelta(days=d)).weekday() < 5][:12]
    off = [base.replace(hour=10) + timedelta(days=d) for d in range(28, 35)]
    groups = rt.cluster_times(work + off, "departure", {t.date() for t in off})
    keys = [k for k, _ in groups]
    assert any(k.startswith("holiday@10") for k in keys)
    assert all(t.hour == 7 for k, ts in groups if not k.startswith("holiday") for t in ts)  # days off never blur it


def test_applies_today_and_stable_ids():
    wd = {"id": "a", "goal": "departure", "tokens": ["x", "y"], "conditions": {"day_type": "workday"}}
    hol = {"id": "b", "goal": "departure", "tokens": ["x", "y"], "conditions": {"day_type": "holiday"}}
    assert rt.applies_today(wd, "workday") and not rt.applies_today(wd, "holiday")
    assert rt.applies_today({"conditions": {}}, "holiday")
    new = [{**hol, "id": "n1"}, {**wd, "id": "n2"}]
    old = [{"id": "a", "goal": "departure", "tokens": ["x", "y"]}]  # a plan from before 0.50 (no day type)
    out = {p["conditions"]["day_type"]: p["id"] for p in rt.stabilise(new, old)}
    assert out["workday"] == "a" and out["holiday"] == "n1"  # the workday plan keeps its id


def test_hygiene_keeps_a_holiday_twin_apart():
    a = {"goal": "departure", "tokens": ["x", "y"], "precision": 0.9, "seen": 10, "conditions": {"weekdays": ["mon"], "day_type": "workday"}}
    b = {"goal": "departure", "tokens": ["x", "y"], "precision": 0.9, "seen": 6, "conditions": {"weekdays": ["mon"], "day_type": "holiday"}}
    assert len(rt.hygiene([a, b])) == 2


def test_mine_with_holidays_finds_holiday_plans():
    s = household(28)
    outs = rt.outcomes_from_decisions(s.decisions, lambda v: datetime.fromisoformat(v))
    hol = {(s.t - timedelta(days=d)).astimezone().date() for d in range(1, 12)}
    plans = rt.mine(s.events, outs, holidays=hol)
    assert plans
    for p in plans:
        assert p["conditions"]["day_type"] in ("workday", "weekend", "holiday", "all")


# --- 15: expected return per person --------------------------------------------------------------------------------
def _timeline(days: int, back_h: int, back_m: int, start: datetime) -> list:
    out = []
    for d in range(days):
        day = start + timedelta(days=d)
        if day.weekday() >= 5:
            continue
        out.append((day.replace(hour=7, minute=30), "away"))
        out.append((day.replace(hour=back_h, minute=back_m + (d % 3) * 5), "home"))
    return out


def test_usual_return_per_person_and_late_push_rule():
    start = datetime(2026, 11, 2).astimezone()
    model = returns.learn({"Person A": _timeline(21, 17, 30, start)}, set(), start + timedelta(days=21))
    e = returns.usual(model, "Person A", "workday")
    assert e and e["seen"] >= returns.MIN_SEEN and "17:3" in returns.hm(e["median"])
    today = (start + timedelta(days=22)).replace(hour=7, minute=40)
    assert returns.late_by(e, today, today.replace(hour=18, minute=0)) is None  # a bit late is normal
    over = returns.late_by(e, today, today.replace(hour=19, minute=0))
    assert over is not None and over >= returns.LATE_MIN
    assert returns.late_by(e, today.replace(hour=18), today.replace(hour=20)) is None  # left after the usual time
    assert returns.usual(model, "Person A", "holiday") is None  # no weekend values to fall back to
    v = returns.view(model, "Person A", "workday")
    assert v["at"] == returns.hm(e["median"]) and v["day"] == "workday"
    assert "Person A" in returns.push_text("Person A", e, over, "en")


def test_the_late_push_respects_the_topic_switch_and_comes_once(tmp_path):
    # the push logic is small: drive it with a stub service to keep the test fast
    sent = []

    class Stub:
        language = "en"
        store = Store(str(tmp_path / "p.db"))

        def __init__(self):
            self.extra = {"ledger": {"people": [{"id": "pa", "name": "Person A", "kind": "resident", "state": "away"}]}}
            self.brain = type("B", (), {})()
            e = {"median": 17 * 60 + 30, "spread": 10, "seen": 10}
            self.brain.returns = {"Person A": {"workday": e, "weekend": e}}
            self.brain.day_type = lambda now: "workday"
            self.topics = {"patterns": True}

        def send_notification(self, text, topic=None):
            if topic and not self.topics.get(topic, True):
                return False
            sent.append((text, topic))
            return True

    from bifrost_app.service import BifrostService as S

    st = Stub()
    left = datetime.now().astimezone().replace(hour=7, minute=30, second=0, microsecond=0)
    st._away_since = {"pa": left.astimezone(UTC)}
    st.topics["patterns"] = False
    S._late_push(st, left.replace(hour=19).astimezone(UTC))
    assert sent == []  # the owner switched "patterns" off
    st.topics["patterns"] = True
    S._late_push(st, left.replace(hour=19).astimezone(UTC))
    S._late_push(st, left.replace(hour=19, minute=30).astimezone(UTC))
    assert len(sent) == 1 and sent[0][1] == "patterns" and "Person A" in sent[0][0]


# --- 16: routines as one plain sentence ----------------------------------------------------------------------------
def test_routine_sentence_in_german_and_english():
    p = {"goal": "departure", "who": ["Person A"], "conditions": {"day_type": "workday", "weekdays": ["mon", "tue", "wed", "thu", "fri"], "time": {"typical": "07:40"}}}
    s = rt.sentence(p, ["Front door", "Garage door", None])
    assert s["de"] == "Werktags verlässt Person A das Haus gegen 07:40 – meist nach: Front door, dann Garage door."
    assert s["en"] == "On workdays at about 07:40, Person A leaves the house – usually after: Front door, then Garage door."
    two = rt.sentence({"goal": "arrival", "who": ["Person A", "Person B"], "conditions": {"day_type": "holiday", "time": {"typical": "18:00"}}}, [])
    assert two["de"] == "An freien Tagen kommen Person A und Person B nach Hause gegen 18:00."
    assert two["en"] == "On days off at about 18:00, Person A and Person B come home."
    some = rt.sentence({"goal": "bedtime", "conditions": {"weekdays": ["fri", "sat"]}}, [])
    assert some["de"] == "Am Fr, Sa geht jemand schlafen." and some["en"] == "On Fri, Sat, somebody goes to bed."


# --- 17: the alarm system as a learning label ------------------------------------------------------------------------
def _ev(t, eid, state, kind="state"):
    return {"ts": t.isoformat(), "entity_id": eid, "state": state, "kind": kind, "category": "", "role": "", "name": eid}


def test_shell_by_a_person_proves_home_until_the_next_change():
    t0 = datetime(2026, 11, 30, 22, 0, tzinfo=UTC)
    cfg = {"state_entity": "input_select.alarm", "by_entity": "input_select.alarm_by"}
    ev = [
        _ev(t0 - timedelta(seconds=10), "input_select.alarm_by", "nfc"),
        _ev(t0, "input_select.alarm", "shell"),
        _ev(t0 + timedelta(hours=8), "input_select.alarm_by", "automation"),
        _ev(t0 + timedelta(hours=8, seconds=5), "input_select.alarm", "off"),
    ]
    spans = alarm.proof_spans(ev, cfg)
    assert spans == [(t0, t0 + timedelta(hours=8, seconds=5), "input_select.alarm", "home")]
    # an automation switched to shell: no proof (it may follow Bifrost's own recommendation)
    ev[0] = _ev(t0 - timedelta(seconds=10), "input_select.alarm_by", "automation")
    assert alarm.proof_spans(ev, cfg) == []


def test_alarm_panel_by_a_person_is_a_home_label_and_counted():
    t0 = datetime(2026, 11, 30, 22, 0, tzinfo=UTC)
    panel = "alarm_control_panel.house"
    ev = [
        _ev(t0 - timedelta(hours=1), "binary_sensor.hall_motion", "on", "on"),
        _ev(t0 - timedelta(seconds=30), "sensor.keypad", "code", "access"),
        _ev(t0, panel, "armed_night"),
        _ev(t0 + timedelta(hours=9), panel, "disarmed"),
        _ev(t0 + timedelta(hours=9, minutes=5), "binary_sensor.hall_motion", "on", "on"),
    ]
    r = hindsight.label(ev, {"binary_sensor.hall_motion": {"category": "motion"}})
    assert r["stats"]["alarm_labels"] == 1
    assert any(s["why"] == "alarm_armed_night" and s["label"] == hindsight.HOME for s in r["segments"])
    # without an access event just before, the same change teaches nothing (an automation, maybe Bifrost's echo)
    r2 = hindsight.label([e for e in ev if e["kind"] != "access"], {"binary_sensor.hall_motion": {"category": "motion"}})
    assert r2["stats"]["alarm_labels"] == 0


def test_the_alarm_never_reaches_the_live_decision():
    import inspect

    from bifrost_app import engine, guard

    for mod in (engine, guard):
        src = inspect.getsource(mod)
        assert "proof_spans" not in src and "alarm_labels" not in src
