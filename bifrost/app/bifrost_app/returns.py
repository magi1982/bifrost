"""0.50: expected return per person – when does each person usually come home, per kind of day?

Learned from the person timelines (tracker home/away), split into workday, weekend and holiday.
Only a help: it never changes the live decision. It gives one line in People and one push when a
person is much later than usual (push topic "patterns")."""

from __future__ import annotations

import statistics
from datetime import datetime, timedelta

MIN_AWAY = timedelta(minutes=30)  # shorter trips (the bin, the mailbox) are no "return"
MIN_SEEN = 4  # returns of one kind of day before Bifrost names a usual time
LATE_MIN = 60  # "much later": at least this many minutes …
LATE_SPREADS = 3  # … and at least this many spreads after the usual time
MAX_DAYS = 56


def _day_type(t: datetime, holidays: set) -> str:
    if t.date() in holidays:
        return "holiday"
    return "weekend" if t.weekday() >= 5 else "workday"


def learn(timelines: dict[str, list[tuple[datetime, str]]], holidays: set | None = None, now: datetime | None = None) -> dict:
    """{person: {day_type: {"median": minute of day, "spread": minutes, "seen": n}}} – local time."""
    holidays = holidays or set()
    out: dict[str, dict] = {}
    for name, tl in timelines.items():
        groups: dict[str, list[int]] = {}
        away_at = None
        for t, st in sorted(tl, key=lambda x: x[0]):
            if now is not None and now - t > timedelta(days=MAX_DAYS):
                continue
            if st == "away":
                away_at = away_at or t
            elif st == "home":
                if away_at is not None and t - away_at >= MIN_AWAY:
                    loc = t.astimezone()
                    if loc.date() == away_at.astimezone().date():  # a night away is no daily return
                        groups.setdefault(_day_type(loc, holidays), []).append(loc.hour * 60 + loc.minute)
                away_at = None
        res = {}
        for k, mins in groups.items():
            if len(mins) >= MIN_SEEN:
                med = statistics.median(mins)
                spread = statistics.median(abs(m - med) for m in mins)  # median distance: one odd day does not widen it
                res[k] = {"median": int(med), "spread": max(5, int(spread)), "seen": len(mins)}
        if res:
            out[name] = res
    return out


def usual(model: dict, name: str, day_type: str) -> dict | None:
    """The usual return for this kind of day; a holiday without its own value uses the weekend."""
    m = model.get(name) or {}
    return m.get(day_type) or (m.get("weekend") if day_type == "holiday" else None)


def late_by(entry: dict | None, away_since: datetime | None, now: datetime) -> int | None:
    """Minutes after the usual return when that is "much later" (else None). Only for a person who left today
    before the usual time – a person who left in the evening is not late."""
    if not entry or away_since is None:
        return None
    loc, left = now.astimezone(), away_since.astimezone()
    if left.date() != loc.date() or left.hour * 60 + left.minute >= entry["median"]:
        return None
    over = loc.hour * 60 + loc.minute - entry["median"]
    return over if over >= max(LATE_MIN, LATE_SPREADS * entry["spread"]) else None


def hm(minute: int) -> str:
    return f"{minute // 60:02d}:{minute % 60:02d}"


def push_text(name: str, entry: dict, over: int, lang: str) -> str:
    if lang == "de":
        return f"{name} ist noch nicht zu Hause – sonst um {hm(entry['median'])}, jetzt {over} min später."
    return f"{name} is not home yet – usually at {hm(entry['median'])}, now {over} min later."


def view(model: dict, name: str, day_type: str) -> dict | None:
    """For People: {"at": "17:40", "spread": 20, "day": "workday"} – the UI writes the words."""
    e = usual(model, name, day_type)
    return {"at": hm(e["median"]), "spread": e["spread"], "day": day_type, "seen": e["seen"]} if e else None
