"""Bluetooth moves while everybody is away (0.24) – three cases.

1. **A device lies still** (forgotten phone, TV, sensor): never counts. After 24 h within 1 m of one spot Bifrost asks
   once whether it is a fixed device and recommends hiding it on the live map.
2. **A known device moves** (bound to a person – household or named visitor): somebody is home. Bifrost does not say
   "empty", withdraws *empty confirmed* and – for household devices – sends one push.
3. **An unknown device moves inside**: a suspicion (``binary_sensor.bifrost_suspicious_entry``, source bluetooth) and
   a push. A rotating address (iPhone without IRK) is only *info*.

"Moves" = a confirmed room change (RoomKeeper: ≥ 2 fixes or 0.5 m inside), the old room held ≥ 30 s, heard by ≥ 2
gateways, not only a floor change. Without inside motion within ±60 s it is *info* only. Setting off / info / normal.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

MODES = ("off", "info", "normal")
HELD = timedelta(seconds=30)
MOTION_NEAR = timedelta(seconds=60)
STILL_FOR = timedelta(hours=24)
STILL_M = 1.0
HOLD_SUSPICION = timedelta(minutes=30)


class MoveWatch:
    def __init__(self) -> None:
        self.room: dict[str, tuple[str | None, str | None, datetime]] = {}  # key → (floor, room, since)
        self.still: dict[str, tuple[str, float, float, datetime]] = {}  # key → (floor, x, y, since)
        self.suspicion: dict | None = None
        self.pushed_away: set[str] = set()  # household devices already announced in this away stretch

    def update(self, rows: list[dict], now: datetime, away: bool, motion_times: list[datetime], mode: str = "normal") -> list[dict]:
        """Feed the current Bluetooth rows; returns events {kind: known|unknown|info, row, from, to}."""
        out: list[dict] = []
        if not away:
            self.pushed_away.clear()
        for r in rows:
            pos, key = r.get("pos"), r.get("key") or r.get("address")
            if not pos or not key:
                continue
            prev = self.room.get(key)
            cur = (pos.get("floor"), r.get("room"), now)
            if prev is None or (prev[0], prev[1]) == (cur[0], cur[1]):
                if prev is None:
                    self.room[key] = cur
                continue
            moved_floor_only = prev[1] is None or cur[1] is None
            held = now - prev[2] >= HELD
            self.room[key] = cur
            if mode == "off" or not away or moved_floor_only or not held or (r.get("scanners") or 0) < 2 or r.get("hidden"):
                continue
            near = any(abs((now - t).total_seconds()) <= MOTION_NEAR.total_seconds() for t in motion_times)
            if r.get("person"):
                kind = "known" if near and mode == "normal" else "info"
            elif r.get("fixed") and not r.get("irk"):
                kind = "unknown" if near and mode == "normal" else "info"
            else:
                kind = "info"  # a rotating address cannot be followed
            if kind == "unknown":
                self.suspicion = {"name": r.get("label"), "room": cur[1], "ts": now}
            out.append({"kind": kind, "row": r, "from": prev[1], "to": cur[1]})
        if self.suspicion and now - self.suspicion["ts"] > HOLD_SUSPICION:
            self.suspicion = None
        return out

    def still_devices(self, rows: list[dict], now: datetime) -> list[dict]:
        """Fixed devices that stayed within 1 m for 24 h (asked once by the caller)."""
        out = []
        for r in rows:
            pos, key = r.get("pos"), r.get("key") or r.get("address")
            if not pos or not key or not r.get("fixed") or r.get("hidden") or r.get("person"):
                continue
            s = self.still.get(key)
            if s is None or s[0] != pos.get("floor") or math.hypot(pos["x"] - s[1], pos["y"] - s[2]) > STILL_M:
                self.still[key] = (pos.get("floor"), pos["x"], pos["y"], now)
            elif now - s[3] >= STILL_FOR:
                out.append(r)
        return out
