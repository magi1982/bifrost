"""Window while everybody sleeps (0.23) – the order decides.

* motion inside first, then the window opens → somebody inside opened it (fresh air, a smoke) → info only;
* the house was quiet, the window opens, **then** motion inside → somebody came in through it → **alarm**;
* the house was quiet, the window opens, nothing follows → *important* (a push), no alarm.

Applies while Bifrost says *asleep*, to windows and to doors that are no entrance. With pets, motion before the window
at sensors pets reach does not count as "a person walked there"; motion after it still raises the alarm (safety
first). Pure logic – the service feeds edges and ticks, and decides what to publish. Bifrost never arms anything.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta

BEFORE = timedelta(minutes=2)  # motion this long before the window: a person inside walked there
AFTER = timedelta(minutes=2)  # motion this long after the window: somebody came in
ALARM_FOR = timedelta(minutes=30)


class WindowWatch:
    def __init__(self) -> None:
        self.motion: deque[tuple[datetime, str]] = deque(maxlen=200)  # (time, sensor) inside
        self.pending: dict[str, datetime] = {}  # window → opened while the house was quiet
        self.alarm: dict | None = None  # {"window", "ts", "sensor"}

    def motion_inside(self, sensor: str, t: datetime) -> list[dict]:
        """Motion inside. If it follows a window that opened in a quiet house: alarm."""
        self.motion.append((t, sensor))
        out = []
        for w, opened in list(self.pending.items()):
            if timedelta(0) <= t - opened <= AFTER:
                del self.pending[w]
                self.alarm = {"window": w, "ts": opened, "sensor": sensor, "at": t}
                out.append({"kind": "entry", "window": w, "ts": opened, "sensor": sensor})
        return out

    def window_open(self, window: str, t: datetime, asleep: bool, pet_reach: set[str] | None = None) -> list[dict]:
        """A window (or a door that is no entrance) opened."""
        if not asleep:
            return []
        person_before = [s for ts, s in self.motion if timedelta(0) <= t - ts <= BEFORE and s not in (pet_reach or set())]
        if person_before:
            return [{"kind": "inside_first", "window": window, "ts": t, "sensor": person_before[-1]}]
        self.pending[window] = t
        return []

    def tick(self, now: datetime) -> list[dict]:
        """Windows that opened in a quiet house with nothing after them; an old alarm ends."""
        out = []
        for w, opened in list(self.pending.items()):
            if now - opened > AFTER:
                del self.pending[w]
                out.append({"kind": "quiet_open", "window": w, "ts": opened})
        if self.alarm and now - self.alarm["at"] > ALARM_FOR:
            self.alarm = None
        return out

    def alarm_on(self, now: datetime) -> bool:
        return bool(self.alarm) and now - self.alarm["at"] <= ALARM_FOR
