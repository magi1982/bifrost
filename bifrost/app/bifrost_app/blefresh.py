"""Bluetooth trackers by "last seen", not by their state (0.26).

A Bluetooth tracker in Home Assistant (iBeacon, Private BLE Device, BLE tracker) often keeps its last state:
a car that drove away hours ago can still read "home". Bifrost therefore judges every Bluetooth tracker by when
it was last seen:

* **Last seen** – from the Bifrost Bridge (the advertisement itself) when the device is known there, otherwise
  from the timestamps of its own distance / signal sensors (same HA device), never from the tracker state.
* **Timeout** – not seen for longer than the timeout (default 180 s, per tracker in Setup) ⇒ away.
* **Departure** – the distance rose clearly (over 10 m) and then the signal stopped ⇒ "probably left" after
  60 s, without waiting for the full timeout. **Arrival** – the distance falls and the signal stays.
* **Foreign devices** (a neighbour's car with the same beacon UUID): seen only rarely, only briefly or only far
  away ⇒ "foreign", ignored for presence. Learned per tracker, never hard-coded; the owner can mark a tracker
  as own or foreign in Setup. Only the concrete tracker counts – a shared manufacturer UUID is not enough.
"""

from __future__ import annotations

import re
from collections import deque
from datetime import datetime, timedelta

BLE_INTEGRATIONS = ("private_ble_device", "ibeacon", "bluetooth_le_tracker")
DEFAULT_TIMEOUT = 180
MIN_TIMEOUT, MAX_TIMEOUT = 30, 3600
LEAVE_DISTANCE = 10.0  # m – the last distance before the silence
LEAVE_RISE = 5.0  # m – rose by at least this over the recent normal
LEAVE_QUIET = 60  # s – silence after a far distance ⇒ "probably left"
ARRIVE_STABLE = 60  # s – seen this long with a falling distance ⇒ "arrived"
LEARN_DAYS = 14
MIN_OBSERVED_DAYS = 3  # before that, a tracker is never called foreign by learning
OWN_MINUTES = 30  # seen at least this long on a day …
OWN_DAYS = 3  # … on this many days ⇒ own
FOREIGN_LONGEST = 5  # min – never seen longer than this in one go …
FOREIGN_DISTANCE = 20.0  # m – … or never closer than this ⇒ foreign
MARKS = ("auto", "own", "foreign")
_DIST = re.compile(r"distance|abstand|entfernung", re.I)
_RSSI = re.compile(r"rssi|signal", re.I)

HOME, AWAY, LEFT, ARRIVED, FOREIGN, UNKNOWN = "home", "away", "left", "arrived", "foreign", "unknown"
OWN, FOREIGN_CLASS, UNCLEAR = "own", "foreign", "unclear"


def is_ble_tracker(entity_id: str, integration: str | None, attrs: dict | None) -> bool:
    if not entity_id.startswith("device_tracker."):
        return False
    st = str((attrs or {}).get("source_type") or "").lower()
    return (integration or "") in BLE_INTEGRATIONS or st.startswith("bluetooth")


def sibling_sensors(tracker: str, registry: list[dict], states: dict[str, dict]) -> dict[str, list[str]]:
    """{"distance": [...], "rssi": [...]} – sensors of the same HA device as the tracker."""
    regs = {e.get("entity_id"): e for e in registry if e.get("entity_id")}
    dev = (regs.get(tracker) or {}).get("device_id")
    out: dict[str, list[str]] = {"distance": [], "rssi": []}
    if not dev:
        return out
    for eid, e in regs.items():
        if e.get("device_id") != dev or not str(eid).startswith("sensor."):
            continue
        attrs = (states.get(eid) or {}).get("attributes") or {}
        dc = str(attrs.get("device_class") or e.get("device_class") or e.get("original_device_class") or "").lower()
        unit = str(attrs.get("unit_of_measurement") or "").lower()
        if dc == "distance" or unit in ("m", "cm") and _DIST.search(eid):
            out["distance"].append(eid)
        elif dc == "signal_strength" or unit == "dbm" or _RSSI.search(eid):
            out["rssi"].append(eid)
    return out


def beacon_id(attrs: dict | None) -> str | None:
    a = attrs or {}
    u, ma, mi = a.get("uuid"), a.get("major"), a.get("minor")
    if u and ma is not None and mi is not None:
        return f"{str(u).lower()}-{ma}-{mi}"
    return None


