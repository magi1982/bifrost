"""0.25.4: fixed Bluetooth devices as a reference for locating (pure logic, no HA access).

A fixed device sends all day; the gateways measure it all day. Two kinds of reference:

* **placed on the map** – the exact spot is known: a *living calibration point* (median of the last 6 h),
  used like a manual calibration point;
* **HA area only** – the room is known, not the spot: a *room fingerprint* (median per gateway over 7 days
  of all fixed devices in that room), used as a second opinion for the room of moving devices, as a drift check
  and – weakly – for the gateway offsets.

Only good references count: fixed address, ≥ 2 gateways, known for ≥ 1 day, not switched off, and – with three or more
devices in a room – not an outlier against the room's median.
"""

from __future__ import annotations

import math
import statistics

BUCKET_S = 3600  # one median per gateway and hour
KEEP_BUCKETS = 7 * 24  # 7 days of hours
FEED_EVERY_S = 60  # one reading per device and minute
LIVING_BUCKETS = 6  # a living calibration point: median of the last 6 hours
MIN_AGE_S = 24 * 3600  # a reference must be known for a day
MIN_GATEWAYS = 2
OUTLIER_DB = 10.0  # RMS difference to the median of all devices of the room (from 3 devices on)
DRIFT_DB = 8.0  # last 24 h against 7 days, per gateway
MISMATCH_S = 600  # measured room ≠ HA room for this long → shown
MOVED_M = 3.0  # placed device measured this far away …
MOVED_FACTOR = 2.0  # … and this many times its usual error …
MOVED_S = 3600  # … for an hour → "was it moved?"
MIN_RSSI = -100.0


def _median_vec(vecs: list[dict[str, float]]) -> dict[str, float]:
    acc: dict[str, list[float]] = {}
    for v in vecs:
        for s, r in v.items():
            acc.setdefault(s, []).append(r)
    return {s: round(statistics.median(x), 1) for s, x in acc.items()}


def rms(a: dict[str, float], b: dict[str, float]) -> float | None:
    """dB distance over the gateways both vectors have (None with fewer than MIN_GATEWAYS in common)."""
    common = set(a) & set(b)
    if len(common) < MIN_GATEWAYS:
        return None
    return math.sqrt(sum((a[s] - b[s]) ** 2 for s in common) / len(common))


def room_centre(rooms: list[dict], area: str) -> tuple[float, float] | None:
    """Centre of the largest rectangle of a room (as the map draws the room name)."""
    best = None
    for r in rooms:
        if r.get("area") != area:
            continue
        for q in r.get("rects") or []:
            if best is None or q[2] * q[3] > best[2] * best[3]:
                best = q
    return (best[0] + best[2] / 2, best[1] + best[3] / 2) if best else None


