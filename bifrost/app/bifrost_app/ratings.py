"""0.33: the owner rates an incident – Bifrost learns from it (pure logic).

* "me / one of us", "visitor", "pet / disturbance" = a false alarm; "really suspicious" = a hit; "don't know" counts
  for neither. The false-alarm rate makes the guard quieter (and it says so).
* A named incident keeps its pattern: the opening, night or day, the sensors involved, and whether somebody went out
  from inside before. The same pattern again shows "looks like 'Smoking break' (3× confirmed)" and scores lower.
* After 3 confirmations with the same name Bifrost proposes a narrow known exception (this opening + a way out from
  inside before + the same time of day). An exception never explains an entry without a way out from inside.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

VERDICTS = ("me", "visitor", "pet", "unknown", "suspicious")
FALSE = ("me", "visitor", "pet")
NAME_RE = re.compile(r"^[\w .,'\-]{1,40}$", re.UNICODE)
PROPOSE_AFTER = 3
QUIET_RATE, QUIET_MIN_N = 0.6, 5  # the guard gets quieter from 60 % false alarms (at least 5 rated incidents)


def validate(body: object) -> tuple[str, str, str | None, str | None]:
    if not isinstance(body, dict):
        raise ValueError("invalid body")
    iid, verdict = body.get("incident"), body.get("verdict")
    if not isinstance(iid, str) or not re.match(r"^dev_[0-9a-f]{12}$", iid):
        raise ValueError("unknown incident")
    if verdict not in VERDICTS:
        raise ValueError("verdict: " + ", ".join(VERDICTS))
    person = body.get("person")
    if person is not None and (not isinstance(person, str) or not re.match(r"^[a-z0-9][a-z0-9_]{0,39}$", person)):
        raise ValueError("invalid person")
    name = body.get("name")
    if name in ("", None):
        name = None
    elif not isinstance(name, str) or not NAME_RE.match(name.strip()):
        raise ValueError("name: 1–40 letters, digits, spaces")
    else:
        name = name.strip()
    return iid, verdict, person, name


def signature(incident: dict, way_out: bool) -> dict:
    """The pattern of an incident: opening, night or day, the sensors involved, a way out from inside before."""
    try:
        t = datetime.fromisoformat(incident["ts"]).astimezone()
    except (KeyError, TypeError, ValueError):
        t = None
    sensors = sorted({s["entity"] for s in incident.get("stages", []) if s.get("entity")})
    door = next((s["entity"] for s in incident.get("stages", []) if s.get("stage") == "access" and s.get("entity")), None)
    return {"door": door, "night": bool(t and (t.hour >= 22 or t.hour < 6)), "sensors": sensors, "way_out": bool(way_out)}


def same(a: dict, b: dict) -> bool:
    if not a or not b or a.get("door") != b.get("door") or a.get("night") != b.get("night") or not a.get("door"):
        return False
    sa, sb = set(a.get("sensors") or []), set(b.get("sensors") or [])
    return bool(sa | sb) and len(sa & sb) / len(sa | sb) >= 0.5


def looks_like(sig: dict, ratings: list[dict]) -> dict | None:
    """The named, harmless pattern this incident matches – with how often the owner confirmed it."""
    hits: dict[str, int] = {}
    for r in ratings:
        if r.get("name") and r.get("verdict") in FALSE and same(sig, r.get("sig") or {}):
            hits[r["name"]] = hits.get(r["name"], 0) + 1
    if not hits:
        return None
    name = max(hits, key=hits.get)
    return {"name": name, "n": hits[name]}


def false_alarms(ratings: list[dict], now: datetime, days: int = 30) -> dict:
    recent = []
    for r in ratings:
        try:
            if now - datetime.fromisoformat(r["at"]) <= timedelta(days=days):
                recent.append(r)
        except (KeyError, TypeError, ValueError):
            continue
    f = sum(1 for r in recent if r.get("verdict") in FALSE)
    h = sum(1 for r in recent if r.get("verdict") == "suspicious")
    n = f + h
    rate = round(f / n, 2) if n else None
    return {"n": n, "false": f, "hits": h, "rate": rate, "quieter": bool(n >= QUIET_MIN_N and rate is not None and rate >= QUIET_RATE)}


def proposals(ratings: list[dict], exceptions: list[dict]) -> list[dict]:
    """Narrow exceptions to propose: the same name, opening and time of day confirmed at least 3 times."""
    groups: dict[tuple, int] = {}
    for r in ratings:
        sig = r.get("sig") or {}
        if r.get("name") and r.get("verdict") in FALSE and sig.get("door") and sig.get("way_out"):
            k = (r["name"], sig["door"], sig.get("night"))
            groups[k] = groups.get(k, 0) + 1
    have = {(x.get("name"), x.get("door"), x.get("night")) for x in exceptions}
    return [{"name": k[0], "door": k[1], "night": k[2], "n": n} for k, n in groups.items() if n >= PROPOSE_AFTER and k not in have]


def exception_applies(exc: dict, door: str, ts: datetime, way_out: bool) -> bool:
    """A known exception explains an entry only through its opening, at its time of day, and only after a way out
    from inside – never without one (a burglar cannot teach Bifrost)."""
    if not way_out or exc.get("door") != door:
        return False
    h = ts.astimezone().hour
    return bool(exc.get("night")) == (h >= 22 or h < 6)
