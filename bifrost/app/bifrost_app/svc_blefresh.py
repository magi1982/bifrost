"""Bluetooth trackers by last seen – service side (split out of service.py, 0.26)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from . import blefresh as _blefresh
from .categories import STATUS_INCLUDED
from .engine import parse_time

LOG = logging.getLogger(__name__.rsplit(".", 1)[0] + ".service")


class BleFreshMixin:
    """Mixed into BifrostService; uses its attributes (store, brain, snap, ble …)."""

    # --- Bluetooth trackers by last seen (0.26) ---------------------------------------------------
    def _ble_cfg(self) -> dict[str, dict]:
        return self.store.get_obj("model", "blefresh_cfg") or {}

    def _bridge_seen(self, eid: str, attrs: dict) -> tuple[datetime, str] | None:
        """Last advertisement of this tracker's device in the Bifrost Bridge stream (beacon id or resolved IRK)."""
        bid = _blefresh.beacon_id(attrs)
        addr = str(attrs.get("current_address") or "").upper()  # 0.31: Private BLE Device – the phone's current address
        tr = self.ble.tracker
        best = None
        for d in list(tr.devices.values()):
            if d.irk != eid and not (addr and d.address == addr) and not (bid and d.beacon == bid):
                continue
            if best is None or d.last > best.last:
                best = d
        if best is None:
            return None
        src = max(best.seen, key=best.seen.get) if best.seen else ""
        name = (tr.sources.get(src) or {}).get("name") or src
        return datetime.fromtimestamp(best.last, UTC), str(name)[:80]

    def _ble_fresh(self, states: dict[str, dict], now: datetime) -> tuple[dict[str, dict], set[str]]:
        """Replace the state of Bluetooth trackers by what "last seen" says; returns (states, foreign trackers)."""
        if not self._ble_trackers:
            return states, set()
        cfg, owners = self._ble_cfg(), self._person_of()
        out, foreign = dict(states), set()
        inc = self._included()
        for eid, sib in self._ble_trackers.items():
            st = states.get(eid)
            if st is None:
                continue
            c = cfg.get(eid) or {}
            timeout = int(c.get("timeout", _blefresh.DEFAULT_TIMEOUT))
            self.fresh.observe(eid, states, sib, self._bridge_seen(eid, st.get("attributes") or {}), now, timeout)
            v = self.fresh.verdict(eid, now, timeout, c.get("mark", "auto"), assigned=eid in owners)
            self._fresh_rows[eid] = v
            if v["state"] == _blefresh.FOREIGN:
                foreign.add(eid)
                continue
            new = _blefresh.presence_state(v)
            if new is None:
                continue
            if new != (st.get("state") or ""):
                attrs = {**(st.get("attributes") or {}), "bifrost_freshness": v["state"]}
                out[eid] = {**st, "state": new, "last_changed": v["last_seen"] or st.get("last_changed"), "attributes": attrs}
            prev = self._fresh_prev.get(eid)
            self._fresh_prev[eid] = new
            if prev is not None and prev != new and eid in inc:
                ts = parse_time(v["last_seen"], now) if new == "not_home" and v["last_seen"] else now
                kind = "home" if new == "home" else "away"
                ent = inc[eid]
                self.store.add_event(ts, eid, ent.info.name or eid, ent.category or "", ent.role or "", new, kind=kind)
                try:
                    self.brain.on_edge({"ts": ts, "entity_id": eid, "kind": kind, "state": new})
                except Exception:  # noqa: BLE001 – recognition must never break the decision
                    LOG.exception("Brain could not process a Bluetooth freshness change")
        if self._fresh_saved is None or now - self._fresh_saved >= timedelta(minutes=15):
            self._fresh_saved = now
            self.store.put_obj("model", "blefresh", self.fresh.dump())
        return out, foreign

    def ble_trackers_view(self) -> dict:
        """Setup: every Bluetooth tracker with last seen, distance, gateway, class and its setting."""
        cfg, owners = self._ble_cfg(), self._person_of()
        with self._lock:
            ents = dict(self.snap.entities)
        rows = []
        for eid in sorted(self._ble_trackers):
            v = self._fresh_rows.get(eid) or {}
            e = ents.get(eid)
            c = cfg.get(eid) or {}
            rows.append(
                {
                    "entity_id": eid,
                    "name": (e.info.name if e else "") or eid,
                    "included": bool(e and e.status == STATUS_INCLUDED),
                    "owner": owners.get(eid),
                    "state": v.get("state", "unknown"),
                    "why": v.get("why"),
                    "class": v.get("class", "unclear"),
                    "class_why": v.get("class_why"),
                    "ago_s": v.get("ago_s"),
                    "distance": v.get("distance"),
                    "source": v.get("source", ""),
                    "timeout": int(c.get("timeout", _blefresh.DEFAULT_TIMEOUT)),
                    "mark": c.get("mark", "auto"),
                    "ha_state": (self._states.get(eid) or {}).get("state"),
                }
            )
        return {"trackers": rows, "default_timeout": _blefresh.DEFAULT_TIMEOUT, "min": _blefresh.MIN_TIMEOUT, "max": _blefresh.MAX_TIMEOUT}

    def set_ble_tracker(self, body: object) -> dict:
        eid, change = _blefresh.validate_setting(body)
        if eid not in self._ble_trackers:
            raise ValueError("unknown Bluetooth tracker")
        cfg = self._ble_cfg()
        cfg[eid] = {**(cfg.get(eid) or {}), **change}
        self.store.put_obj("model", "blefresh_cfg", cfg)
        return {"entity_id": eid, **cfg[eid]}
