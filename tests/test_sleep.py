"""0.26: Bifrost says "asleep" at night without a sleep switch (bug: "home" the whole night)."""

from datetime import UTC, datetime, timedelta

from bifrost_app.brain import Brain
from bifrost_app.engine import ASLEEP, AWAY, HOME, UNKNOWN, Decision
from bifrost_app.store import Store


def _p(home, asleep, away):
    return {"home": home, "asleep": asleep, "away": away}


def test_home_becomes_asleep_when_asleep_is_likely():
    d = Brain._derive_sleep(Decision(HOME, 92, ["Phone A is home"]), _p(14, 78, 8))
    assert d.state == ASLEEP and d.reasons[0].startswith("Night time") and "Phone A is home" in d.reasons


def test_stays_home_when_not_sure_or_awake_is_likelier():
    assert Brain._derive_sleep(Decision(HOME, 92, []), _p(30, 62, 8)).state == HOME  # below 70 %
    assert Brain._derive_sleep(Decision(HOME, 92, []), _p(55, 37, 8)).state == HOME


def test_other_states_are_left_alone():
    for st in (AWAY, UNKNOWN, ASLEEP):
        assert Brain._derive_sleep(Decision(st, 80, []), _p(5, 90, 5)).state == st


def _local(hour: int) -> datetime:
    base = datetime.now().astimezone().replace(hour=hour, minute=0, second=0, microsecond=0)
    return base.astimezone(UTC)


def _night(tmp_path, motion_at=None):
    b = Brain(Store(str(tmp_path / "b.db")), {})
    now = _local(2)
    b.motion_last = motion_at(now) if motion_at else None
    b.started_at = now - timedelta(hours=3)  # 0.50: the app runs for a while – the quiet hold counts from the start
    states = {"device_tracker.phone_a": {"state": "home"}}
    d, _ = b.tick(Decision(HOME, 92, ["Phone A is home"], 100, ["Phone A"], now), states, now)
    return d


def test_a_quiet_night_with_phones_home_is_asleep(tmp_path):
    assert _night(tmp_path).state == ASLEEP


def test_motion_inside_at_night_wakes_the_house(tmp_path):
    assert _night(tmp_path, lambda now: now - timedelta(minutes=5)).state == HOME


def test_daytime_stays_home(tmp_path):
    b = Brain(Store(str(tmp_path / "b.db")), {})
    now = _local(14)
    d, _ = b.tick(Decision(HOME, 92, ["Phone A is home"], 100, ["Phone A"], now), {}, now)
    assert d.state == HOME
