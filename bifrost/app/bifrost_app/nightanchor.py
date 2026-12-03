"""0.50 – free calibration points for Bluetooth locating.

* **Night anchor** (proposal 22): a phone that lies still from 23:00 to 06:00 lies in a bedroom. Bifrost proposes
  the room it saw most often. After one "Yes", every still night gives one weak calibration point there.
* **Phone as iBeacon** (proposal 25): the HA Companion app on Android can send an iBeacon ("BLE Transmitter"
  sensor). Bifrost finds this sensor, links the beacon to the phone and uses its measured power.
"""

from __future__ import annotations

import re
import statistics
from collections import deque

NIGHT = (23, 6)  # local hours: from 23:00 to 06:00
NIGHT_MIN = 120  # looks (one a minute at most) before a night counts
NIGHT_STILL = 4.0  # dB – median change of the strongest gateways that still counts as "lies still"
NIGHT_GAP_S = 60.0  # at most one look per minute
NIGHT_W = 0.5  # weight of one night point (a motion point has 0.3–1.0, a calibration point 1.0)
NIGHT_TOP = 3  # the strongest gateways that must stay calm
MAX_KEYS = 12
KEY_RE = re.compile(r"^[A-Za-z0-9_.:\-]{1,120}$")


def in_night(hour: int) -> bool:
    a, b = NIGHT
    return hour >= a or hour < b


