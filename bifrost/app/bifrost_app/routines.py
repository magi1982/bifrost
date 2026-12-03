"""Routines 2.0 (0.6) – many similar chains become one plan.

For every outcome (arrival, departure, bedtime) Bifrost looks at the hour before each occurrence and builds:

* steps chosen by **information value** (lift), not only by frequency – rare but telling steps stay;
* THEN between steps that almost always happen in this order (time span min/typical/max);
* AND for steps that happen together in any order;
* OR for steps that replace each other (one or the other, rarely both);
* OPTIONAL for steps that are usually there;
* COMPANION for identities (phones, tags) that arrive/leave somewhere in the window;
* NOT for "nothing must happen afterwards" (quiet after a departure);
* conditions: weekdays, time window, calendar words.

A plan is kept only if it is seen often enough, is precise, and is better than its best single step.
Facts only: tokens are edges, block events and person events – never opinions.
"""

from __future__ import annotations

import hashlib
import math
import statistics
from collections import defaultdict
from datetime import datetime, timedelta

WINDOW = timedelta(minutes=60)
MIN_SEEN = 5
MIN_PRECISION = 0.85
REQUIRED_SHARE = 0.85
OPTIONAL_SHARE = 0.5
THEN_SHARE = 0.85
OR_MAX_BOTH = 0.15
MAX_STEPS = 12
MAX_PER_GOAL = 8
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
OFF_STEP_CATS = ("manual", "openings", "media")  # 0.26.2: off edges that a person makes
GOAL_TOLERANCE = timedelta(minutes=2)
BEFORE = timedelta(minutes=15)  # 0.26.2: "possible" looks at the state a little before the chain ends


NIGHT_QUIET = timedelta(hours=3)
PERSON_CATS = ("motion", "manual", "media")


def bedtimes_from_events(events: list[dict], label_at, skip: set[str] | None = None) -> list[datetime]:  # noqa: ANN001
    """0.26.2: bedtimes from the facts, not from Bifrost's own "asleep": the last person signal before at least
    three quiet hours that start between 20:00 and 02:00, while hindsight says somebody is home.
    ``label_at(t)`` gives the hindsight label; ``skip`` are sensors that are no person (pets, floor groups)."""
    skip = skip or set()
    ts = sorted(
        (datetime.fromisoformat(e["ts"]) if isinstance(e["ts"], str) else e["ts"])
        for e in events
        if e.get("kind") in ("on", "off") and e.get("category") in PERSON_CATS and e.get("entity_id") not in skip
    )
    out: list[datetime] = []
    for a, b in zip(ts, ts[1:], strict=False):
        if b - a < NIGHT_QUIET:
            continue
        h = a.astimezone().hour
        if (h >= 20 or h < 2) and label_at(a + (b - a) / 2) == "home":
            out.append(a)
    return out


def outcomes_from_decisions(decisions: list[dict], parse) -> list[tuple[str, datetime]]:  # noqa: ANN001
    """departure / arrival / bedtime moments from a decision history (oldest first)."""
    out: list[tuple[str, datetime]] = []
    prev = None
    for d in decisions:
        s, t = d["state"], parse(d["ts"])
        if prev in ("home", "asleep") and s in ("leaving", "away"):
            out.append(("departure", t))
        elif prev == "away" and s in ("arriving", "home"):
            out.append(("arrival", t))
        elif prev in ("home", "arriving") and s == "asleep":
            out.append(("bedtime", t))
        prev = s
    return out


def token_of(e: dict) -> str | None:
    """Facts → tokens. Edges 'on' of sensors, home/away of identities, block/person events."""
    k = e.get("kind")
    eid = e.get("entity_id", "")
    if k in ("on", "home", "away"):
        return f"{eid}:{k}"
    if k == "off" and e.get("category") in OFF_STEP_CATS:
        return f"{eid}:off"  # 0.26.2: "lights off upstairs", "bedroom door closed", "TV off" are steps too
    if k in ("block", "person"):
        return f"{k}:{e.get('state')}"
    if k == "access":  # who unlocked: person id, "household" or "unknown" (authorised, not assigned)
        return None if e.get("state") in ("ignore", "denied") else f"access:{eid}:{e.get('state')}"
    if k == "event":  # numeric event, e.g. humidity jump in the bathroom
        return f"{eid}:{e.get('state')}"
    return None


