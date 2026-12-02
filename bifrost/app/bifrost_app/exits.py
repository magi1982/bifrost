"""0.33: "short way out" – somebody went out from inside and comes back through the same opening (pure logic).

A way out: motion inside, then the opening opens, then motion outside within a few minutes (a new "on", or an
outside sensor that is still on – slow radio sensors stay on for 7–18 min). While the person is outside, the house
is awake ("somebody briefly outside"). When the same opening opens again within the time window and nobody came
through another entrance in between, the entry is explained: an info, no alarm.

Safety: without a way out from inside before, nothing is explained – a burglar cannot "teach" Bifrost.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta

BEFORE = timedelta(minutes=2)  # inside motion this long before the opening
AFTER = timedelta(minutes=3)  # outside motion this long after the opening
WINDOW_MIN = 30  # the way back must come within this many minutes


class ExitWatch:
    def __init__(self, window_min: int = WINDOW_MIN) -> None:
        self.window = timedelta(minutes=window_min)
        self.inside: deque[tuple[datetime, str]] = deque(maxlen=200)
        self.outside_on: dict[str, datetime] = {}  # outside sensor → on since
        self.pending: dict[str, dict] = {}  # opening → candidate (inside motion seen, waiting for outside motion)
        self.exits: dict[str, dict] = {}  # opening → {"at", "inside", "outside", "back": None | time}
        self.others: deque[tuple[datetime, str]] = deque(maxlen=200)  # openings of entrances (other people may come)
        self.half: dict[str, datetime] = {}  # opening → inside motion, then it opened (no outside motion seen) – for known exceptions

    def motion(self, sensor: str, side: str | None, t: datetime, on: bool = True) -> None:
        if side in ("outside", "transition"):
            if on:
                self.outside_on.setdefault(sensor, t)
                for op, c in list(self.pending.items()):
                    if timedelta(0) <= t - c["at"] <= AFTER:
                        self._confirm(op, c, sensor)
            else:
                self.outside_on.pop(sensor, None)
        elif on:
            self.inside.append((t, sensor))

    def opening(self, opening: str, t: datetime) -> None:
        """An opening (door, window) opened. The same opening again after a way out = the way back."""
        ex = self.exits.get(opening)
        if ex and ex["back"] is None and t - ex["at"] <= self.window:
            ex["back"] = t
            return
        for op, ex2 in self.exits.items():
            if op != opening and ex2["back"] is None:
                self.others.append((t, opening))
        before = [s for ts, s in self.inside if timedelta(0) <= t - ts <= BEFORE]
        if not before:
            return
        c = {"at": t, "inside": before[-1]}
        self.half[opening] = t
        already = next((s for s, since in self.outside_on.items() if since <= t), None)
        if already:  # a slow outside sensor that is still on counts as "somebody is out there" as well
            self._confirm(opening, c, already, still_on=True)
        else:
            self.pending[opening] = c

    def _confirm(self, opening: str, c: dict, sensor: str, still_on: bool = False) -> None:
        self.pending.pop(opening, None)
        self.exits[opening] = {"at": c["at"], "inside": c["inside"], "outside": sensor, "still_on": still_on, "back": None}

    def explained(self, opening: str, t: datetime, loose: bool = False) -> dict | None:
        """The way out that explains an entry through this opening at `t` – or None (then the alarm stays).
        `loose` (a known exception of the owner): 60 min, and "inside motion, then it opened" is enough."""
        ex = self.exits.get(opening)
        if (not ex or not timedelta(0) <= t - ex["at"] <= self.window) and loose:
            h = self.half.get(opening)
            ex = {"at": h, "inside": None, "outside": None, "still_on": False, "back": None, "loose": True} if h and timedelta(0) < t - h <= timedelta(minutes=60) else None
        if not ex or not timedelta(0) <= t - ex["at"] <= (timedelta(minutes=60) if ex.get("loose") else self.window):
            return None
        if any(ex["at"] < ts <= t and op != opening for ts, op in self.others):
            return None  # somebody may have come through another entrance in between
        return ex

    def outside_now(self, now: datetime) -> dict | None:
        """Somebody went out from inside and is not back yet (for at most the time window)."""
        live = [(op, ex) for op, ex in self.exits.items() if ex["back"] is None and now - ex["at"] <= self.window]
        if not live:
            return None
        op, ex = max(live, key=lambda x: x[1]["at"])
        return {"opening": op, "since": ex["at"], "outside": ex["outside"]}

    def tick(self, now: datetime) -> None:
        for op, c in list(self.pending.items()):
            if now - c["at"] > AFTER:
                del self.pending[op]
        for op, ex in list(self.exits.items()):
            if now - (ex["back"] or ex["at"]) > self.window * 2:
                del self.exits[op]
