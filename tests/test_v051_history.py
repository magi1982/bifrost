"""0.51 (part A): the 24 h history – names for door moves, lanes per person, flags and change times in the app."""

import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from demo import build

from bifrost_app import history24

ROOT = Path(__file__).parents[1]
APP = ROOT / "bifrost" / "app" / "bifrost_app"
HTML = (APP / "static" / "index.html").read_text(encoding="utf-8")
T0 = datetime(2026, 12, 3, 7, 0, tzinfo=UTC)


def _ts(minutes: int) -> str:
    return (T0 + timedelta(minutes=minutes)).isoformat()


def test_phone_within_5_min_names_the_door_and_merges():
    moves = [
        {"ts": _ts(0), "kind": "out", "door": "Front door", "who": None},
        {"ts": _ts(3), "kind": "out", "door": None, "who": "Person A"},
    ]
    out = history24.guess_names(moves, ["Kid C"])
    assert len(out) == 1  # one move with name and door, not two
    assert out[0]["who"] == "Person A" and out[0]["door"] == "Front door" and out[0]["est"] is False


def test_phone_too_late_or_other_direction_does_not_match():
    moves = [
        {"ts": _ts(0), "kind": "out", "door": "Front door", "who": None},
        {"ts": _ts(9), "kind": "out", "door": None, "who": "Person A"},  # more than 5 min
        {"ts": _ts(20), "kind": "in", "door": "Garage door", "who": None},
        {"ts": _ts(21), "kind": "out", "door": None, "who": "Person B"},  # other direction
    ]
    out = history24.guess_names(moves, [])
    doors = [m for m in out if m["door"]]
    assert all(m["who"] is None and m["who_guess"] == [] and m["est"] is False for m in doors)
    assert len(out) == 4


def test_person_without_device_is_an_estimate_and_follows_presence():
    moves = [
        {"ts": _ts(0), "kind": "out", "door": "Front door", "who": None},
        {"ts": _ts(60), "kind": "out", "door": "Front door", "who": None},  # Kid C is away already
        {"ts": _ts(120), "kind": "in", "door": "Front door", "who": None},
    ]
    out = history24.guess_names(moves, ["Kid C"])
    assert out[0]["who_guess"] == ["Kid C"] and out[0]["est"] is True
    assert out[1]["who_guess"] == [] and out[1]["est"] is False  # nobody fits → "Somebody"
    assert out[2]["who_guess"] == ["Kid C"] and out[2]["est"] is True


def test_two_people_without_device_both_fit():
    out = history24.guess_names([{"ts": _ts(0), "kind": "out", "door": "Front door", "who": None}], ["Kid C", "Kid D"])
    assert out[0]["who_guess"] == ["Kid C", "Kid D"] and out[0]["est"] is True


def test_lanes_only_household_with_device_flag():
    rows = [
        {"name": "Person A", "kind": "household", "state": "home"},
        {"name": "Kid C", "kind": "household", "state": "no_device", "estimate": "away"},
        {"name": "Guest", "kind": "visitor", "state": "home"},
    ]
    assert history24.lanes(rows) == [{"name": "Person A", "device": True, "now": "home"}, {"name": "Kid C", "device": False, "now": "away"}]


def test_status_has_lanes_and_named_moves(tmp_path):
    svc = build(str(tmp_path / "s.db"))
    svc.evaluate()
    now = datetime.now(UTC)
    svc.store.add_event(now - timedelta(minutes=30), "bifrost.block", "b", "blocks", "Evidence", "exit:binary_sensor.front_door", kind="block")
    st = svc.status_view()
    assert isinstance(st["lanes"], list) and all({"name", "device", "now"} <= set(r) for r in st["lanes"])
    door = [m for m in st["moves"] if m["door"]]
    assert door and all("who_guess" in m and "est" in m for m in door)


def test_guess_is_display_only():
    """The decision, Heimdall and the learning never read the guess."""
    for f in ("engine.py", "guard.py", "brain.py", "hindsight.py", "evidence.py"):
        txt = (APP / f).read_text(encoding="utf-8")
        assert "who_guess" not in txt and "history24" not in txt, f


def test_app_chart_flags_lanes_times_and_texts():
    assert "function h24Card(st)" in HTML and "h24Card(st)" in HTML.split("function viewStatus(){", 1)[1].split("\nfunction ", 1)[0]
    body = HTML.split("function h24Card(st){", 1)[1].split("\nfunction fmtDur", 1)[0]
    assert "MAXR=4" in body and "x0<lastEnd[r]+4" in body  # flags go to the next row, at most 4 rows
    assert "Math.min(x(ms)-8,W-R-w)" in body  # a flag stays inside the chart
    assert "h24Rows(" in body  # close change times go to the next row
    assert "url(#h24hatch)" in body  # a person without a device: hatched lane
    assert "data-tip=" in body and 'class="chart h24s"' in body
    assert ".h24s{overflow-x:auto" in HTML  # phone: the chart scrolls inside the card
    for k in ("h24_title", "h24_hint", "h24_how", "h24_somebody", "h24_est", "h24_axis", "h24_now", "h24_house", "h24_or", "h24_goes", "h24_comes"):
        assert len(re.findall(r"[{,]" + k + r':"', HTML)) == 2, k  # German and English
    assert 'h24_somebody:"Jemand"' in HTML and 'h24_somebody:"Somebody"' in HTML


def test_no_new_colours():
    body = HTML.split("var H24C=", 1)[1].split("\nfunction h24Card", 1)[0] + HTML.split("function h24Card(st){", 1)[1].split("\nfunction fmtDur", 1)[0]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b(?<!#fff)", body.replace("#fff", ""))  # only tokens, white text on the bar


def test_history_starts_with_the_state_before_the_window(tmp_path):
    from bifrost_app.store import Store

    s = Store(str(tmp_path / "h.db"))
    now = datetime.now(UTC)
    s.add_decision(now - timedelta(hours=30), "asleep", 90, [])
    s.add_decision(now - timedelta(hours=2), "home", 90, [])
    assert [h["state"] for h in s.history(24)] == ["home"]
    assert [h["state"] for h in s.history(24, with_start=True)] == ["asleep", "home"]  # the bar has no gap at the left