def is_companion(tok: str) -> bool:
    return tok.startswith(("device_tracker.", "person.")) or tok.startswith("person:")


def _first_times(seq: list[tuple[datetime, str]], start: datetime, end: datetime) -> dict[str, datetime]:
    out: dict[str, datetime] = {}
    for t, tok in seq:
        if start <= t <= end and tok not in out:
            out[tok] = t
    return out


def _span(vals: list[float]) -> dict:
    s = sorted(vals)
    q = lambda p: s[min(len(s) - 1, max(0, round(p * (len(s) - 1))))]  # noqa: E731
    return {"min": round(q(0.1)), "typical": round(statistics.median(s)), "max": round(q(0.9))}


def _circ_window(times: list[datetime]) -> dict:
    mins = [t.astimezone().hour * 60 + t.astimezone().minute for t in times]
    ang = [m / 1440 * 2 * math.pi for m in mins]
    mean = math.atan2(sum(math.sin(a) for a in ang), sum(math.cos(a) for a in ang))
    mean_min = round((mean if mean >= 0 else mean + 2 * math.pi) / (2 * math.pi) * 1440) % 1440
    dev = sorted(((m - mean_min + 720) % 1440) - 720 for m in mins)
    lo, hi = dev[max(0, round(0.1 * (len(dev) - 1)))], dev[min(len(dev) - 1, round(0.9 * (len(dev) - 1)))]
    fmt = lambda m: f"{(m % 1440) // 60:02d}:{m % 60:02d}"  # noqa: E731
    return {"typical": fmt(mean_min), "from": fmt(mean_min + lo), "to": fmt(mean_min + hi), "spread_min": round((hi - lo) / 2)}


CLUSTER_GAP = 120  # minutes between two groups of the same goal (e.g. work in the morning, shopping at noon)


