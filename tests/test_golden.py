"""0.26 golden days: whole days replayed through the real pipeline. A change may not make them worse."""

import json
import time

import pytest
from golden_replay import GOLDEN, load, replay

BASELINE = json.loads((GOLDEN / "baseline.json").read_text()) if (GOLDEN / "baseline.json").exists() else {}


@pytest.fixture(autouse=True)
def _utc(monkeypatch):
    if not hasattr(time, "tzset"):  # Windows: no tzset – start pytest with TZ=UTC0 (the C runtime reads it at start)
        if time.localtime(0).tm_hour != 0 or time.timezone != 0:
            pytest.skip("golden days need UTC as the local time zone: run with TZ=UTC0 on Windows")
        yield
        return
    monkeypatch.setenv("TZ", "UTC")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


@pytest.mark.parametrize("name", sorted(p.name for p in GOLDEN.glob("*.json") if p.name != "baseline.json"))
def test_golden_day(name, tmp_path, monkeypatch):
    day = load(name)
    r = replay(day, str(tmp_path / "g.db"), monkeypatch)
    sc = r["score"]
    exp = day.get("expect", {})
    assert sc["wrong_empty"] <= exp.get("max_wrong_empty_min", 0), sc
    base = BASELINE.get(name)
    if base is not None:
        assert sc["right_pct"] >= base - 2, f"{name}: {sc['right_pct']} % right, baseline {base} % – this change makes Bifrost worse"


def test_the_replay_catches_a_broken_sleep(tmp_path, monkeypatch):
    """Without the asleep step (the bug of 30.11.) the night must fail its baseline."""
    from bifrost_app.brain import Brain

    monkeypatch.setattr(Brain, "_derive_sleep", classmethod(lambda cls, d, prob: d))
    r = replay(load("night.json"), str(tmp_path / "g.db"), monkeypatch)
    assert r["score"]["right_pct"] < BASELINE["night.json"] - 2


def test_recorder_makes_an_anonymised_replayable_day(tmp_path, monkeypatch):
    import sys
    from datetime import UTC, datetime, timedelta
    from pathlib import Path

    from demo import build

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import record_golden

    db = str(tmp_path / "demo.db")
    build(db)
    day = (datetime.now(UTC) - timedelta(days=1)).date().isoformat()
    g = record_golden.record(db, day, 6)
    text = json.dumps(g)
    assert "phone_a" not in text and "Person A" not in text and "front_door" not in text  # anonymised
    assert all(k.split(".", 1)[1].rsplit("_", 1)[1].isdigit() for k in g["entities"])
    replay(g, str(tmp_path / "r.db"), monkeypatch)  # replays without errors
