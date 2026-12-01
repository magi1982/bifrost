"""0.26: daily scorecard – what Bifrost said next to what hindsight knows."""

from datetime import UTC, datetime, timedelta

from bifrost_app import scorecard

T0 = datetime(2026, 11, 2, 0, 0, tzinfo=UTC)


def _seg(a, b, label):
    return {"start": T0 + timedelta(hours=a), "end": T0 + timedelta(hours=b), "label": label}


def _dec(h, state):
    return {"ts": (T0 + timedelta(hours=h)).isoformat(), "state": state}


def test_judge_rules():
    assert scorecard.judge("away", "empty") == "right"
    assert scorecard.judge("away", "home") == "wrong_empty"
    assert scorecard.judge("asleep", "home") == "right"
    assert scorecard.judge("home", "empty") == "wrong_home"
    assert scorecard.judge("unknown", "home") == "unclear"
    assert scorecard.judge("home", "unclear") == "no_truth"
    assert scorecard.judge(None, "home") == "no_truth"


def test_score_counts_minutes_and_hours():
    segs = [_seg(0, 8, "home"), _seg(8, 12, "empty"), _seg(12, 24, "home")]
    dec = [_dec(0, "asleep"), _dec(8, "unknown"), _dec(9, "away"), _dec(12, "away"), _dec(13, "home")]
    r = scorecard.score(segs, dec, T0, T0 + timedelta(hours=24), datetime.fromisoformat)
    m = r["minutes"]
    # 0.31: the first 5 min of an arrival are forgiven (as in hindsight) – unclear, not wrong
    assert m["right"] == (8 + 3 + 11) * 60 and m["unclear"] == 65 and m["wrong_empty"] == 55 and m["wrong_home"] == 0
    assert r["right_pct"] == round(100 * 22 / 24)
    assert len(r["hours"]) == 24 and r["hours"][12]["result"] == "wrong_empty" and r["hours"][8]["result"] == "unclear"


def test_unknown_truth_does_not_count():
    r = scorecard.score([], [_dec(0, "home")], T0, T0 + timedelta(hours=2), datetime.fromisoformat)
    assert r["right_pct"] is None and r["minutes"]["no_truth"] == 120


def test_last_day_ends_at_full_hour():
    now = T0 + timedelta(days=1, minutes=37)
    r = scorecard.last_day([_seg(0, 25, "home")], [_dec(0, "home")], now, datetime.fromisoformat)
    assert r["to"] == (T0 + timedelta(days=1)).isoformat() and r["right_pct"] == 100
