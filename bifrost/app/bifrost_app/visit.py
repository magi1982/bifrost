"""0.30: holiday mode – a visitor looks after the house, then the house is empty again (pure logic).

While a person has switched on the holiday / away mode (e.g. "house in deep sleep" in Loxone), every entry is a visit:
* the first door opening starts the visit (the access code names the visitor, if known);
* a door opening while the visit runs is a possible exit; motion or a manual change more than a minute later means
  the visitor is still inside;
* an exit door followed by QUIET minutes without activity: the visitor has left – the house is empty again;
* still activity 60 min after the last door: ask once "visitor still in the house?".
Bifrost reports only. Loxone arms the alarm from "empty confirmed"; Bifrost never arms or disarms anything.
"""

from __future__ import annotations

from datetime import datetime, timedelta

QUIET_MIN = 10  # minutes without activity after the exit door
PASS_S = 60  # activity this soon after the door is the visitor walking out
STILL_MIN = 60  # activity this long after the last door: ask whether the visitor is still inside


class VisitWatch:
    def __init__(self, quiet_min: int = QUIET_MIN) -> None:
        self.quiet = timedelta(minutes=quiet_min)
        self.on = False  # holiday mode active
        self.since: datetime | None = None  # a visit runs since
        self.who: str | None = None
        self.exit_at: datetime | None = None
        self.last_door: datetime | None = None
        self.last_act: datetime | None = None
        self.left_at: datetime | None = None  # the last visit ended here
        self.asked = False

    def holiday(self, on: bool) -> None:
        if on == self.on:
            return
        self.on = on
        if not on:  # back home: forget everything
            self.since = self.who = self.exit_at = self.last_door = self.last_act = self.left_at = None
            self.asked = False

    def access(self, who: str | None, ts: datetime) -> None:
        if self.on and who and who not in ("unknown", "denied"):
            self.who = who[:40]

    def door(self, ts: datetime) -> None:
        if not self.on:
            return
        self.last_door = ts
        if self.since is None:
            self.since, self.exit_at, self.asked = ts, None, False
        else:
            self.exit_at = ts  # maybe the visitor leaves

    def activity(self, ts: datetime) -> bool:
        """Motion or a manual change. Returns True when it happens in an empty house (after the visitor left)."""
        if not self.on:
            return False
        self.last_act = ts
        if self.since is None:
            return self.left_at is not None  # nobody came in through a door – suspicious (the guard decides)
        if self.exit_at is not None and ts - self.exit_at > timedelta(seconds=PASS_S):
            self.exit_at = None  # still inside
        return False

    def tick(self, now: datetime) -> list[dict]:
        """Returns events: {"kind": "left", "at", "who"} once, {"kind": "still", "since", "who"} once."""
        out: list[dict] = []
        if not self.on or self.since is None:
            return out
        if self.exit_at is not None and now - self.exit_at >= self.quiet:
            out.append({"kind": "left", "at": self.exit_at, "who": self.who, "since": self.since})
            self.left_at, self.since, self.exit_at, self.who, self.asked = self.exit_at, None, None, None, False
            return out
        if not self.asked and self.last_door and self.last_act and now - self.last_door >= timedelta(minutes=STILL_MIN) and self.last_act > self.last_door:
            self.asked = True
            out.append({"kind": "still", "since": self.since, "who": self.who})
        return out

    def view(self) -> dict:
        iso = lambda t: t.isoformat(timespec="minutes") if t else None  # noqa: E731
        return {"holiday": self.on, "visit_since": iso(self.since), "who": self.who, "left_at": iso(self.left_at), "leaving": iso(self.exit_at)}
