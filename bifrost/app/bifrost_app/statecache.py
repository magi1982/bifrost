"""0.49: read only what Bifrost needs.

- StateCache: the states of the entities Bifrost reads, filled by HA's ``subscribe_entities`` stream.
  ``evaluate()`` and the views read this table and never ``GET /api/states``.
- WantSet: which entities the stream reads. A change waits for 2 s of quiet, then one new subscription.
- TrafficMeter: frames and bytes per minute, for the Experts card "Data traffic".

Compressed state of ``subscribe_entities`` (HA ``State.as_compressed_state`` / ``_state_diff_event``):
``a`` = full states ``{eid: {s, a, c, lc, lu?}}``, ``c`` = diffs ``{eid: {"+": {...}, "-": {"a": [keys]}}}``,
``r`` = removed ids. ``c`` (context) is the id as a string when parent_id and user_id are empty, else an
object. In a diff, ``c`` holds only what changed against the old state – a string = only the id changed,
an object = some of id / parent_id / user_id. Merging the diff into the last full context gives the exact
context of the new state, so the origin (person, app, automation, device) stays as with ``state_changed``.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from datetime import UTC, datetime
from typing import Any

DEBOUNCE_S = 2.0


def _iso(ts: float | None) -> str | None:
    if ts is None:
        return None
    try:
        return datetime.fromtimestamp(float(ts), UTC).isoformat()
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _ctx_full(c: Any) -> dict:
    if isinstance(c, str):
        return {"id": c, "parent_id": None, "user_id": None}
    if isinstance(c, dict):
        return {"id": c.get("id"), "parent_id": c.get("parent_id"), "user_id": c.get("user_id")}
    return {"id": None, "parent_id": None, "user_id": None}


def _ctx_merge(old: dict, c: Any) -> dict:
    new = dict(old)
    if isinstance(c, str):
        new["id"] = c
    elif isinstance(c, dict):
        for k in ("id", "parent_id", "user_id"):
            if k in c:
                new[k] = c[k]
    return new


class StateCache:
    """Thread-safe table eid → HA state dict (entity_id, state, attributes, last_changed, last_updated, context)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._s: dict[str, dict] = {}
        self._lc: dict[str, float] = {}
        self.ready = False  # True after the first full answer of a subscription

    # --- applying stream messages -----------------------------------------------------------------
    def add(self, eid: str, comp: dict) -> str:
        """A full compressed state. Returns "seed" (new in the table), "change" (differs) or "same"."""
        if not isinstance(comp, dict):
            return "same"
        lc = comp.get("lc")
        lu = comp.get("lu", lc)
        st = {
            "entity_id": eid,
            "state": comp.get("s"),
            "attributes": dict(comp.get("a") or {}),
            "last_changed": _iso(lc),
            "last_updated": _iso(lu),
            "context": _ctx_full(comp.get("c")),
        }
        with self._lock:
            old = self._s.get(eid)
            self._s[eid] = st
            self._lc[eid] = float(lc or 0)
        if old is None:
            return "seed"
        if old.get("state") != st["state"] or old.get("last_changed") != st["last_changed"]:
            return "change"
        return "same"

    def diff(self, eid: str, d: dict) -> dict | None:
        """Apply a diff. Returns the new state dict, or None when the entity is unknown or nothing changed
        (the same diff from two subscriptions during a change of the list counts once)."""
        if not isinstance(d, dict):
            return None
        plus = d.get("+") if isinstance(d.get("+"), dict) else {}
        minus = d.get("-") if isinstance(d.get("-"), dict) else {}
        with self._lock:
            old = self._s.get(eid)
            if old is None:
                return None
            new = dict(old)
            if "s" in plus:
                new["state"] = plus["s"]
            if "lc" in plus:
                new["last_changed"] = new["last_updated"] = _iso(plus["lc"])
            elif "lu" in plus:
                new["last_updated"] = _iso(plus["lu"])
            if "c" in plus:
                new["context"] = _ctx_merge(old.get("context") or {}, plus["c"])
            if "a" in plus or minus.get("a"):
                attrs = dict(old.get("attributes") or {})
                attrs.update(plus.get("a") or {})
                for k in minus.get("a") or []:
                    attrs.pop(k, None)
                new["attributes"] = attrs
            same = all(new.get(k) == old.get(k) for k in ("state", "last_changed", "last_updated", "context", "attributes"))
            if same:
                return None
            self._s[eid] = new
            if "lc" in plus:
                self._lc[eid] = float(plus["lc"] or 0)
            return new

    def remove(self, eid: str) -> bool:
        with self._lock:
            self._lc.pop(eid, None)
            return self._s.pop(eid, None) is not None

    def clear(self) -> None:
        """A new connection: the first full answer fills the table again (as seeds, without edges)."""
        with self._lock:
            self._s.clear()
            self._lc.clear()
            self.ready = False

    def keep_only(self, ids: set[str]) -> int:
        """After a new subscription: drop entities that are no longer read. Learned data elsewhere stays."""
        with self._lock:
            gone = [k for k in self._s if k not in ids]
            for k in gone:
                self._s.pop(k, None)
                self._lc.pop(k, None)
        return len(gone)

    # --- reading ------------------------------------------------------------------------------------
    def get(self, eid: str) -> dict | None:
        with self._lock:
            st = self._s.get(eid)
            return dict(st) if st else None

    def all(self) -> dict[str, dict]:
        with self._lock:
            return {k: dict(v) for k, v in self._s.items()}

    def ids(self) -> set[str]:
        with self._lock:
            return set(self._s)

    def __len__(self) -> int:
        with self._lock:
            return len(self._s)


