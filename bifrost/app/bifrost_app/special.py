"""Special categories (0.24): noise sources and proofs.

**Noise sources** (robot vacuum, mower, pool robot): never activity. While one runs, Bifrost learns which motion sensors
it triggers (``learn_mask``: a sensor that fired ≥ MASK_MIN times while the source was running). Live, motion only at
those sensors while the source runs is *Unclear*, never "home" for sure and never "empty"; before anything is learned,
any motion-only moment while a noise source runs is *Unclear* as well. Hindsight leaves out the masked motions while
the source ran, so a cleaning robot no longer breaks an empty stretch.

**Proofs** are set up only by the owner (category *Proofs* + "state X proves away/home"): a mode "away" pressed by a
person, a lock locked from outside with a code. A proof is never weighed in the evidence balance; in hindsight it is
certain (like an alarm armed with a code); the echo guard keeps out proofs that only follow Bifrost.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

ACTIVE = {"on", "cleaning", "returning", "mowing", "docking", "running", "edgecut", "paused_cleaning"}
MASK_MIN = 3
STATE_RE = re.compile(r"^[\w .:,'+\-/()äöüÄÖÜ]{1,64}$", re.UNICODE)
MEANS = ("away", "home")


def _t(v) -> datetime:  # noqa: ANN001
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def is_active(state: object) -> bool:
    return str(state or "").strip().lower() in ACTIVE


def periods(events: list[dict], sources: set[str], until: datetime | None = None) -> dict[str, list[tuple[datetime, datetime]]]:
    """When each noise source was running (from its state changes)."""
    out: dict[str, list[tuple[datetime, datetime]]] = {}
    start: dict[str, datetime] = {}
    last: datetime | None = None
    for e in sorted((e for e in events if e["entity_id"] in sources), key=lambda e: str(e["ts"])):
        t = _t(e["ts"])
        last = t
        k = e.get("kind")
        on = k == "on" or (k in ("change", "auto") and is_active(e.get("state")))
        off = k == "off" or (k in ("change", "auto") and not is_active(e.get("state")))  # 0.28.1: a gap says nothing – the mode keeps its value
        if on and e["entity_id"] not in start:
            start[e["entity_id"]] = t
        elif off and e["entity_id"] in start:
            out.setdefault(e["entity_id"], []).append((start.pop(e["entity_id"]), t))
    for s, t0 in start.items():
        out.setdefault(s, []).append((t0, until or last or t0))
    return out


def learn_mask(events: list[dict], meta: dict[str, dict], until: datetime | None = None) -> dict[str, list[str]]:
    """noise source → motion sensors it triggers (fired ≥ MASK_MIN times while it ran)."""
    sources = {e for e, m in meta.items() if m.get("category") == "noise"}
    if not sources:
        return {}
    per = periods(events, sources, until)
    motion = [(e["entity_id"], _t(e["ts"])) for e in events if e.get("kind") == "on" and (meta.get(e["entity_id"]) or {}).get("category") == "motion"]
    out: dict[str, list[str]] = {}
    for src, ps in per.items():
        cnt: dict[str, int] = {}
        for sensor, t in motion:
            if any(a <= t <= b + timedelta(minutes=2) for a, b in ps):
                cnt[sensor] = cnt.get(sensor, 0) + 1
        masked = sorted(s for s, n in cnt.items() if n >= MASK_MIN)
        if masked:
            out[src] = masked
    return out


def masked_times(events: list[dict], meta: dict[str, dict], mask: dict[str, list[str]], until: datetime | None = None) -> set[tuple[str, str]]:
    """(sensor, ts) of motions that a running noise source explains – hindsight leaves them out."""
    sources = set(mask)
    if not sources:
        return set()
    per = periods(events, sources, until)
    out = set()
    for e in events:
        if e.get("kind") != "on" or (meta.get(e["entity_id"]) or {}).get("category") != "motion":
            continue
        t = _t(e["ts"])
        for src, ps in per.items():
            if e["entity_id"] in mask.get(src, []) and any(a <= t <= b + timedelta(minutes=2) for a, b in ps):
                out.add((e["entity_id"], str(e["ts"])))
                break
    return out


def validate_proof(body: object, known: set[str]) -> tuple[str, str | None, str | None]:
    """{entity_id, state, means} – which state proves what. state None removes the proof setting."""
    if not isinstance(body, dict) or body.get("entity_id") not in known:
        raise ValueError("unknown entity")
    state, means = body.get("state"), body.get("means")
    if state is None:
        return body["entity_id"], None, None
    if not isinstance(state, str) or not STATE_RE.match(state):
        raise ValueError("state: a state value of this entity")
    if means not in MEANS:
        raise ValueError("means: away or home")
    return body["entity_id"], state, means


def proof_events(events: list[dict], proofs: dict[str, dict]) -> list[tuple[datetime, datetime | None, str, str]]:
    """(start, end, entity, means) – each stretch in which a proof entity was in its proving state."""
    out = []
    open_: dict[str, datetime] = {}
    for e in sorted((e for e in events if e["entity_id"] in proofs), key=lambda e: str(e["ts"])):
        p = proofs[e["entity_id"]]
        t = _t(e["ts"])
        if str(e.get("state")) == p["state"]:
            open_.setdefault(e["entity_id"], t)
        elif e["entity_id"] in open_:
            out.append((open_.pop(e["entity_id"]), t, e["entity_id"], p["means"]))
    for eid, t in open_.items():
        out.append((t, None, eid, proofs[eid]["means"]))
    return out
