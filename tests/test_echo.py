"""0.22 echo guard: Bifrost never learns from a signal that only follows its own result."""

from datetime import UTC, datetime, timedelta

from bifrost_app import echo, hindsight
from bifrost_app.balance import gate
from bifrost_app.store import Store

T0 = datetime(2026, 11, 2, 8, tzinfo=UTC)
META = {"input_select.loxone_mode": {"category": "mode_learn"}, "input_boolean.party": {"category": "mode_learn"}, "alarm_control_panel.house": {"category": "security"}}


def _own(n):
    """Bifrost's "empty confirmed" goes on every day at 8:00 and off at 17:00."""
    out = []
    for d in range(n):
        out.append([(T0 + timedelta(days=d)).isoformat(), echo.CONFIRMED, "on"])
        out.append([(T0 + timedelta(days=d, hours=9)).isoformat(), echo.CONFIRMED, "off"])
    return out


def test_a_mode_set_by_another_system_from_bifrosts_result_is_detected():
    own = _own(5)
    events = []
    for d in range(5):
        # Loxone follows 1 minute later; the party mode is set by a person at random times
        events.append({"entity_id": "input_select.loxone_mode", "kind": "change", "state": "Away", "ts": T0 + timedelta(days=d, minutes=1)})
        events.append({"entity_id": "input_select.loxone_mode", "kind": "change", "state": "Home", "ts": T0 + timedelta(days=d, hours=9, minutes=2)})
        events.append({"entity_id": "input_boolean.party", "kind": "on", "ts": T0 + timedelta(days=d, hours=11, minutes=7 * d)})
    res = echo.detect(events, own, META)
    assert res["input_select.loxone_mode"]["follows"] and res["input_select.loxone_mode"]["share"] == 1.0
    assert not res["input_boolean.party"]["follows"]
    # the owner says a person sets it – then it is not flagged
    assert not echo.detect(events, own, META, {"input_select.loxone_mode"})["input_select.loxone_mode"]["follows"]


def test_own_changes_are_recorded_and_the_whitelist_is_kept():
    st = Store(":memory:")
    echo.record(st, echo.CONFIRMED, "on", T0)
    assert echo.load(st) == [[T0.isoformat(timespec="seconds"), echo.CONFIRMED, "on"]]
    assert echo.confirmed_on(echo.load(st)) == [T0]
    assert echo.set_person_made(st, "input_boolean.x", True) == {"input_boolean.x"}
    assert echo.whitelist(st) == {"input_boolean.x"}
    assert echo.set_person_made(st, "input_boolean.x", False) == set()


def test_outlet_records_changes_of_its_own_binary_entities():
    from bifrost_app.outlet import Outlet

    class Client:
        def set_state(self, *a):
            pass

    st = Store(":memory:")
    out = Outlet(Client(), st, 30, "test")
    out.set_state(echo.CONFIRMED, "off", {})
    out.set_state(echo.CONFIRMED, "off", {})
    out.set_state(echo.CONFIRMED, "on", {})
    out.set_state("sensor.bifrost_state", "away", {})
    assert [x[1:] for x in echo.load(st)] == [[echo.CONFIRMED, "on"]]


def test_alarm_armed_right_after_bifrosts_signal_is_no_proof_unless_a_person_armed_it():
    confirmed = [T0]
    armed = {"entity_id": "alarm_control_panel.house", "kind": "change", "state": "armed_away", "ts": T0 + timedelta(minutes=1)}
    assert echo.armed_by_bifrost(T0 + timedelta(minutes=1), confirmed, [armed])
    code = {"entity_id": "sensor.keypad", "kind": "access", "state": "user 1", "ts": T0 + timedelta(seconds=30)}
    assert not echo.armed_by_bifrost(T0 + timedelta(minutes=1), confirmed, [code, armed])
    assert not echo.armed_by_bifrost(T0 + timedelta(hours=2), confirmed, [])
    # in a real empty stretch of the demo household: only an alarm armed by a person relabels it
    from sim import META as SIM_META
    from sim import SIDES, household

    sim = household(3)
    base = hindsight.label(sim.events, SIM_META, SIDES)
    gap = next(x for x in base["segments"] if x["label"] == hindsight.EMPTY)
    mid = gap["start"] + (gap["end"] - gap["start"]) / 2

    def alarm(t):
        return [
            {"ts": t.isoformat(), "entity_id": "alarm_control_panel.house", "kind": "on", "state": "armed_away"},
            {"ts": (t + timedelta(minutes=30)).isoformat(), "entity_id": "alarm_control_panel.house", "kind": "off", "state": "disarmed"},
        ]

    def why_at(r, t):
        return next(x["why"] for x in r["segments"] if x["start"] <= t <= x["end"])

    t = mid
    assert why_at(hindsight.label(sim.events + alarm(t), SIM_META, SIDES), t + timedelta(minutes=5)) == "alarm_armed_away"
    by_bifrost = hindsight.label(sim.events + alarm(t), SIM_META, SIDES, confirmed=[t - timedelta(minutes=1)])
    assert why_at(by_bifrost, t + timedelta(minutes=5)) != "alarm_armed_away"
    keypad = {"ts": (t - timedelta(seconds=30)).isoformat(), "entity_id": "sensor.keypad", "kind": "access", "state": "user 1"}
    by_person = hindsight.label(sim.events + alarm(t) + [keypad], SIM_META, SIDES, confirmed=[t - timedelta(minutes=1)])
    assert why_at(by_person, t + timedelta(minutes=5)) == "alarm_armed_away"


def test_release_gate_waits_until_every_echo_is_confirmed():
    k = {"wrong_empty": 0}
    first = T0 - timedelta(days=60)
    assert not gate(first, 99, k, 100, T0, 1, echo_open=1)["passed"]
    assert any(c["id"] == "echo" and c["ok"] for c in gate(first, 99, k, 100, T0, 1, echo_open=0)["checks"])