def _ts(st: dict | None, now: datetime) -> datetime | None:
    """Newest of last_reported / last_updated of a state (HA ≥ 2024.3 reports even unchanged values)."""
    best = None
    for k in ("last_reported", "last_updated"):
        v = (st or {}).get(k)
        if not v:
            continue
        try:
            t = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        except ValueError:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=now.tzinfo)
        best = t if best is None or t > best else best
    return best


def validate_setting(body: object) -> tuple[str, dict]:
    """{entity_id, timeout?, mark?} – raises ValueError."""
    if not isinstance(body, dict):
        raise ValueError("invalid body")
    eid = body.get("entity_id")
    if not isinstance(eid, str) or not re.match(r"^device_tracker\.[a-z0-9_]{1,120}$", eid):
        raise ValueError("entity_id: a device_tracker")
    out: dict = {}
    if "timeout" in body:
        t = body["timeout"]
        if isinstance(t, bool) or not isinstance(t, int) or not MIN_TIMEOUT <= t <= MAX_TIMEOUT:
            raise ValueError(f"timeout: {MIN_TIMEOUT}–{MAX_TIMEOUT} s")
        out["timeout"] = t
    if "mark" in body:
        if body["mark"] not in MARKS:
            raise ValueError("mark: auto, own or foreign")
        out["mark"] = body["mark"]
    if not out:
        raise ValueError("nothing to change")
    return eid, out