def cluster_times(times: list[datetime], goal: str = "", holidays: set | None = None) -> list[tuple[str, list[datetime]]]:
    """Split the moments of one goal into groups of similar days and times, so each habit gets its own plan.

    Working days and weekends are separated when both have enough cases; within them times of day that are
    more than ``CLUSTER_GAP`` minutes apart are separate habits. Groups that are too small fall back to the
    whole set, so nothing is lost compared with one plan per goal.
    """
    shift = 720 if goal == "bedtime" else 0  # bedtimes cross midnight – centre them on noon

    def minute(t: datetime) -> int:
        lt = t.astimezone()
        return (lt.hour * 60 + lt.minute + shift) % 1440

    parts: list[tuple[str, list[datetime]]] = []
    # 0.50: days off (a holiday word in the calendar) are their own group – they never blur the workday habits
    hol = [t for t in times if holidays and t.astimezone().date() in holidays]
    rest = [t for t in times if not (holidays and t.astimezone().date() in holidays)]
    wd = [t for t in rest if t.astimezone().weekday() < 5]
    we = [t for t in rest if t.astimezone().weekday() >= 5]
    split_days = len(wd) >= MIN_SEEN and len(we) >= MIN_SEEN
    sets = [("weekday", wd), ("weekend", we)] if split_days else [("all", rest)]
    if len(hol) >= MIN_SEEN:
        sets.append(("holiday", hol))
    for name, group in sets:
        ordered = sorted(group, key=minute)
        cur: list[datetime] = []
        for t in ordered:
            if cur and minute(t) - minute(cur[-1]) > CLUSTER_GAP:
                parts.append((name, cur))
                cur = []
            cur.append(t)
        if cur:
            parts.append((name, cur))
    out = []
    for name, ts in parts:
        if len(ts) >= MIN_SEEN:
            mid = sorted(minute(t) for t in ts)[len(ts) // 2]
            mid = (mid - shift) % 1440
            out.append((f"{name}@{mid // 60:02d}", sorted(ts)))
    if not out and len(rest) >= MIN_SEEN:
        out = [("all", sorted(rest))]
    return out


DAY_TYPE_OF = {"weekday": "workday", "weekend": "weekend", "holiday": "holiday", "all": "all"}


def applies_today(plan: dict, today: str) -> bool:
    """0.50: a plan learned for workdays, weekends or days off applies only on that kind of day ("all": always).
    Plans from before 0.50 have no day type and keep their weekdays."""
    dt = (plan.get("conditions") or {}).get("day_type") or "all"
    if dt == "all":
        return True
    return dt == today


def mine(
    events: list[dict],
    outcomes: list[tuple[str, datetime]],
    calendar_words: dict[str, list[tuple[datetime, datetime]]] | None = None,
    owners: dict[str, str] | None = None,
    possible=None,  # noqa: ANN001
    candidates: list[dict] | None = None,
    holidays: set | None = None,
) -> list[dict]:
    """Build routine plans. owners: token → person name (for the 'who' of a plan).

    ``possible(goal, t)`` (0.26.2): True when the goal could happen at t (hindsight state before). ``candidates``
    collects plans that are seen often but not precise enough yet ("almost there", decided 27.11.)."""
    calendar_words = calendar_words or {}
    owners = owners or {}
    seq = sorted(((datetime.fromisoformat(e["ts"]) if isinstance(e["ts"], str) else e["ts"], tok) for e in events if (tok := token_of(e))), key=lambda x: x[0])
    if not seq:
        return []
    span_days = max(1.0, (seq[-1][0] - seq[0][0]).total_seconds() / 86400)
    base_rate: dict[str, float] = defaultdict(float)  # chance a token appears in a random 60 min window
    per_day: dict[str, set] = defaultdict(set)
    for t, tok in seq:
        per_day[tok].add((t.date(), t.hour))
    for tok, hours in per_day.items():
        base_rate[tok] = min(1.0, len(hours) / (span_days * 24))

    plans: list[dict] = []
    by_goal: dict[str, list[datetime]] = defaultdict(list)
    for goal, t in outcomes:
        by_goal[goal].append(t)
    groups = [(goal, key, ts) for goal, all_times in by_goal.items() for key, ts in cluster_times(all_times, goal, holidays)]
    for goal, ckey, times in groups:
        if len(times) < MIN_SEEN:
            continue
        occ = [_first_times(seq, t - WINDOW, t) for t in times]
        n = len(occ)
        present: dict[str, int] = defaultdict(int)
        for o in occ:
            for tok in o:
                present[tok] += 1
        scored = []
        for tok, c in present.items():
            share = c / n
            lift = share / max(base_rate.get(tok, 0.01), 0.01)
            if share >= OPTIONAL_SHARE and lift >= 1.5:
                scored.append((share * math.log(1 + lift), tok, share))
        scored.sort(reverse=True)
        chosen = [tok for _, tok, _ in scored[:MAX_STEPS]]
        if not chosen:
            continue
        share = {tok: present[tok] / n for tok in chosen}
        # OR groups: pairs that rarely happen together but together cover most occurrences
        or_groups: list[list[str]] = []
        used: set[str] = set()
        for a in chosen:
            if a in used or is_companion(a):
                continue
            for b in chosen:
                if b == a or b in used or is_companion(b):
                    continue
                both = sum(1 for o in occ if a in o and b in o) / n
                either = sum(1 for o in occ if a in o or b in o) / n
                if both <= OR_MAX_BOTH and either >= REQUIRED_SHARE and share[a] < REQUIRED_SHARE and share[b] < REQUIRED_SHARE:
                    or_groups.append([a, b])
                    used |= {a, b}
                    break
        singles = [t for t in chosen if t not in used and not is_companion(t)]
        companions = [t for t in chosen if is_companion(t)]
        # order singles and OR groups by median offset to the outcome
        units: list[dict] = []
        for t in singles:
            offs = [(times[i] - o[t]).total_seconds() / 60 for i, o in enumerate(occ) if t in o]
            units.append({"kind": "step" if share[t] >= REQUIRED_SHARE else "optional", "tokens": [t], "offset": statistics.median(offs), "share": share[t]})
        for g in or_groups:
            offs = [(times[i] - o[x]).total_seconds() / 60 for i, o in enumerate(occ) for x in g if x in o]
            units.append({"kind": "or", "tokens": g, "offset": statistics.median(offs), "share": sum(1 for o in occ if any(x in o for x in g)) / n})
        units.sort(key=lambda u: -u["offset"])
        # AND: neighbouring required units whose order is not stable → merge
        steps: list[dict] = []
        for u in units:
            if steps and u["kind"] == "step" and steps[-1]["kind"] in ("step", "and"):
                prev_tokens = steps[-1]["tokens"]
                a, b = prev_tokens[-1], u["tokens"][0]
                both = [o for o in occ if a in o and b in o]
                if both and sum(1 for o in both if o[a] <= o[b]) / len(both) < THEN_SHARE:
                    steps[-1] = {"kind": "and", "tokens": prev_tokens + [b], "share": min(steps[-1]["share"], u["share"])}
                    continue
            steps.append(u)
        # time spans between consecutive units
        for i in range(1, len(steps)):
            gaps = []
            for o in occ:
                pa = [o[x] for x in steps[i - 1]["tokens"] if x in o]
                pb = [o[x] for x in steps[i]["tokens"] if x in o]
                if pa and pb and min(pb) >= max(pa):
                    gaps.append((min(pb) - max(pa)).total_seconds())
            if gaps:
                steps[i]["span"] = _span(gaps)
        comp = []
        for t in companions:
            offs = [(o[t] - times[i]).total_seconds() / 60 for i, o in enumerate(occ) if t in o]
            comp.append({"token": t, "share": round(share[t], 2), "window": {"from": round(min(offs)), "to": round(max(offs))}})
        # NOT: quiet after a departure
        not_step = None
        if goal == "departure":
            quiet = sum(1 for t in times if not any(t < x <= t + timedelta(minutes=15) and tok.endswith(":on") for x, tok in seq)) / n
            if quiet >= REQUIRED_SHARE:
                not_step = {"kind": "not", "what": "motion", "minutes": 15, "share": round(quiet, 2)}
        # conditions
        wd = defaultdict(int)
        for t in times:
            wd[t.astimezone().weekday()] += 1
        weeks = max(1.0, span_days / 7)
        days = [WEEKDAYS[d] for d in range(7) if wd[d] / weeks >= 0.5]
        conds = {"weekdays": days, "time": _circ_window(times), "day_type": DAY_TYPE_OF.get(ckey.split("@")[0], "all")}
        if conds["day_type"] == "holiday":
            conds["weekdays"] = list(WEEKDAYS)  # days off can be any day of the week
        cal = []
        for word, spans in calendar_words.items():
            hits = sum(1 for t in times if any(a <= t <= b for a, b in spans))
            if hits >= MIN_SEEN and hits / n >= 0.6:
                cal.append({"word": word, "share": round(hits / n, 2)})
        if cal:
            conds["calendar"] = cal
        # precision of the required core: how often did the core happen and was followed by the goal?
        core = [s for s in steps if s["kind"] in ("step", "and", "or")]
        could = (lambda t, g=goal: possible(g, t - BEFORE)) if possible is not None else None
        prec, seen = _precision(seq, core, sorted(by_goal[goal]), could)  # the goal after the core counts, whichever habit it was
        best_single = max((present[t] / max(1, sum(1 for _, x in seq if x == t)) for t in chosen), default=0)
        if seen < MIN_SEEN or prec < MIN_PRECISION or (prec + 0.01 < best_single and len(core) > 1):  # worse than one step alone
            if candidates is not None and seen >= 2 and n >= MIN_SEEN:
                candidates.append(
                    {
                        "goal": goal,
                        "cluster": ckey,
                        "seen": seen,
                        "occurrences": n,
                        "precision": round(prec, 3),
                        "need": MIN_PRECISION,
                        "tokens": sorted({x for s in steps for x in s["tokens"]})[:MAX_STEPS],
                    }
                )
            continue
        tokens = sorted({x for s in steps for x in s["tokens"]} | {c["token"] for c in comp})
        pid = "r" + hashlib.sha1((goal + "|" + ckey + "|" + "|".join(tokens)).encode(), usedforsecurity=False).hexdigest()[:8]
        who = sorted({owners[t] for t in tokens if t in owners})
        plans.append(
            {
                "id": pid,
                "type": "routine",
                "goal": goal,
                "cluster": ckey,
                "seen": seen,
                "occurrences": n,
                "precision": round(prec, 3),
                "steps": steps,
                "companions": comp,
                "not": not_step,
                "conditions": conds,
                "who": who or ["family"],
                "tokens": tokens,
            }
        )
    return hygiene(plans)


def _precision(seq: list[tuple[datetime, str]], core: list[dict], outcomes: list[datetime], could=None) -> tuple[float, int]:  # noqa: ANN001
    """Replay history: every time the core chain completed, did the goal follow within 30 min?

    ``could(t)`` (0.26.2): the goal was possible at ``t`` (a departure needs somebody home before, an arrival an
    empty house). A bin run or a dog walk while somebody stays home is no failed departure."""
    if not core:
        return 0.0, 0
    hits = fires = 0
    idx, last = 0, None
    for t, tok in seq:
        if last and t - last > WINDOW:
            idx, last = 0, None
        if tok in core[idx]["tokens"]:
            idx, last = idx + 1, t
            if idx == len(core):
                if could is not None and not could(t):
                    idx, last = 0, None
                    continue
                fires += 1
                # 0.26.2: an off step (door closed) may come a moment after the goal itself – 2 min of tolerance
                if any(t - GOAL_TOLERANCE <= o <= t + timedelta(minutes=30) for o in outcomes):
                    hits += 1
                idx, last = 0, None
    return (hits / fires if fires else 0.0), fires


def hygiene(plans: list[dict]) -> list[dict]:
    """Merge near-duplicates, keep the best per goal within the budget."""
    plans = sorted(plans, key=lambda p: -(p["precision"] * math.log(1 + p["seen"])))
    kept: list[dict] = []
    for p in plans:
        ts = set(p["tokens"])
        hol = (p.get("conditions") or {}).get("day_type") == "holiday"
        twin = next(
            (
                k
                for k in kept
                if k["goal"] == p["goal"]
                and ((k.get("conditions") or {}).get("day_type") == "holiday") == hol  # 0.50: a holiday habit keeps its own times
                and len(ts & set(k["tokens"])) / max(1, len(ts | set(k["tokens"]))) >= 0.8
            ),
            None,
        )
        if twin is not None:
            # the same habit on other days (e.g. weekend) – one plan, with the days of both
            days = set(twin.get("conditions", {}).get("weekdays", [])) | set(p.get("conditions", {}).get("weekdays", []))
            twin.setdefault("conditions", {})["weekdays"] = [d for d in WEEKDAYS if d in days]
            if (twin["conditions"].get("day_type") or "all") != (p.get("conditions", {}).get("day_type") or "all"):
                twin["conditions"]["day_type"] = "all"  # 0.50: the same habit on two kinds of day – it applies to both
            continue
        if sum(1 for k in kept if k["goal"] == p["goal"]) >= MAX_PER_GOAL:
            continue
        kept.append(p)
    return kept


def _overlap(a: list[str], b: list[str]) -> float:
    sa, sb = set(a), set(b)
    return len(sa & sb) / max(1, len(sa | sb))


def stabilise(new: list[dict], old: list[dict], now: datetime | None = None) -> list[dict]:
    """Keep the id of a re-learned plan when it is still the same pattern (same goal, ≥ 80 % same steps).

    Ids are what owners' automations and pattern entities hang on – a new sensor must not make a new pattern.
    """
    used: set[str] = set()
    stamp = (now or datetime.now().astimezone()).isoformat()

    def dt(x: dict) -> str | None:
        return (x.get("conditions") or {}).get("day_type")

    # 0.50: holiday habits come last and keep an id only from a holiday habit – a workday plan keeps its id
    for p in sorted(new, key=lambda x: dt(x) == "holiday"):
        cands = [(_overlap(p["tokens"], o.get("tokens", [])), o) for o in old if o.get("goal") == p["goal"] and o.get("id") not in used and (dt(o) == dt(p) or (dt(o) is None and dt(p) != "holiday"))]
        best = max(cands, key=lambda x: x[0], default=(0.0, None))
        if best[1] is not None and best[0] >= 0.8:
            p["id"] = best[1]["id"]
            p["first_seen"] = best[1].get("first_seen") or stamp
        else:
            p["first_seen"] = stamp
        used.add(p["id"])
    return new


def progress(plan: dict, recent: list[tuple[datetime, str]], now: datetime) -> float:
    """Share of the core already done (in order) within the last hour – for early detection."""
    core = [s for s in plan["steps"] if s["kind"] in ("step", "and", "or")]
    if not core:
        return 0.0
    idx = 0
    for t, tok in sorted(recent):
        if now - t > WINDOW:
            continue
        if idx < len(core) and tok in core[idx]["tokens"]:
            idx += 1
    return idx / len(core)


_WD_DE = {"mon": "Mo", "tue": "Di", "wed": "Mi", "thu": "Do", "fri": "Fr", "sat": "Sa", "sun": "So"}
_WD_EN = {"mon": "Mon", "tue": "Tue", "wed": "Wed", "thu": "Thu", "fri": "Fri", "sat": "Sat", "sun": "Sun"}
_VERB = {  # goal → (German singular, German plural, English singular, English plural); "{w}" = who
    "departure": ("verlässt {w} das Haus", "verlassen {w} das Haus", "{w} leaves the house", "{w} leave the house"),
    "arrival": ("kommt {w} nach Hause", "kommen {w} nach Hause", "{w} comes home", "{w} come home"),
    "bedtime": ("geht {w} schlafen", "gehen {w} schlafen", "{w} goes to bed", "{w} go to bed"),
}


def sentence(plan: dict, step_labels: list[str]) -> dict:
    """0.50: one plain sentence per routine (German and English) instead of a chain of sensor names.
    step_labels: the names of the core steps in their order (the details keep the full chain)."""
    c = plan.get("conditions") or {}
    dt, wds = c.get("day_type") or "all", list(c.get("weekdays") or [])
    if dt == "workday" or wds == ["mon", "tue", "wed", "thu", "fri"]:
        when_de, when_en = "Werktags", "On workdays"
    elif dt == "weekend" or wds == ["sat", "sun"]:
        when_de, when_en = "Am Wochenende", "At the weekend"
    elif dt == "holiday":
        when_de, when_en = "An freien Tagen", "On days off"
    elif len(wds) == 7 or not wds:
        when_de, when_en = "Täglich", "Every day"
    else:
        when_de = "Am " + ", ".join(_WD_DE[d] for d in wds if d in _WD_DE)
        when_en = "On " + ", ".join(_WD_EN[d] for d in wds if d in _WD_EN)
    who = [w for w in (plan.get("who") or []) if w and w != "family"]
    if who:
        w_de, w_en, plural = " und ".join(who[:3]), " and ".join(who[:3]), len(who) > 1
    else:
        w_de, w_en, plural = "jemand", "somebody", False
    v = _VERB.get(plan.get("goal", ""), ("passiert {w} etwas", "passiert {w} etwas", "{w} does it", "{w} do it"))
    at = (c.get("time") or {}).get("typical")
    de = f"{when_de} {v[1 if plural else 0].format(w=w_de)}" + (f" gegen {at}" if at else "")
    en = when_en + (f" at about {at}" if at else "") + f", {v[3 if plural else 2].format(w=w_en)}"
    labels = [x for x in step_labels if x][:3]
    if labels:
        de += " – meist nach: " + ", dann ".join(labels)
        en += " – usually after: " + ", then ".join(labels)
    return {"de": de + ".", "en": en + "."}
