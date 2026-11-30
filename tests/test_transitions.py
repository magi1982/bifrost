"""0.26: state with a memory – transitions, a hold against flicker only in the safe direction."""

from datetime import UTC, datetime, timedelta

from bifrost_app.engine import ASLEEP, AWAY, HOME, UNKNOWN, Decision
from bifrost_app.transitions import StateMachine

T0 = datetime(2026, 11, 2, 22, 0, tzinfo=UTC)


def _run(sm, states, step=1):
    out = []
    for i, st in enumerate(states):
        d, _ = sm.apply(Decision(st, 80, [f"why {st}"]), T0 + timedelta(minutes=i * step))
        out.append(d.state)
    return out


def test_falling_asleep_needs_five_minutes():
    sm = StateMachine()
    assert _run(sm, [HOME, ASLEEP, ASLEEP, ASLEEP, ASLEEP, ASLEEP, ASLEEP]) == [HOME, HOME, HOME, HOME, HOME, HOME, ASLEEP]
    assert sm.log[-1]["from"] == HOME and sm.log[-1]["to"] == ASLEEP and sm.log[-1]["why"] == "why asleep"


def test_waking_up_and_coming_home_count_at_once():
    sm = StateMachine({"state": ASLEEP, "since": T0.isoformat()})
    assert _run(sm, [HOME]) == [HOME]
    sm = StateMachine({"state": AWAY, "since": T0.isoformat()})
    assert _run(sm, [HOME]) == [HOME]


def test_a_short_unclear_dip_keeps_home_but_never_creates_away():
    sm = StateMachine()
    assert _run(sm, [HOME, UNKNOWN, HOME]) == [HOME, HOME, HOME]
    assert _run(sm, [UNKNOWN, UNKNOWN, UNKNOWN]) == [HOME, HOME, UNKNOWN]
    sm = StateMachine()
    assert _run(sm, [HOME, AWAY]) == [HOME, AWAY]  # Heimdall already checked "away" – no hold


def test_survives_a_restart():
    sm = StateMachine()
    _run(sm, [HOME, AWAY])
    sm2 = StateMachine(sm.dump())
    assert sm2.state == AWAY and sm2.view()["changes"][0]["to"] == AWAY