def origin_of_ctx(ctx: dict | None) -> str:
    """The same rule as live.origin_of for a state_changed event: parent → automation, user → app, else device."""
    ctx = ctx or {}
    if ctx.get("parent_id"):
        return "automation"
    if ctx.get("user_id"):
        return "app"
    return "device"


class WantSet:
    """The entities the stream reads. The service marks it dirty; the stream thread asks for the new list
    after DEBOUNCE_S of quiet and subscribes once (a burst of changes in Setup gives one new subscription)."""

    def __init__(self, compute, debounce_s: float = DEBOUNCE_S) -> None:  # noqa: ANN001
        self._compute = compute
        self._debounce = debounce_s
        self._lock = threading.Lock()
        self._dirty_at: float | None = time.monotonic() - debounce_s  # the first list is due at once
        self.current: set[str] = set()

    def touch(self) -> None:
        with self._lock:
            self._dirty_at = time.monotonic()

    def due(self, now: float | None = None) -> set[str] | None:
        """The new list when it is due and different, else None."""
        now = time.monotonic() if now is None else now
        with self._lock:
            if self._dirty_at is None or now - self._dirty_at < self._debounce:
                return None
            self._dirty_at = None
        ids = set(self._compute())
        return ids if ids != self.current else None

    def force(self) -> set[str]:
        """After a reconnect: the list now, without waiting."""
        with self._lock:
            self._dirty_at = None
        return set(self._compute())


class TrafficMeter:
    """Frames and bytes per minute of the last 15 minutes, per kind (stream, rest, registry)."""

    WINDOW_S = 900

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._ev: deque[tuple[float, str, int]] = deque(maxlen=200000)
        self.total: dict[str, list[int]] = {}

    def add(self, kind: str, nbytes: int, now: float | None = None) -> None:
        now = time.time() if now is None else now
        with self._lock:
            self._ev.append((now, kind, int(nbytes)))
            t = self.total.setdefault(kind, [0, 0])
            t[0] += 1
            t[1] += int(nbytes)

    def per_minute(self, now: float | None = None) -> dict[str, dict[str, float]]:
        now = time.time() if now is None else now
        cut = now - self.WINDOW_S
        with self._lock:
            while self._ev and self._ev[0][0] < cut:
                self._ev.popleft()
            evs = list(self._ev)
            first = evs[0][0] if evs else now
        span = max(60.0, min(self.WINDOW_S, now - first))
        out: dict[str, dict[str, float]] = {}
        for _, k, n in evs:
            o = out.setdefault(k, {"frames": 0.0, "kb": 0.0})
            o["frames"] += 1
            o["kb"] += n / 1024
        for o in out.values():
            o["frames"] = round(o["frames"] * 60 / span, 1)
            o["kb"] = round(o["kb"] * 60 / span, 1)
        return out