class References:
    """Hourly medians per fixed device and gateway, and what follows from them."""

    def __init__(self, data: dict | None = None) -> None:
        data = data or {}
        self.hist: dict[str, list] = {a: [list(b) for b in h] for a, h in (data.get("hist") or {}).items() if isinstance(h, list)}
        self.first: dict[str, float] = {a: float(t) for a, t in (data.get("first") or {}).items()}
        self.off: set[str] = set(data.get("off") or [])
        self.cur: dict[str, dict] = {}  # address → {"t": bucket start, "acc": {source: [rssi]}}
        self.fed: dict[str, float] = {}
        self.err: dict[str, list[tuple[float, float]]] = {}  # placed devices: (time, measured distance in m)
        self.mismatch: dict[str, float] = {}  # address → since when the measured room differs from the HA room

    def to_json(self) -> dict:
        return {"hist": self.hist, "first": self.first, "off": sorted(self.off)}

    # --- collecting ---------------------------------------------------------------------------
    def feed(self, address: str, vec: dict[str, float], now: float) -> None:
        """One reading of a fixed device (its filtered value per gateway). At most one per FEED_EVERY_S."""
        if not vec or now - self.fed.get(address, 0.0) < FEED_EVERY_S:
            return
        self.fed[address] = now
        self.first.setdefault(address, now)
        start = now - now % BUCKET_S
        cur = self.cur.get(address)
        if cur is None or cur["t"] != start:
            if cur is not None and cur["acc"]:
                self._close(address, cur)
            cur = self.cur[address] = {"t": start, "acc": {}}
        for s, r in vec.items():
            cur["acc"].setdefault(s, []).append(float(r))

    def _close(self, address: str, cur: dict) -> None:
        med = {s: round(statistics.median(v), 1) for s, v in cur["acc"].items()}
        h = self.hist.setdefault(address, [])
        h.append([cur["t"], med])
        del h[: max(0, len(h) - KEEP_BUCKETS)]

    def _buckets(self, address: str, since: float) -> list[dict[str, float]]:
        out = [b[1] for b in self.hist.get(address, []) if b[0] >= since]
        cur = self.cur.get(address)
        if cur and cur["acc"] and cur["t"] >= since:
            out.append({s: statistics.median(v) for s, v in cur["acc"].items()})
        return out

    def vec(self, address: str, now: float, hours: int = KEEP_BUCKETS) -> dict[str, float]:
        return _median_vec(self._buckets(address, now - hours * BUCKET_S))

    # --- who counts ---------------------------------------------------------------------------
    def status(self, address: str, now: float, fixed: bool = True) -> str:
        """ok, off, rotating, young, few_gateways or none (no data). Outliers are judged per room (see rooms())."""
        if not fixed:
            return "rotating"
        if address in self.off:
            return "off"
        if address not in self.first:
            return "none"
        if now - self.first[address] < MIN_AGE_S:
            return "young"
        if len(self.vec(address, now)) < MIN_GATEWAYS:
            return "few_gateways"
        return "ok"

    def rooms(self, ha_area: dict[str, str], fixed: set[str], now: float) -> tuple[dict[str, dict[str, float]], dict[str, dict]]:
        """Room fingerprints from the good references with an HA area, and the outliers with their dB difference."""
        by_room: dict[str, dict[str, dict[str, float]]] = {}
        for a, area in ha_area.items():
            if area and a in fixed and self.status(a, now) == "ok":
                by_room.setdefault(area, {})[a] = self.vec(a, now)
        prints, outliers = {}, {}
        for area, devs in by_room.items():
            keep = dict(devs)
            if len(devs) >= 3:  # with two devices nobody can tell which one is wrong – both stay
                room = _median_vec(list(devs.values()))
                for a, v in devs.items():
                    d = rms(v, room)
                    if d is not None and d > OUTLIER_DB:
                        outliers[a] = {"room": area, "db": round(d, 1)}
                        keep.pop(a, None)
            if keep:
                prints[area] = _median_vec(list(keep.values()))
        return prints, outliers

    def set_use(self, address: str, on: bool) -> None:
        (self.off.discard if on else self.off.add)(address)

    # --- uses ---------------------------------------------------------------------------------
    @staticmethod
    def nearest_room(vec: dict[str, float], prints: dict[str, dict[str, float]]) -> str | None:
        """The room whose fingerprint is closest to these values (a second opinion for moving devices)."""
        best, dist = None, None
        for area, p in prints.items():
            d = rms(vec, p)
            if d is not None and (dist is None or d < dist):
                best, dist = area, d
        return best

    def living_points(self, placed: dict[str, dict], now: float) -> list[dict]:
        """Calibration points at the exact spot of placed fixed devices: median of the last LIVING_BUCKETS hours."""
        out = []
        for a, spot in placed.items():
            if self.status(a, now) not in ("ok", "young"):
                continue  # a placed device counts from the first hours on – its spot is known
            v = self.vec(a, now, LIVING_BUCKETS)
            if len(v) >= MIN_GATEWAYS:
                out.append({"floor": spot["floor"], "x": spot["x"], "y": spot["y"], "vec": v, "auto": True, "addr": a})
        return out

    def drift(self, prints_now: dict[str, dict[str, float]], ha_area: dict[str, str], fixed: set[str], now: float) -> list[dict]:
        """Gateways whose values in a room changed a lot within a day (moved, firmware, a new cupboard)."""
        out = []
        for area in prints_now:
            devs = [a for a, ar in ha_area.items() if ar == area and a in fixed and self.status(a, now) == "ok"]
            day = _median_vec([self.vec(a, now, 24) for a in devs])
            week = _median_vec([_median_vec(self._buckets(a, now - KEEP_BUCKETS * BUCKET_S)[:-24] or [{}]) for a in devs])
            for s in set(day) & set(week):
                if abs(day[s] - week[s]) >= DRIFT_DB:
                    out.append({"gateway": s, "room": area, "db": round(day[s] - week[s], 1)})
        return out

    @staticmethod
    def pseudo_points(prints: dict[str, dict[str, float]], maps: dict[str, dict]) -> list[dict]:
        """Room fingerprints at the room centre – rough points for the gateway offsets only (weak: a fallback)."""
        out = []
        for floor, m in maps.items():
            for area, p in prints.items():
                c = room_centre(m.get("rooms") or [], area)
                if c:
                    out.append({"floor": floor, "x": c[0], "y": c[1], "vec": p})
        return out

    def placed_error(self, address: str, dist: float, now: float) -> bool:
        """Record how far a placed device is measured from its spot; True once it looks moved (ask the owner)."""
        h = self.err.setdefault(address, [])
        h.append((now, dist))
        del h[: max(0, len(h) - 24 * 60)]
        last = [d for t, d in h if now - t <= MOVED_S]
        before = [d for t, d in h if now - t > MOVED_S]
        if len(last) < 30 or len(before) < 120:
            return False
        usual = statistics.median(before)
        return statistics.median(last) > max(MOVED_M, MOVED_FACTOR * usual)

    def room_mismatch(self, address: str, measured: str | None, ha_room: str | None, now: float) -> bool:
        """True once the measured room has differed from the HA room for MISMATCH_S."""
        if not measured or not ha_room or measured == ha_room:
            self.mismatch.pop(address, None)
            return False
        since = self.mismatch.setdefault(address, now)
        return now - since >= MISMATCH_S
