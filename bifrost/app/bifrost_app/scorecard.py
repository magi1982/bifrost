"""Daily scorecard (0.26) – one number that says whether Bifrost gets better.

Hindsight labels the past (certainly home / certainly empty / unclear). The scorecard puts what Bifrost said at
the time next to it, minute by minute:

* right – said home/asleep/arriving while somebody was home, or "away" while the house was empty
* wrong empty – said "away" while somebody was home (the dangerous mistake)
* wrong home – said home/asleep while the house was empty (harmless, but the alarm stays off)
* unclear – Bifrost said "unclear" (or leaving) although the truth is known
* no truth – hindsight itself is not sure; these minutes do not count

``right_pct`` = right / minutes with a known truth. Every change to Bifrost must keep or improve it.
"""

from __future__ import annotations

from datetime import datetime, timedelta

HOME_LABEL, EMPTY_LABEL = "home", "empty"
SAID_HOME = ("home", "asleep", "arriving")
KEYS = ("right", "wrong_empty", "wrong_home", "unclear", "no_truth")


def _said_at(dec: list[tuple[datetime, str]], t: datetime) -> str | None:
    said = None
    for ts, st in dec:
        if ts > t:
            break
        said = st
    return said


def _truth_at(segments: list[dict], t: datetime) -> str | None:
    for s in segments:
        if s["start"] <= t < s["end"]:
            return s["label"]
    return None


def judge(said: str | None, truth: str | None) -> str:
    if truth not in (HOME_LABEL, EMPTY_LABEL) or said is None:
        return "no_truth"
    if said in ("away", "probably_away"):  # 0.26.2: "probably away" is judged as strictly as "away"
        return "right" if truth == EMPTY_LABEL else "wrong_empty"
    if said in SAID_HOME:
        return "right" if truth == HOME_LABEL else "wrong_home"
    return "unclear"


def score(segments: list[dict], decisions: list[dict], start: datetime, end: datetime, parse, step_min: int = 5) -> dict:  # noqa: ANN001
    """Minutes per result between start and end, plus one row per hour (the most frequent result)."""
    dec = sorted((parse(d["ts"]), d["state"]) for d in decisions)
    segs = sorted(segments, key=lambda s: s["start"])
    mins = dict.fromkeys(KEYS, 0)
    hours: list[dict] = []
    t = start
    cur_hour: dict[str, int] = {}
    hour_start = start
    while t < end:
        r = judge(_said_at(dec, t), _truth_at(segs, t))
        if r == "wrong_empty" and any(s["label"] == HOME_LABEL and s["start"] <= t < s["start"] + timedelta(minutes=5) for s in segs):
            r = "unclear"  # 0.31: same tolerance as hindsight – a few minutes of delay at an arrival are no mistake
        mins[r] += step_min
        cur_hour[r] = cur_hour.get(r, 0) + step_min
        t += timedelta(minutes=step_min)
        if t - hour_start >= timedelta(hours=1) or t >= end:
            worst = "wrong_empty" if cur_hour.get("wrong_empty") else max(cur_hour, key=cur_hour.get)
            hours.append({"from": hour_start.isoformat(), "result": worst, "minutes": dict(cur_hour)})
            cur_hour, hour_start = {}, t
    known = mins["right"] + mins["wrong_empty"] + mins["wrong_home"] + mins["unclear"]
    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "minutes": mins,
        "known_minutes": known,
        "right_pct": round(100 * mins["right"] / known) if known else None,
        "hours": hours,
    }


def last_day(segments: list[dict], decisions: list[dict], now: datetime, parse) -> dict:  # noqa: ANN001
    """The 24 hours that end at the last full hour (hindsight needs a little time after the fact)."""
    end = now.replace(minute=0, second=0, microsecond=0)
    return score(segments, decisions, end - timedelta(hours=24), end, parse)
