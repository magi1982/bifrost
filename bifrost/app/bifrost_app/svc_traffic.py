"""0.49: read only what Bifrost needs (state cache, wanted entities, registry events, nightly sync, traffic card).

Status → what Bifrost reads from Home Assistant:
- Active and Suggested (setting "Read suggested signals live", default on) → live through ``subscribe_entities``.
- Entities the configuration names (people's devices and calendars, the house map, alarm, hot water, Bluetooth
  trackers and their distance sensors, weather) and a few small domains (person, sun, zone, weather, calendar,
  vacuum, lawn_mower) → live, because parts of Bifrost read them whatever their status.
- New → one snapshot (``GET /api/states/<id>``) when it is found, then nothing.
- Off and Unclear → nothing. Their last snapshot stays for the Setup list.
- Disabled in HA (``disabled_by``) → never read.
"""

from __future__ import annotations

import inspect
import json
import logging
import re
import threading
import time
from datetime import UTC, datetime, timedelta

from .categories import STATUS_INCLUDED, STATUS_SUGGESTED
from .ha_client import HAError
from .statecache import StateCache, WantSet
from .svc_const import REGISTRY_WAIT_S
from .traffichist import TrafficHistory

LOG = logging.getLogger(__name__)

SMALL_DOMAINS = ("person", "sun", "zone", "weather", "calendar", "vacuum", "lawn_mower")
SNAP_ATTRS = ("friendly_name", "device_class", "unit_of_measurement", "source_type", "state_class")
EID_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]{1,200}$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
SINGLE_READS_MAX = 300  # one scan reads at most this many single states (the rest at the next sync)
REF_OBJS = (("weather_cfg", "all"), ("settings", "hotwater"), ("model", "alarm_cfg"), ("model", "blefresh_cfg"), ("pets", "marks"))
REF_KINDS = ("person", "map", "layout", "door_role", "proof")
REF_VALUES = ("household_calendars", "shared_access")
REG_PARTS = {"device_registry_updated": "devices", "area_registry_updated": "areas", "floor_registry_updated": "floors"}
TRAFFIC_DEFAULTS = {"read_suggested": True, "full_sync_time": "03:30"}
SWEEP_DAYS = 7  # 0.50: one full read per week finds entities that exist only in the states (YAML without unique_id)


def _own(eid: str) -> bool:
    return eid.startswith(("sensor.bifrost_", "binary_sensor.bifrost_"))