class Freshness:
    """Last seen, distance history and learned own/foreign class per Bluetooth tracker."""

    def __init__(self, learned: dict | None = None) -> None:
        self.dist: dict[str, deque] = {}  # tracker → (ts, metres)
        self.last_seen: dict[str, datetime] = {}
        self.source: dict[str, str] = {}
        self.days: dict[str, dict] = {k: v for k, v in (learned or {}).items() if isinstance(v, dict)}  # tracker → {date: {...}}
        self._prev_obs: dict[str, datetime] = {}
        self._run: dict[str, datetime] = {}  # start of the current "seen" run

    def dump(self) -> dict:
        return self.days

    # --- observing ----------------------------------------------------------------------------
    def observe(self, tracker: str, states: dict[str, dict], sib: dict[str, list[str]], bridge: tuple[datetime, str] | None, now: datetime, timeout: int = DEFAULT_TIMEOUT) -> None:
        seen: datetime | None = None
        source = ""
        if bridge:
            seen, source = bridge
        for eid in sib.get("distance", []) + sib.get("rssi", []):
            if str((states.get(eid) or {}).get("state") or "").lower() in ("", "unavailable", "unknown"):
                continue  # 0.31: no value = not seen
            t = _ts(states.get(eid), now)
            if t and (seen is None or t > seen):
                seen = t
                src = ((states.get(eid) or {}).get("attributes") or {}).get("source")
                if src and not source:
                    source = str(src)[:80]
        if seen is None and not sib.get("distance") and not sib.get("rssi"):
            # no sensors and no bridge: the tracker's own update time is all there is (better than its state)
            seen = _ts(states.get(tracker), now)
        if not source:
            src = ((states.get(tracker) or {}).get("attributes") or {}).get("source")
            source = str(src)[:80] if src else ""
        if seen:
            self.last_seen[tracker] = max(seen, self.last_seen.get(tracker, seen))
        if source:
            self.source[tracker] = source
        for eid in sib.get("distance", []):
            st = states.get(eid) or {}
            try:
                m = float(str(st.get("state")).replace(",", "."))
            except (TypeError, ValueError):
                continue
            t = _ts(st, now) or now
            q = self.dist.setdefault(tracker, deque(maxlen=60))
            if not q or q[-1][0] < t:
                q.append((t, m * (0.01 if str((st.get("attributes") or {}).get("unit_of_measurement") or "").lower() == "cm" else 1.0)))
            break
        self._learn(tracker, now, timeout)

    def _learn(self, tracker: str, now: datetime, timeout: int) -> None:
        ls = self.last_seen.get(tracker)
        prev = self._prev_obs.get(tracker)
        self._prev_obs[tracker] = now
        visible = ls is not None and (now - ls).total_seconds() <= timeout
        day = now.astimezone().date().isoformat()
        rec = self.days.setdefault(tracker, {}).setdefault(day, {"min": 0.0, "longest": 0.0, "dmin": None})
        if visible:
            if prev and (now - prev) <= timedelta(minutes=5):
                rec["min"] = round(rec["min"] + (now - prev).total_seconds() / 60, 2)
            start = self._run.setdefault(tracker, now)
            rec["longest"] = round(max(rec["longest"], (now - start).total_seconds() / 60), 2)
            q = self.dist.get(tracker)
            if q:
                d = q[-1][1]
                rec["dmin"] = d if rec["dmin"] is None else min(rec["dmin"], d)
        else:
            self._run.pop(tracker, None)
        keep = sorted(self.days[tracker])[-LEARN_DAYS:]
        self.days[tracker] = {k: self.days[tracker][k] for k in keep}

    # --- judging ------------------------------------------------------------------------------
    def learned_class(self, tracker: str) -> tuple[str, str]:
        """(own / foreign / unclear, why) from the last 14 days."""
        days = self.days.get(tracker) or {}
        if len(days) < MIN_OBSERVED_DAYS:
            return UNCLEAR, "learning"
        seen = [d for d in days.values() if d.get("min", 0) > 0]
        long_days = sum(1 for d in seen if d.get("min", 0) >= OWN_MINUTES)
        dmins = [d["dmin"] for d in seen if d.get("dmin") is not None]
        if long_days >= OWN_DAYS or (dmins and min(dmins) < 8):
            return OWN, "often_close"
        if not seen:
            return UNCLEAR, "not_seen"
        longest = max(d.get("longest", 0) for d in seen)
        if longest < FOREIGN_LONGEST:
            return FOREIGN_CLASS, "only_briefly"
        if dmins and min(dmins) > FOREIGN_DISTANCE:
            return FOREIGN_CLASS, "only_far"
        if len(seen) <= 2 and len(days) >= 7:
            return FOREIGN_CLASS, "rarely"
        return UNCLEAR, "mixed"

    def verdict(self, tracker: str, now: datetime, timeout: int = DEFAULT_TIMEOUT, mark: str = "auto", assigned: bool = False) -> dict:
        """What the tracker means right now: home / arrived / left / away / foreign / unknown."""
        cls, why = (OWN, "marked") if mark == "own" else (FOREIGN_CLASS, "marked") if mark == "foreign" else self.learned_class(tracker)
        if assigned and mark != "foreign" and cls != OWN:
            cls, why = OWN, "assigned"  # assigned to a person in Setup: only this concrete tracker counts
        ls = self.last_seen.get(tracker)
        q = list(self.dist.get(tracker) or [])
        dist = q[-1][1] if q else None
        out = {"class": cls, "class_why": why, "last_seen": ls.isoformat() if ls else None, "ago_s": None, "distance": dist, "source": self.source.get(tracker, ""), "timeout": timeout}
        if cls == FOREIGN_CLASS:
            return {**out, "state": FOREIGN, "why": "foreign"}
        if ls is None:
            return {**out, "state": UNKNOWN, "why": "never_seen"}
        ago = max(0.0, (now - ls).total_seconds())
        out["ago_s"] = round(ago)
        if ago > timeout:
            return {**out, "state": AWAY, "why": "timeout"}
        if dist is not None and dist >= LEAVE_DISTANCE and ago >= LEAVE_QUIET and len(q) >= 2:
            before = [m for t, m in q[:-1] if (q[-1][0] - t) <= timedelta(minutes=15)][-6:]
            if before and dist - sorted(before)[len(before) // 2] >= LEAVE_RISE:
                return {**out, "state": LEFT, "why": "distance_rose_then_silence"}
        if len(q) >= 3 and dist is not None:
            recent = [m for t, m in q if (q[-1][0] - t).total_seconds() <= 300]
            if recent and recent[0] - dist >= LEAVE_RISE and (q[-1][0] - next(t for t, m in q if m == recent[0])).total_seconds() >= ARRIVE_STABLE:
                return {**out, "state": ARRIVED, "why": "distance_falls_signal_stays"}
        if cls == UNCLEAR and why == "learning" and dist is not None and dist >= FOREIGN_DISTANCE:
            return {**out, "state": UNKNOWN, "why": "new_far"}  # 0.31: a new tracker seen only far away is no proof
        return {**out, "state": HOME, "why": "seen"}


def presence_state(v: dict) -> str | None:
    """The tracker state Bifrost uses instead of HA's: "home", "not_home", or None (keep HA's / ignore)."""
    if v["state"] in (HOME, ARRIVED):
        return "home"
    if v["state"] in (AWAY, LEFT):
        return "not_home"
    return None
