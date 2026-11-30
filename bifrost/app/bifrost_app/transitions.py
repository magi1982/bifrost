"""State with a memory (0.26): transitions, a short hold against flicker, one explanation per change.

The rule engine decides anew every minute. People do not change state every minute: falling asleep, waking up,
leaving and coming home are transitions in time. This step sits after Heimdall and only does three things:

* **Remember** since when the current state holds and log every change with its first reason ("why").
* **Hold** against flicker – only in the safe direction:
  - home → asleep needs "asleep" for ``SLEEP_HOLD`` in a row (one quiet minute is no night yet);
  - home → unclear needs "unclear" for ``UNCLEAR_HOLD`` (a short dip in certainty keeps "home").
  "Somebody is here" (home, asleep, arriving) and every step away from "away" always pass at once, and "away"
  passes at once, too – Heimdall already checked it. The hold can never create "away".
* **Explain**: the change log feeds the Status tab ("since 22:47 asleep – night time and no motion").
"""

from __future__ import annotations

from collections import deque
from dataclasses import replace
from datetime import datetime, timedelta

from .engine import ASLEEP, AWAY, HOME, UNKNOWN, Decision

SLEEP_HOLD = timedelta(minutes=5)
UNCLEAR_HOLD = timedelta(minutes=2)
LOG_SIZE = 40
LABEL = {"home": "Home", "asleep": "Asleep", "away": "Away", "unknown": "Unknown", "leaving": "Leaving", "arriving": "Arriving", "probably_away": "Probably away"}


class StateMachine:
    def __init__(self, saved: dict | None = None) -> None:
        saved = saved or {}
        self.state: str | None = saved.get("state")
        self.since: datetime | None = _t(saved.get("since"))
        self.log: deque = deque(saved.get("log") or [], maxlen=LOG_SIZE)
        self._cand: str | None = None
        self._cand_since: datetime | None = None

    def dump(self) -> dict:
        return {"state": self.state, "since": self.since.isoformat() if self.since else None, "log": list(self.log)}

    def _hold_for(self, new: str) -> timedelta | None:
        """How long a change from the current state to ``new`` must hold before it counts (None: at once)."""
        if self.state == HOME and new == ASLEEP:
            return SLEEP_HOLD
        if self.state in (HOME, ASLEEP) and new == UNKNOWN:
            return UNCLEAR_HOLD
        return None

    def apply(self, d: Decision, now: datetime) -> tuple[Decision, dict | None]:
        """The decision as it is shown; returns (decision, the change logged now or None)."""
        if self.state is None:
            self.state, self.since = d.state, now
            return d, None
        if d.state == self.state:
            self._cand = None
            return d, None
        hold = self._hold_for(d.state)
        if hold is not None:
            if self._cand != d.state:
                self._cand, self._cand_since = d.state, now
            if now - self._cand_since < hold:
                kept = replace(d, state=self.state, reasons=[f"Still {LABEL[self.state]} – {LABEL[d.state]} must hold {int(hold.total_seconds() // 60)} min first", *d.reasons])
                if d.state == UNKNOWN and self.state in (HOME, ASLEEP):
                    kept = replace(kept, confidence=max(kept.confidence, 70))
                return kept, None
        change = {"at": now.isoformat(), "from": self.state, "to": d.state, "why": (d.reasons or [""])[0][:200]}
        self.log.append(change)
        self.state, self.since, self._cand = d.state, now, None
        return d, change

    def view(self) -> dict:
        return {"state": self.state, "since": self.since.isoformat() if self.since else None, "changes": list(self.log)[-10:][::-1]}


def _t(v: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(v)) if v else None
    except ValueError:
        return None


__all__ = ["StateMachine", "AWAY"]