def _walk_ids(obj: object, out: set[str], depth: int = 0) -> None:
    """Every string in a stored object that looks like an entity id (people, map, settings …)."""
    if depth > 12:
        return
    if isinstance(obj, str):
        if EID_RE.match(obj):
            out.add(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and EID_RE.match(k):
                out.add(k)
            _walk_ids(v, out, depth + 1)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _walk_ids(v, out, depth + 1)


def _compact(st: dict) -> dict:
    a = st.get("attributes") or {}
    keep = {k: a[k] for k in SNAP_ATTRS if a.get(k) not in (None, "")}
    if isinstance(a.get("entity_id"), list):  # a group: the house map marks light groups
        keep["entity_id"] = [str(x)[:120] for x in a["entity_id"][:50]]
    return {"s": str(st.get("state"))[:255] if st.get("state") is not None else None, "a": keep, "lc": st.get("last_changed")}


def _expand(eid: str, c: dict) -> dict:
    return {"entity_id": eid, "state": c.get("s"), "attributes": dict(c.get("a") or {}), "last_changed": c.get("lc"), "last_updated": c.get("lc")}


class TrafficMixin:
    """Mixed into BifrostService."""

    def _traffic_init(self) -> None:
        self.cache = StateCache()
        self.want = WantSet(self._wanted_ids)
        self._reg: dict | None = None
        self._reg_pending: list[tuple[str, dict]] = []
        self._reg_lock = threading.Lock()
        self._scan_lock = threading.RLock()
        self._single_reads = 0
        self._full_reads = 0
        self._registry_updates = 0
        self._leftovers: tuple[float, list] = (0.0, [])
        raw = self.store.get_obj("entities", "snap") or {}
        self._snap_states: dict[str, dict] = {k: _expand(k, v) for k, v in (raw.get("s") or {}).items() if isinstance(v, dict)}
        self._last_sync: datetime | None = None
        self._sweep_ok = False  # 0.50: only the nightly sync may do the weekly full read
        self.thist = TrafficHistory(self.store.get_obj("traffic", "hist"))
        self._thist_saved = time.monotonic()
        try:
            v = self.store.get_value("last_full_sync")
            self._last_sync = datetime.fromisoformat(v) if v else None
        except ValueError:
            self._last_sync = None

    # --- settings -----------------------------------------------------------------------------
    def traffic_cfg(self) -> dict:
        cfg = {**TRAFFIC_DEFAULTS, **(self.store.get_obj("settings", "traffic") or {})}
        cfg["read_suggested"] = bool(cfg.get("read_suggested", True))
        if not TIME_RE.match(str(cfg.get("full_sync_time") or "")):
            cfg["full_sync_time"] = TRAFFIC_DEFAULTS["full_sync_time"]
        return cfg

    def set_traffic(self, body: object) -> dict:
        if not isinstance(body, dict) or not body:
            raise ValueError("body must be an object")
        cfg = self.traffic_cfg()
        for k in body:
            if k not in TRAFFIC_DEFAULTS:
                raise ValueError(f"unknown setting {str(k)[:40]}")
        if "read_suggested" in body:
            if not isinstance(body["read_suggested"], bool):
                raise ValueError("read_suggested must be true or false")
            cfg["read_suggested"] = body["read_suggested"]
        if "full_sync_time" in body:
            v = body["full_sync_time"]
            if not isinstance(v, str) or not TIME_RE.match(v):
                raise ValueError("full_sync_time must be HH:MM")
            cfg["full_sync_time"] = v
        self.store.put_obj("settings", "traffic", cfg)
        self.want.touch()
        return self.traffic_view()

    # --- which entities the stream reads ------------------------------------------------------
    def _stream_mode(self) -> bool:
        """The real client reads only the wanted entities; test doubles without it use the old full reads."""
        fn = getattr(self.client, "stream_state_changes", None)
        if fn is None or not hasattr(self.client, "get_state"):
            return False
        try:
            return "want" in inspect.signature(fn).parameters
        except (TypeError, ValueError):
            return False

    def _referenced_ids(self) -> set[str]:
        """Entities the configuration names – read whatever their status (people, map, alarm, hot water …)."""
        out: set[str] = set()
        for kind in REF_KINDS:
            for obj in self.store.list_objs(kind):
                _walk_ids(obj, out)
        for kind, oid in REF_OBJS:
            _walk_ids(self.store.get_obj(kind, oid), out)
        for key in REF_VALUES:
            try:
                _walk_ids(json.loads(self.store.get_value(key) or "null"), out)
            except ValueError:
                continue
        return out

    def _wanted_parts(self) -> dict[str, set[str]]:
        with self._lock:
            ents = dict(self.snap.entities)
            trackers = dict(self._ble_trackers)
        rs = self.traffic_cfg()["read_suggested"]
        ok = {k for k, e in ents.items() if not e.info.disabled}
        active = {k for k in ok if ents[k].status == STATUS_INCLUDED}
        suggested = {k for k in ok if ents[k].status == STATUS_SUGGESTED} if rs else set()
        ref = self._referenced_ids() | {k for k in ok if k.split(".", 1)[0] in SMALL_DOMAINS}
        ref |= {k for k in ok if k.startswith("sensor.") and k.endswith("_ble_transmitter")}  # 0.50: phone as iBeacon
        if (self._hw_cfg or {}).get("out"):
            ref |= set(self._bath_sensors())  # 0.32: showers – bathroom humidity, also when it is no signal
        ref &= ok
        for tr in list(active | suggested | ref):
            sib = trackers.get(tr) or {}
            ref.update(x for x in (sib.get("distance") or []) + (sib.get("rssi") or []) if x in ok)
        ref -= active | suggested
        return {"active": active, "suggested": suggested, "referenced": ref}

    def _wanted_ids(self) -> set[str]:
        p = self._wanted_parts()
        return p["active"] | p["suggested"] | p["referenced"]

    # --- states: cache + last snapshot ----------------------------------------------------------
    def _cache_live(self) -> bool:
        return self.cache.ready and bool(self.stream.get("connected"))

    def _wait_cache(self, seconds: float) -> bool:
        """At start: give the stream a moment for its first full answer, so evaluate() need not read all states."""
        end = time.monotonic() + seconds
        while time.monotonic() < end and not self._stop.is_set():
            if self._cache_live():
                return True
            self._stop.wait(0.2)
        return self._cache_live()

    def _all_states(self) -> dict[str, dict]:
        """Last snapshot of every known entity, overlaid by the live cache (no read from HA)."""
        states = dict(self._snap_states)
        states.update(self.cache.all())
        return states

    def _save_snapshot(self, states: dict[str, dict] | None = None) -> None:
        """Keep a small copy of every known state (name, class, unit …) – the next start needs no full read."""
        if states is not None:
            self._snap_states = {k: _expand(k, _compact(v)) for k, v in states.items()}
        for k, v in self.cache.all().items():
            self._snap_states[k] = _expand(k, _compact(v))
        self.store.put_obj("entities", "snap", {"at": datetime.now(UTC).isoformat(), "s": {k: _compact(v) for k, v in self._snap_states.items()}})

    def _read_one(self, eid: str) -> dict | None:
        self._single_reads += 1
        try:
            return self.client.get_state(eid)
        except HAError:
            return None

    def _scan_states(self, reg: dict) -> dict[str, dict]:
        """The states a scan classifies with. Old clients: all states. Live mode: snapshot + cache + single reads."""
        if not self._stream_mode():
            return {s["entity_id"]: s for s in self.client.get_states()}
        reg_ids = {e["entity_id"] for e in reg.get("entities") or [] if e.get("entity_id")}
        if not self._snap_states:
            # the first start with 0.49: no snapshot yet – read every state once to know every entity
            LOG.info("No snapshot of the entities yet – reading all states once")
            self._full_reads += 1
            self._mark_sweep()
            return {s["entity_id"]: s for s in self.client.get_states()}
        states = self._all_states()
        prev = {e["entity_id"] for e in (self._reg or {}).get("entities") or [] if e.get("entity_id")}
        if reg_ids and prev:  # entities gone from the registry leave the snapshot (state-only entities stay)
            states = {k: v for k, v in states.items() if k in reg_ids or k not in prev}
        if self._sweep_ok and self.sweep_due():
            states = self._sweep(states, reg_ids)
        off = {e["entity_id"] for e in reg.get("entities") or [] if e.get("disabled_by")}
        missing = sorted(k for k in reg_ids - set(states) - off if not _own(k))
        for eid in missing[:SINGLE_READS_MAX]:
            st = self._read_one(eid)
            if st:
                states[eid] = st
        return states

    # --- 0.50: weekly read for entities without a registry entry ------------------------------
    def _last_sweep(self) -> datetime | None:
        try:
            v = self.store.get_value("last_states_sweep")
            return datetime.fromisoformat(v) if v else None
        except ValueError:
            return None

    def _mark_sweep(self, now: datetime | None = None) -> None:
        self.store.set_value("last_states_sweep", (now or datetime.now(UTC)).isoformat())

    def sweep_due(self, now: datetime | None = None) -> bool:
        last = self._last_sweep()
        return last is None or (now or datetime.now(UTC)) - last >= timedelta(days=SWEEP_DAYS)

    def _sweep(self, states: dict[str, dict], reg_ids: set[str]) -> dict[str, dict]:
        """Read every state once: add entities that have no registry entry (shown as New), drop the gone ones."""
        try:
            full = {s["entity_id"]: s for s in self.client.get_states() if isinstance(s, dict) and s.get("entity_id")}
        except HAError as err:
            LOG.warning("Weekly read of all states failed: %s", err)
            return states
        self._full_reads += 1
        self._mark_sweep()
        out = {k: v for k, v in states.items() if k in reg_ids or k in full}
        added = 0
        for k, v in full.items():
            if k not in out and k not in reg_ids and not _own(k) and EID_RE.match(k):
                out[k] = v
                added += 1
        self._sweep_added = added
        LOG.info("Weekly read of all states: %d entities without a registry entry added", added)
        return out

    # --- 0.50: traffic over a week ---------------------------------------------------------------
    def note_traffic(self, eid: str) -> None:
        self.thist.note(eid)

    def traffic_tick(self) -> None:
        """Close finished hours (with the bytes of the meter) and save the week once an hour."""
        meter = getattr(self.client, "meter", None)
        total = sum(v[1] for v in meter.total.values()) if meter is not None else None
        self.thist.roll(total_bytes=total)
        if time.monotonic() - self._thist_saved >= 3600:
            self._thist_saved = time.monotonic()
            self.store.put_obj("traffic", "hist", self.thist.data())

    # --- registry events -------------------------------------------------------------------------
    def registry_event(self, event_type: str, data: dict | None = None) -> None:
        """0.49: HA changed one registry entry – update only that entry after REGISTRY_WAIT_S of quiet."""
        if not self._stream_mode() or self._reg is None:
            return self.registry_changed(event_type)
        with self._reg_lock:
            self._reg_pending.append((event_type, data if isinstance(data, dict) else {}))
        old = self._registry_timer
        if old is not None:
            old.cancel()
        t = threading.Timer(REGISTRY_WAIT_S, self._apply_registry_safe)
        t.daemon = True
        self._registry_timer = t
        t.start()
        return None

    def _apply_registry_safe(self) -> None:
        try:
            self.apply_registry_events()
        except Exception:  # noqa: BLE001 – the nightly sync repairs what is missed here
            LOG.exception("Registry update failed")

    def apply_registry_events(self) -> int:
        """Apply the waiting registry events: changed entries only, one snapshot per new entity."""
        with self._reg_lock:
            batch, self._reg_pending = self._reg_pending, []
        if not batch:
            return 0
        with self._scan_lock:
            reg = {k: list(v) for k, v in (self._reg or {}).items()}
            parts = sorted({REG_PARTS[et] for et, _ in batch if et in REG_PARTS})
            changed: set[str] = set()
            removed: set[str] = set()
            for et, d in batch:
                if et != "entity_registry_updated":
                    continue
                eid, old = d.get("entity_id"), d.get("old_entity_id")
                if not isinstance(eid, str) or not EID_RE.match(eid):
                    continue
                if d.get("action") == "remove":
                    removed.add(eid)
                    changed.discard(eid)
                else:
                    changed.add(eid)
                    removed.discard(eid)
                if isinstance(old, str) and EID_RE.match(old):
                    removed.add(old)
            if parts:
                reg.update(self.client.registry_parts(tuple(parts)))
            ents = {e["entity_id"]: e for e in reg.get("entities") or [] if e.get("entity_id")}
            if changed:
                for eid, entry in self.client.entity_entries(sorted(changed)).items():
                    if isinstance(entry, dict) and entry.get("entity_id") == eid:
                        ents[eid] = entry
                    else:
                        ents.pop(eid, None)
            for eid in removed:
                ents.pop(eid, None)
                self._snap_states.pop(eid, None)
            reg["entities"] = list(ents.values())
            states = self._all_states()
            for eid in sorted(changed):
                entry = ents.get(eid)
                if entry is None or entry.get("disabled_by") or eid in states or _own(eid):
                    continue  # disabled in HA: never read; known: no new read
                st = self._read_one(eid)
                if st:
                    states[eid] = st
            for eid in removed:
                states.pop(eid, None)
            self._reg = reg
            self._registry_updates += 1
            self._classify(reg, states)
            self._save_snapshot(states)
        self.want.touch()
        return len(batch)

    # --- nightly sync -------------------------------------------------------------------------
    def _next_sync(self, now: datetime | None = None) -> datetime:
        now = (now or datetime.now(UTC)).astimezone()
        hh, mm = (int(x) for x in self.traffic_cfg()["full_sync_time"].split(":"))
        last = (self._last_sync or now).astimezone()
        nxt = last.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if nxt <= last:
            nxt += timedelta(days=1)
        return nxt

    def sync_due(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(UTC)
        return self._last_sync is None or now >= self._next_sync(now)

    def _mark_synced(self, now: datetime | None = None) -> None:
        self._last_sync = now or datetime.now(UTC)
        self.store.set_value("last_full_sync", self._last_sync.isoformat())

    # --- reads that are left -------------------------------------------------------------------
    def leftovers_cached(self) -> list:
        """Old Bifrost entities in HA (Setup card). It needs all states, so it is read at most once an hour."""
        at, val = self._leftovers
        if time.monotonic() - at > 3600 or not at:
            val = self.out.leftovers()
            self._leftovers = (time.monotonic(), val)
        return val

    def state_of(self, eid: str) -> dict:
        """One entity for the detail pop-up: cache, snapshot, else one single read."""
        st = self.cache.get(eid) or self._snap_states.get(eid) or self._states.get(eid)
        if st:
            return st
        if self._stream_mode():
            return self._read_one(eid) or {}
        return next((x for x in self._safe_states() if x.get("entity_id") == eid), {})

    # --- view ----------------------------------------------------------------------------------
    def traffic_view(self) -> dict:
        cfg = self.traffic_cfg()
        parts = self._wanted_parts()
        meter = getattr(self.client, "meter", None)
        pm = meter.per_minute() if meter is not None else {}
        with self._lock:
            n_known = len(self.snap.entities)
            n_disabled = sum(1 for e in self.snap.entities.values() if e.info.disabled)
        return {
            "mode": "live" if self._stream_mode() else "full",
            "known": n_known,
            "disabled": n_disabled,
            "read": {k: len(v) for k, v in parts.items()},
            "read_total": sum(len(v) for v in parts.values()),
            "subscribed": len(self.want.current),
            "cached": len(self.cache),
            "per_minute": pm,
            "events_per_min": round(sum(v.get("frames", 0) for k, v in pm.items() if k == "stream"), 1),
            "kb_per_min": round(sum(v.get("kb", 0) for v in pm.values()), 1),
            "single_reads": self._single_reads,
            "full_reads": self._full_reads,
            "registry_updates": self._registry_updates,
            "last_full_sync": self._last_sync.isoformat() if self._last_sync else None,
            "next_full_sync": self._next_sync().isoformat(),
            "last_sweep": (ls.isoformat() if (ls := self._last_sweep()) else None),  # 0.50: weekly full read
            "sweep_added": getattr(self, "_sweep_added", None),
            "week": self.thist.view(),  # 0.50: events and kB per hour, chatty sensors, sudden rise
            **cfg,
        }
