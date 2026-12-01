"""0.28.2: sensor check – does every used signal help, is it in the right category, does it do harm? (pure logic)

Runs with the learning job. It reads only and never changes a setting: every finding is a suggestion with numbers.
Kinds of findings, most important first:
* harm      – fires while hindsight says the house was certainly empty (it can block "empty"), or follows Bifrost
* category  – its behaviour does not fit its category (presence group, timer, window, outdoor, a constant number)
* little    – brings nothing for 14 days (no weight, never part of a pattern) or a kind that says nothing (birthdays …)
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timedelta

MIN_DAYS = 7  # before this, "too few days"
HARM_MIN = 3  # fired at least this often while the house was certainly empty
ON_SHARE = 0.5  # motion on for more than half of the time = a presence group
TIMER_DAYS = 3  # switched on at the same minute (±5) on this many days = a timer
WINDOW_OPEN_H = 2.0  # a "door" that is open this long on median and opens rarely looks like a window
HARM_CATS = ("motion", "manual", "media")  # a door that opens while empty IS an entry – it ends the empty stretch
OUTDOOR = re.compile(r"aussen|außen|outdoor|outside|garten|garden|terrasse|terrace|einfahrt|driveway|sitzplatz|pergola|pool|vorplatz", re.I)
SAYS_NOTHING = re.compile(r"geburtstag|birthday|geocoded|feiertag|holiday", re.I)
ORDER = {"harm": 0, "category": 1, "little": 2}


def _t(v) -> datetime:  # noqa: ANN001
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


EDGE = timedelta(minutes=3)  # leaving and coming home happen at the edges of an empty stretch – they never count


def _empty_inside(segs: list[dict], t: datetime) -> bool:
    """Is t well inside a stretch that hindsight labels "certainly empty"?"""
    return any(s["label"] == "empty" and s["start"] + EDGE <= t < s["end"] - EDGE for s in segs)


def check(  # noqa: C901
    events: list[dict],
    meta: dict[str, dict],
    hind: dict,
    judged: dict[str, dict],
    days: float,
    now: datetime,
    timers: dict[str, list] | None = None,
    echo_ids: set[str] | None = None,
    dismissed: dict[str, str] | None = None,
) -> dict:
    """events: store rows; meta: entity → {category, name, area, integration, window, outside}; hind: hindsight.label();
    judged: value.judge(); timers: OriginLearner.dump(); dismissed: entity → finding key the owner dismissed."""
    dismissed = dismissed or {}
    echo_ids = echo_ids or set()
    out: list[dict] = []
    if days < MIN_DAYS:
        return {"ready": False, "days": round(days, 1), "need": MIN_DAYS, "findings": [], "counts": {}}
    segs = sorted(hind.get("segments") or [], key=lambda s: s["start"])
    fired_empty: dict[str, list[datetime]] = defaultdict(list)
    on_s: dict[str, float] = defaultdict(float)
    opens: dict[str, int] = defaultdict(int)
    open_h: dict[str, list[float]] = defaultdict(list)
    since: dict[str, datetime] = {}
    offs: dict[str, int] = defaultdict(int)
    first = None
    for e in sorted(events, key=lambda x: str(x["ts"])):
        eid, k = e["entity_id"], e.get("kind")
        t = _t(e["ts"])
        first = first or t
        if k == "on":
            since.setdefault(eid, t)
            if (meta.get(eid) or {}).get("category") in HARM_CATS and _empty_inside(segs, t):
                fired_empty[eid].append(t)
            if (meta.get(eid) or {}).get("category") == "openings":
                opens[eid] += 1
        elif k in ("off", "gap") and eid in since:
            dur = min((t - since.pop(eid)).total_seconds(), 12 * 3600)  # one stretch counts at most 12 h
            if k == "off":
                on_s[eid] += dur
                offs[eid] += 1
            if (meta.get(eid) or {}).get("category") == "openings" and k == "off":
                open_h[eid].append(dur / 3600)
    span = max(1.0, ((now - first).total_seconds() if first else days * 86400))

    def add(eid: str, kind: str, key: str, detail: str, suggest: dict, **nums: object) -> None:
        if dismissed.get(eid) == key:
            return
        m = meta.get(eid) or {}
        out.append({"entity_id": eid, "name": m.get("name") or eid, "category": m.get("category"), "kind": kind, "key": key, "detail": detail, "suggest": suggest, **nums})

    timer_ids = set()
    for eid, rows in (timers or {}).items():
        by_min: dict[int, set] = defaultdict(set)
        for day, minute in rows:
            for w in range(-5, 6):
                by_min[int(minute) + w].add(day)
        if by_min and max(len(v) for v in by_min.values()) >= TIMER_DAYS:
            timer_ids.add(eid)
    for eid, m in meta.items():
        cat = m.get("category") or ""
        name = f"{m.get('name') or ''} {eid} {m.get('area') or ''}"
        if eid in echo_ids:
            add(eid, "harm", "echo", "follows Bifrost's own entities – never learned", {})
            continue
        times = fired_empty.get(eid, [])
        if cat in HARM_CATS and len(times) >= HARM_MIN:
            when = ", ".join(t.astimezone().strftime("%a %H:%M") for t in times[-3:])
            iso = [t.isoformat(timespec="minutes") for t in times[-5:]]
            add(eid, "harm", "fires_when_empty", f"fired {len(times)}× while the house was certainly empty ({when})", {"category": "noise"}, count=len(times), times=iso)
            continue
        if cat == "motion":
            share = on_s.get(eid, 0.0) / span
            if offs.get(eid, 0) >= 3 and share > ON_SHARE:  # only real on → off pairs count
                add(eid, "category", "presence_group", f"on {round(share * 100)} % of the time – a presence group, not motion", {"kind": "floor_group"}, share=round(share, 2))
                continue
            if not m.get("outside") and OUTDOOR.search(name):
                add(eid, "category", "outdoor", "an outdoor sensor that counts as motion inside", {"outside": True})
                continue
        if cat == "manual" and eid in timer_ids:
            add(eid, "category", "timer", f"switches at the same minute on {TIMER_DAYS} or more days – a timer, not a person", {"category": "noise"})
            continue
        if cat == "openings" and not m.get("window"):
            hs = sorted(open_h.get(eid, []))
            per_day = opens.get(eid, 0) / days
            if len(hs) >= 3 and hs[len(hs) // 2] >= WINDOW_OPEN_H and per_day <= 3:
                add(eid, "category", "window", f"open {hs[len(hs) // 2]:.1f} h on median, {per_day:.1f}× per day – a window, not a door", {"window": True}, hours=round(hs[len(hs) // 2], 1))
                continue
        if SAYS_NOTHING.search(name):
            add(eid, "little", "says_nothing", "says nothing about presence", {"status": "ignored"})
            continue
        j = judged.get(eid) or {}
        if j.get("verdict") == "nothing" and j.get("reason") in ("no_information", "hardly_changes", "duplicate"):
            why = {"no_information": "no information in 14 days", "hardly_changes": "hardly changes", "duplicate": f"the same as {j.get('duplicate_of')}"}[j["reason"]]
            add(eid, "little", j["reason"], why, {"status": "ignored"})
    out.sort(key=lambda f: (ORDER[f["kind"]], f["name"]))
    counts = {"harm": 0, "category": 0, "little": 0}
    for f in out:
        counts[f["kind"]] += 1
    bad = {f["entity_id"] for f in out}
    counts["good"] = sum(1 for eid, j in judged.items() if eid not in bad and j.get("verdict") in ("valuable", "little"))
    counts["too_few"] = sum(1 for eid, j in judged.items() if eid not in bad and j.get("verdict") == "too_few")
    return {"ready": True, "days": round(days, 1), "findings": out[:200], "counts": counts}


def since_days(events: list[dict], now: datetime) -> float:
    return (now - _t(events[0]["ts"])).total_seconds() / 86400 if events else 0.0
