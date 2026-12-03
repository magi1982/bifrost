"""0.50: data traffic over a week and chatty sensors (NEXT.md 0.50 proposal 26).

Counts only what already arrives: the state changes of the live stream and the bytes of ``TrafficMeter``.
"""

from __future__ import annotations

import statistics
import threading
import time
from collections import Counter

HOURS = 168  # 7 days
SLOT_S = 600  # chatty check per 10 minutes
CHATTY_MIN = 60  # at least 6 changes per minute in one slot …
CHATTY_X = 5.0  # … and 5 × the usual count of this entity
EMA = 0.1
LEARN_SLOTS = 6  # an entity needs 1 hour of slots before "usual" means something
RISE_X = 3.0
RISE_MIN = 300
RISE_HOURS = 24
SHOW_S = 3600  # a warning stays visible for 1 hour
MAX_ENTITIES = 5000


class TrafficHistory:
    def __init__(self, data: dict | None = None) -> None:
        data = data if isinstance(data, dict) else {}
        self._lock = threading.Lock()
        self.hours: list[list] = [h for h in data.get("hours") or [] if isinstance(h, list) and len(h) == 3][-HOURS:]
        self.avg: dict[str, float] = {k: float(v) for k, v in (data.get("avg") or {}).items() if isinstance(v, (int, float))}
        self.slots: dict[str, int] = {k: int(v) for k, v in (data.get("slots") or {}).items() if isinstance(v, int)}
        self.cur: Counter = Counter()
        self.slot_start: float | None = None
        self.hour_start: float | None = None
        self.hour_ev = 0
        self.bytes_mark: int | None = None
        self.chatty: list[dict] = []
        self.rise: dict | None = None

    def data(self) -> dict:
        with self._lock:
            return {"hours": list(self.hours), "avg": {k: round(v, 2) for k, v in self.avg.items()}, "slots": dict(self.slots)}

    def note(self, eid: str, now: float | None = None) -> None:
        """One state change arrived."""
        now = time.time() if now is None else now
        with self._lock:
            self._roll(now)
            self.cur[eid] += 1
            self.hour_ev += 1

    def roll(self, now: float | None = None, total_bytes: int | None = None) -> None:
        """Close finished slots and hours (called from the main loop, also when nothing arrives)."""
        now = time.time() if now is None else now
        with self._lock:
            self._roll(now, total_bytes)

    def _roll(self, now: float, total_bytes: int | None = None) -> None:
        if self.slot_start is None:
            self.slot_start = now - now % SLOT_S
        if now - self.slot_start >= SLOT_S:
            self._close_slot(now)
            self.slot_start = now - now % SLOT_S
        hour = now - now % 3600
        if self.hour_start is None:
            self.hour_start = hour
            self.bytes_mark = total_bytes
        if hour > self.hour_start:
            kb = round(max(0, (total_bytes or 0) - (self.bytes_mark or 0)) / 1024) if total_bytes is not None and self.bytes_mark is not None else None
            self.hours.append([int(self.hour_start), self.hour_ev, kb])
            self.hours = self.hours[-HOURS:]
            self.hour_start, self.hour_ev, self.bytes_mark = hour, 0, total_bytes
            self._check_rise(now)
        elif total_bytes is not None and self.bytes_mark is None:
            self.bytes_mark = total_bytes

    def _close_slot(self, now: float) -> None:
        found = []
        for eid, n in self.cur.items():
            usual = self.avg.get(eid, 0.0)
            learned = self.slots.get(eid, 0) >= LEARN_SLOTS
            if n >= CHATTY_MIN and (not learned or n >= CHATTY_X * max(usual, 1.0)):
                found.append({"entity_id": eid, "per_min": round(n * 60 / SLOT_S, 1), "usual": round(usual * 60 / SLOT_S, 1) if learned else None, "at": round(now)})
        for eid in set(self.avg) | set(self.cur):  # absent in a slot = 0 changes
            n = self.cur.get(eid, 0)
            self.avg[eid] = n if eid not in self.avg else (1 - EMA) * self.avg[eid] + EMA * n
            self.slots[eid] = min(self.slots.get(eid, 0) + 1, 10_000)
        if len(self.avg) > MAX_ENTITIES:  # forget the quietest
            for eid in sorted(self.avg, key=self.avg.get)[: len(self.avg) - MAX_ENTITIES]:
                self.avg.pop(eid, None)
                self.slots.pop(eid, None)
        self.cur.clear()
        keep = [c for c in self.chatty if now - c["at"] < SHOW_S and c["entity_id"] not in {f["entity_id"] for f in found}]
        self.chatty = sorted(found + keep, key=lambda c: -c["per_min"])[:10]

    def _check_rise(self, now: float) -> None:
        prev = [h[1] for h in self.hours[:-1]]
        last = self.hours[-1][1] if self.hours else 0
        if len(prev) >= RISE_HOURS:
            med = statistics.median(prev)
            if last > RISE_MIN and last > RISE_X * max(med, 1):
                self.rise = {"events": last, "usual": round(med), "at": round(now)}
                return
        if self.rise and now - self.rise["at"] >= SHOW_S:
            self.rise = None

    def view(self, now: float | None = None) -> dict:
        now = time.time() if now is None else now
        with self._lock:
            chatty = [c for c in self.chatty if now - c["at"] < SHOW_S]
            rise = self.rise if self.rise and now - self.rise["at"] < SHOW_S else None
            return {
                "hours": [{"t": h[0], "events": h[1], "kb": h[2]} for h in self.hours],
                "chatty": chatty,
                "rise": rise,
            }