def _median_vec(looks: list[dict[str, float]]) -> dict[str, float]:
    """Median per gateway over all looks. A look without the gateway counts as "below the others", so a weak gateway
    is not made stronger by only its loud moments. A gateway heard in at most half of the looks is left out."""
    n = len(looks)
    out = {}
    for s in {s for v in looks for s in v}:
        vals = sorted((v[s] for v in looks if s in v), reverse=True)
        if len(vals) * 2 > n:
            out[s] = round(vals[n // 2] if n // 2 < len(vals) else vals[-1], 1)
    return out


def is_still(looks: list[dict[str, float]]) -> bool:
    """Lies still: the strongest gateways of the night change by at most NIGHT_STILL dB (median of all steps)."""
    if len(looks) < 2:
        return False
    med = _median_vec(looks)
    top = sorted(med, key=lambda s: -med[s])[:NIGHT_TOP]
    if not top:
        return False
    steps = []
    for a, b in zip(looks, looks[1:], strict=False):
        d = [abs(a[s] - b[s]) for s in top if s in a and s in b]
        if d:
            steps.append(statistics.median(d))
    return bool(steps) and statistics.median(steps) <= NIGHT_STILL


class NightWatch:
    """Collects the night looks of the people's phones. Spots: key → {floor, room, x, y} after a "Yes"."""

    def __init__(self, saved: dict | None = None) -> None:
        saved = saved if isinstance(saved, dict) else {}
        self.spots: dict[str, dict] = {k: v for k, v in (saved.get("spots") or {}).items() if KEY_RE.match(str(k)) and _spot_ok(v)}
        self.no: dict[str, str] = {k: str(v)[:80] for k, v in (saved.get("no") or {}).items() if KEY_RE.match(str(k))}  # key → room said "No" to
        self.proposals: dict[str, dict] = {}  # key → {room, floor, x, y, name, nights}
        self.nights: dict[str, int] = {k: int(v) for k, v in (saved.get("nights") or {}).items() if KEY_RE.match(str(k)) and isinstance(v, int)}
        self._looks: dict[str, deque] = {}
        self._rooms: dict[str, dict[tuple, int]] = {}
        self._last: dict[str, float] = {}
        self._night_of: dict[str, int] = {}
        self._names: dict[str, str] = {}

    def saved(self) -> dict:
        return {"spots": self.spots, "no": self.no, "nights": self.nights}

    def feed(self, key: str, name: str, vec: dict[str, float], floor: str | None, room: str | None, hour: int, day: int, now: float) -> None:
        """One look of a person's phone. ``day`` = the date number of the morning this night ends in."""
        if not KEY_RE.match(key) or not in_night(hour) or not vec:
            return
        if key not in self._looks and len(self._looks) >= MAX_KEYS:
            return
        if self._night_of.get(key) != day:  # a new night: start again
            self._looks[key] = deque(maxlen=7 * 60 + 10)
            self._rooms[key] = {}
            self._night_of[key] = day
            self._last.pop(key, None)
        if now - self._last.get(key, -1e9) < NIGHT_GAP_S:
            return
        self._last[key] = now
        self._looks[key].append({s: float(r) for s, r in vec.items()})
        if floor and room:
            rk = (floor, room)
            self._rooms[key][rk] = self._rooms[key].get(rk, 0) + 1
        self._names[key] = name[:40]

    def morning(self, centre) -> list[dict]:  # noqa: ANN001 – centre(floor, room) → (x, y) | None
        """After 06:00: judge each night once. Returns the new calibration points (confirmed spots only)."""
        out = []
        for key in list(self._looks):
            looks = list(self._looks.pop(key))
            rooms = self._rooms.pop(key, {})
            self._night_of.pop(key, None)
            self._last.pop(key, None)
            if len(looks) < NIGHT_MIN or not is_still(looks):
                continue
            spot = self.spots.get(key)
            if spot:
                vec = _median_vec(looks)
                if len(vec) >= 2:
                    self.nights[key] = self.nights.get(key, 0) + 1
                    out.append({"floor": spot["floor"], "x": spot["x"], "y": spot["y"], "vec": vec, "w": NIGHT_W, "src": "night"})
                continue
            if not rooms:
                continue
            (floor, room), n = max(rooms.items(), key=lambda kv: kv[1])
            if n < len(looks) // 2 or self.no.get(key) == room:
                continue
            xy = centre(floor, room)
            if not xy:
                continue
            p = self.proposals.get(key)
            same = p and p["room"] == room
            self.proposals[key] = {
                "key": key,
                "name": self._names.get(key, key)[:40],
                "floor": floor,
                "room": room,
                "x": round(xy[0], 2),
                "y": round(xy[1], 2),
                "nights": (p["nights"] + 1) if same else 1,
            }
        return out

    def answer(self, key: str, yes: bool) -> bool:
        p = self.proposals.pop(key, None)
        if not p:
            return False
        if yes:
            self.spots[key] = {k: p[k] for k in ("floor", "room", "x", "y", "name")}
            self.no.pop(key, None)
        else:
            self.no[key] = p["room"]
        return True

    def forget(self, key: str) -> bool:
        hit = self.spots.pop(key, None) is not None
        self.nights.pop(key, None)
        return hit

    def view(self) -> dict:
        return {
            "proposals": list(self.proposals.values()),
            "spots": [{"key": k, **v, "nights": self.nights.get(k, 0)} for k, v in self.spots.items()],
            "watching": len(self._looks),
        }


def _spot_ok(v: object) -> bool:
    return isinstance(v, dict) and isinstance(v.get("floor"), str) and isinstance(v.get("room"), str) and all(isinstance(v.get(k), (int, float)) for k in ("x", "y"))


# --- phone as iBeacon (Companion app "BLE Transmitter") ---------------------------------------------
TX_SUFFIX = "_ble_transmitter"
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def _attr(attrs: dict, *names: str):  # noqa: ANN202
    """Attribute by name, without regard to case, spaces or underscores ("Measured power" = "measured_power")."""
    norm = {re.sub(r"[\s_]+", "_", str(k).strip().lower()): v for k, v in (attrs or {}).items()}
    for n in names:
        if n in norm:
            return norm[n]
    return None


def _int(v: object) -> int | None:
    try:
        i = int(str(v).strip())
    except (TypeError, ValueError):
        return None
    return i if 0 <= i <= 65535 else None


def companion_beacons(states: dict[str, dict]) -> dict[str, dict]:
    """Companion app BLE Transmitter sensors → {"beacon:<uuid>-<major>-<minor>": {entity_id, name, tracker, on, measured}}."""
    out: dict[str, dict] = {}
    for eid, st in states.items():
        if not (eid.startswith("sensor.") and eid.endswith(TX_SUFFIX)) or not isinstance(st, dict):
            continue
        a = st.get("attributes") or {}
        uuid = str(_attr(a, "id", "uuid") or "").strip().lower()
        major, minor = _int(_attr(a, "major")), _int(_attr(a, "minor"))
        if not UUID_RE.match(uuid) or major is None or minor is None:
            continue
        measured = _attr(a, "measured_power")
        try:
            measured = float(measured) if measured is not None and -120 <= float(measured) <= 0 else None
        except (TypeError, ValueError):
            measured = None
        prefix = eid[len("sensor.") : -len(TX_SUFFIX)]
        name = str(a.get("friendly_name") or prefix.replace("_", " ").title())
        name = re.sub(r"\s*BLE Transmitter$", "", name, flags=re.I).strip()[:40] or prefix[:40]
        state = str(st.get("state") or "").lower()
        out[f"beacon:{uuid}-{major}-{minor}"] = {
            "entity_id": eid,
            "name": name,
            "tracker": f"device_tracker.{prefix}",
            "on": state not in ("", "off", "stopped", "unavailable", "unknown"),
            "measured": measured,
        }
    return out
