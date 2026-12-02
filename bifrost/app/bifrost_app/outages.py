"""0.28.1: outages of a source – many entities of one integration go "unavailable" at once (pure logic).

The Loxone Miniserver restarts on every save in Loxone Config: all its entities are unavailable for 1–60 s and come
back with their old value. An HA restart, an integration reload or a bridge restart look the same. That is ONE outage
of the source, not a problem of each sensor – and a sensor that is not available says nothing about presence.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta

MIN_ENTITIES = 5  # at least this many entities of one integration …
MIN_SHARE = 0.5  # … or at least half of them (and at least 2)
WINDOW_S = 10  # … within this many seconds
HOLD_S = 600  # the decision is held this long; after it, an open outage is a normal data gap
HA = "Home Assistant"


@dataclass
class Outage:
    source: str
    start: datetime
    down: set[str] = field(default_factory=set)
    total: int = 0  # entities that went away during this outage
    access: bool = False  # an access entity is part of it (push when it lasts long)
    pushed: bool = False

    def view(self, now: datetime) -> dict:
        return {"source": self.source, "start": self.start.isoformat(timespec="seconds"), "minutes": round((now - self.start).total_seconds() / 60, 1), "entities": self.total, "open": True}


def need(total: int, min_entities: int = MIN_ENTITIES, share: float = MIN_SHARE) -> int:
    """How many entities of a source with `total` entities must drop together to be an outage."""
    return max(2, min(min_entities, math.ceil(share * total))) if total >= 2 else 10**9


class OutageWatch:
    """Fed with every unavailable/back message; returns finished outages to be stored."""

    def __init__(self, min_entities: int = MIN_ENTITIES, window_s: float = WINDOW_S, hold_s: float = HOLD_S) -> None:
        self.min_entities, self.window, self.hold = min_entities, timedelta(seconds=window_s), timedelta(seconds=hold_s)
        self.recent: dict[str, deque] = {}  # source → (ts, entity) that went away lately
        self.open: dict[str, Outage] = {}
        self.of: dict[str, str] = {}  # entity → source of an open outage

    def configure(self, min_entities: int, window_s: float, hold_s: float) -> None:
        self.min_entities, self.window, self.hold = int(min_entities), timedelta(seconds=window_s), timedelta(seconds=hold_s)

    def gone(self, entity_id: str, source: str | None, total: int, ts: datetime, access: bool = False) -> None:
        """An entity of `source` (integration) went unavailable/unknown."""
        if not source:
            return
        o = self.open.get(source)
        if o is not None:
            o.down.add(entity_id)
            o.total = max(o.total, len(o.down))
            o.access = o.access or access
            self.of[entity_id] = source
            return
        q = self.recent.setdefault(source, deque())
        q.append((ts, entity_id, access))
        while q and ts - q[0][0] > self.window:
            q.popleft()
        ids = {e for _, e, _ in q}
        if len(ids) >= need(total, self.min_entities):
            start = min(t for t, _, _ in q)
            o = self.open[source] = Outage(source, start, set(ids), len(ids), any(a for _, _, a in q))
            for e in ids:
                self.of[e] = source
            q.clear()

    def back(self, entity_id: str, ts: datetime) -> dict | None:
        """An entity is available again. Returns the finished outage (to store) when its source is complete again."""
        for q in self.recent.values():
            for item in list(q):
                if item[1] == entity_id:
                    q.remove(item)
        src = self.of.pop(entity_id, None)
        if src is None:
            return None
        o = self.open.get(src)
        if o is None:
            return None
        o.down.discard(entity_id)
        if o.down:
            return None
        del self.open[src]
        return {"source": src, "start": o.start.isoformat(timespec="seconds"), "end": ts.isoformat(timespec="seconds"), "seconds": round((ts - o.start).total_seconds()), "entities": o.total}

    def ha_down(self, ts: datetime) -> None:
        """The whole stream to Home Assistant is lost (HA restarts) – an outage of source "Home Assistant"."""
        self.open.setdefault(HA, Outage(HA, ts))

    def ha_up(self, ts: datetime) -> dict | None:
        o = self.open.pop(HA, None)
        if o is None:
            return None
        return {"source": HA, "start": o.start.isoformat(timespec="seconds"), "end": ts.isoformat(timespec="seconds"), "seconds": round((ts - o.start).total_seconds()), "entities": o.total}

    def holding(self, entity_id: str, now: datetime) -> bool:
        """Is this entity missing because of an outage that is still young enough to hold the decision?"""
        src = self.of.get(entity_id)
        o = self.open.get(src) if src else None
        return o is not None and now - o.start <= self.hold

    def any_open(self, now: datetime) -> list[Outage]:
        return [o for o in self.open.values() if now - o.start <= self.hold]

    def long_access(self, now: datetime) -> list[Outage]:
        """Outages of the access system that last longer than the hold and were not reported yet (push once)."""
        out = []
        for o in self.open.values():
            if o.access and not o.pushed and now - o.start > self.hold:
                o.pushed = True
                out.append(o)
        return out


def in_outage(ts: datetime, source: str | None, outages: list[dict], slack_s: float = WINDOW_S) -> bool:
    """Does a gap of an entity of `source` at `ts` belong to one of the stored outages?"""
    if not source:
        return False
    for o in outages:
        if o.get("source") not in (source, HA):
            continue
        try:
            a, b = datetime.fromisoformat(o["start"]), datetime.fromisoformat(o["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if a - timedelta(seconds=slack_s) <= ts <= b + timedelta(seconds=slack_s):
            return True
    return False


def _ts(v: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(v))
    except ValueError:
        return None


def reconstruct(events: list[dict], meta: dict[str, dict], stored: list[dict], min_entities: int = MIN_ENTITIES, window_s: float = WINDOW_S) -> list[dict]:
    """0.32: outages from before 0.28.1 (or from a time Bifrost was not running) – rebuilt from the stored gap events
    with the same rule as live: at least `min_entities` entities of one integration (or half of them, at least 2)
    go unavailable within `window_s` seconds. Each outage ends when its last entity is back (at most 60 min).
    Outages that are already stored are not added twice. Returns only the new ones, marked "reconstructed"."""
    totals: dict[str, int] = {}
    for m in meta.values():
        src = (m or {}).get("integration")
        if src:
            totals[src] = totals.get(src, 0) + 1
    rows = []
    for e in events:
        t = _ts(e.get("ts"))
        if t is not None:
            rows.append((t, e.get("entity_id") or "", e.get("kind") or ""))
    rows.sort(key=lambda r: r[0])
    back: dict[str, list[datetime]] = {}
    for t, eid, k in rows:
        if k != "gap":
            back.setdefault(eid, []).append(t)
    win = timedelta(seconds=window_s)
    found: list[dict] = []
    queues: dict[str, deque] = {}
    busy_until: dict[str, datetime] = {}
    for t, eid, k in rows:
        if k != "gap":
            continue
        src = (meta.get(eid) or {}).get("integration")
        if not src or (busy_until.get(src) and t <= busy_until[src]):
            continue
        q = queues.setdefault(src, deque())
        q.append((t, eid))
        while q and t - q[0][0] > win:
            q.popleft()
        ids = {e for _, e in q}
        if len(ids) < need(totals.get(src, 0), min_entities):
            continue
        start = q[0][0]
        ends = []
        for e in ids:
            nxt = next((b for b in back.get(e, []) if b > start), None)
            ends.append(nxt if nxt is not None and nxt - start <= timedelta(minutes=60) else start + win)
        end = max(ends)
        busy_until[src] = end
        q.clear()
        if in_outage(start, src, stored) or in_outage(start, src, found):
            continue
        found.append(
            {
                "source": src,
                "start": start.isoformat(timespec="seconds"),
                "end": end.isoformat(timespec="seconds"),
                "seconds": round((end - start).total_seconds()),
                "entities": len(ids),
                "reconstructed": True,
            }
        )
    return found


def summary(outages: list[dict], now: datetime) -> list[dict]:
    """Per source: count, total and longest time, last start – for 24 h and 7 days (data health)."""
    out: dict[str, dict] = {}
    for o in outages:
        try:
            st = datetime.fromisoformat(o["start"])
        except (KeyError, TypeError, ValueError):
            continue
        age = now - st
        if age > timedelta(days=7):
            continue
        r = out.setdefault(o.get("source") or "?", {"source": o.get("source") or "?", "n24": 0, "s24": 0, "n7": 0, "s7": 0, "longest": 0, "last": None, "rec": 0})
        sec = int(o.get("seconds") or 0)
        r["n7"] += 1
        r["rec"] += 1 if o.get("reconstructed") else 0
        r["s7"] += sec
        if age <= timedelta(hours=24):
            r["n24"] += 1
            r["s24"] += sec
        r["longest"] = max(r["longest"], sec)
        r["last"] = max(r["last"] or "", o["start"])
    return sorted(out.values(), key=lambda r: (-r["n24"], -r["n7"], r["source"]))
