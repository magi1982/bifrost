"""0.32: hot water and showers (pure logic).

Two temperature sensors on the hot water pipe: "out" (hot water outlet) and "return" (circulation return).
* A draw: the outlet rises fast (≥ RISE_K within RISE_MIN) while the return does not follow – a circulation pulse
  heats both. Recurring pulses at the same time of day are learned as a timer and filtered.
* Thermal disinfection: the outlet stays above DISINFECT_C for a long time – never a draw.
* A shower: a draw of at least `min_minutes` and a humidity jump in a bathroom within ±`window_min` → one event
  "shower in <bath>". Hot water alone is "hot water used" (weaker).
Bifrost only reads.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta

RISE_K = 3.0
RISE_MIN = 3
RETURN_FOLLOWS_K = 2.0  # the return rises this much as well → circulation, no draw
DISINFECT_C = 60.0
HUMID_JUMP = 8.0  # %RH within HUMID_MIN
HUMID_MIN = 10
MIN_MINUTES = 4
WINDOW_MIN = 10
TIMER_DAYS = 3  # pulses in the same 15-min slot on this many days = circulation timer


class HotWater:
    def __init__(self, min_minutes: int = MIN_MINUTES, window_min: int = WINDOW_MIN) -> None:
        self.min_minutes, self.window_min = min_minutes, window_min
        self.out: deque = deque(maxlen=240)  # (ts, °C)
        self.ret: deque = deque(maxlen=240)
        self.hum: dict[str, deque] = {}  # bath → (ts, %RH)
        self.draw: dict | None = None
        self.pulses: dict[int, set] = {}  # 15-min slot of the day → dates with a circulation pulse
        self.jumps: deque = deque(maxlen=50)  # (ts, bath)
        self.pending: deque = deque(maxlen=20)  # finished draws waiting for a humidity jump
        self.events: deque = deque(maxlen=50)

    @staticmethod
    def _slot(ts: datetime) -> int:
        return (ts.hour * 60 + ts.minute) // 15

    def timer_slots(self) -> list[int]:
        return sorted(s for s, days in self.pulses.items() if len(days) >= TIMER_DAYS)

    def _before(self, q: deque, ts: datetime, minutes: float) -> float | None:
        old = [v for t, v in q if ts - timedelta(minutes=minutes) <= t <= ts - timedelta(minutes=minutes - 1)] or [v for t, v in q if t <= ts - timedelta(minutes=minutes)]
        return old[-1] if old else (q[0][1] if q else None)

    def feed_out(self, ts: datetime, v: float) -> list[dict]:
        self.out.append((ts, v))
        base = self._before(self.out, ts, RISE_MIN)
        rbase, rnow = self._before(self.ret, ts, RISE_MIN), (self.ret[-1][1] if self.ret else None)
        if self.draw is None:
            if base is not None and v - base >= RISE_K and v < DISINFECT_C:
                follows = rbase is not None and rnow is not None and rnow - rbase >= RETURN_FOLLOWS_K
                if follows or self._slot(ts) in self.timer_slots():
                    self.pulses.setdefault(self._slot(ts), set()).add(ts.date())  # circulation – learn its time
                    return []
                self.draw = {"start": ts, "peak": v, "base": base}
            return []
        d = self.draw
        if v >= DISINFECT_C:
            self.draw = None  # thermal disinfection
            return []
        d["peak"] = max(d["peak"], v)
        if v <= d["peak"] - 1.0 or v <= d["base"] + 1.0:  # the pipe cools again: the draw ended
            self.draw = None
            mins = (ts - d["start"]).total_seconds() / 60
            if mins >= 1:
                self.pending.append({"start": d["start"], "end": ts, "minutes": round(mins, 1)})
        return self._match(ts)

    def feed_return(self, ts: datetime, v: float) -> None:
        self.ret.append((ts, v))

    def feed_humidity(self, bath: str, ts: datetime, v: float) -> list[dict]:
        q = self.hum.setdefault(bath[:60], deque(maxlen=120))
        q.append((ts, v))
        old = [x for t, x in q if ts - t <= timedelta(minutes=HUMID_MIN)]
        if old and v - min(old) >= HUMID_JUMP and not any(b == bath and ts - t < timedelta(minutes=30) for t, b in self.jumps):
            self.jumps.append((ts, bath))
        return self._match(ts)

    def _match(self, now: datetime) -> list[dict]:
        """Finished draws: a shower when long enough and a bathroom got humid around it; else hot water used."""
        out = []
        win = timedelta(minutes=self.window_min)
        for d in list(self.pending):
            long = d["minutes"] >= self.min_minutes
            bath = next((b for t, b in self.jumps if d["start"] - win <= t <= d["end"] + win), None) if long else None
            if bath or now - d["end"] > win or not long:
                self.pending.remove(d)
                ev = {"kind": "shower" if bath else "hot_water", "at": d["start"], "minutes": d["minutes"], "bath": bath}
                self.events.append(ev)
                out.append(ev)
        return out

    def tick(self, now: datetime) -> list[dict]:
        return self._match(now)

    def last(self, kind: str, now: datetime, minutes: int = 20) -> dict | None:
        return next((e for e in reversed(self.events) if e["kind"] == kind and now - e["at"] <= timedelta(minutes=minutes)), None)
