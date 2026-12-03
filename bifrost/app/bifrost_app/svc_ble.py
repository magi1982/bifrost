"""Bluetooth nearby, the bridge, everyday life and calibration – service side (split out of service.py, 0.26)."""

from __future__ import annotations

import logging
import re
import threading
from datetime import UTC, datetime, timedelta

from . import bridge as _bridge
from . import everyday as _everyday
from . import house as _house
from .ha_client import HAError
from .housemap import clean as _clean_map
from .svc_const import POS_FAST_S, POS_S

LOG = logging.getLogger(__name__.rsplit(".", 1)[0] + ".service")


class BleMixin:
    """Mixed into BifrostService; uses its attributes."""

    # --- Bluetooth nearby (0.11c) ------------------------------------------------------------
    def _maps(self) -> dict[str, dict]:
        out = {}
        for floor, areas in self._floor_areas().items():
            stored = self.store.get_obj("map", _house.floor_key(floor))
            if stored:
                out[floor] = _clean_map(stored, areas)
        return out

    def _levels(self) -> dict[str, int | None]:
        """0.32: floor → HA level (for the height of each floor in the 3D house)."""
        with self._lock:
            return {f.get("floor") or "": f.get("level") for f in self.floors.values()}

    def _anchor_rules(self, states: dict) -> tuple[set[str], set[str]]:
        """0.32: motion sensors a running robot triggers are no anchor; sensors pets reach are weak anchors."""
        running = any(e.startswith("vacuum.") and (s or {}).get("state") == "cleaning" for e, s in states.items())
        skip = {x for v in (self.brain.noise_mask or {}).values() for x in v} if running else set()
        weak = set()
        if getattr(self.settings, "pets", "none") not in ("none", "", None):
            weak = {e for e in states if e.startswith("binary_sensor.") and e not in self.settings.pet_free}
        return skip, weak

    def _person_of(self) -> dict[str, str]:
        return {eid: p.name for p in self.brain.people.all() for eid in p.sources}

    def _ble_tick(self, states: dict) -> None:
        if not self.ble.settings.get("on", True) or (self.ble.status.get("bridge") or {}).get("state") != _bridge.OK:  # 0.25: no bridge, no Bluetooth
            self._ble_rows = []
            # 0.26.2: without the bridge a zone must not stay "on" with its last value – switch the zones off once
            for z in getattr(self, "_ble_zones", None) or []:
                if z.get("on") and self.options.get("publish_entities", True):
                    self.out.set_state(
                        f"binary_sensor.bifrost_zone_{z['slug']}",
                        "off",
                        {"attribution": "Bifrost", "friendly_name": f"Bifrost zone {z['name']}", "device_class": "occupancy", "people": [], "floor": z.get("floor"), "reason": "no_bridge"},
                    )
            self._ble_zones = []
            return
        for name in self.ble.health_tick():  # 0.50: a gateway silent for more than 30 minutes – one push per gap
            de = f"Gateway {name} hört seit über 30 Minuten nichts mehr. Prüfe Strom und WLAN."
            en = f"Gateway {name} has heard nothing for more than 30 minutes. Check power and Wi-Fi."
            self.send_notification(de if self.language == "de" else en, topic="gateways")
        maps = self._maps()
        with self._lock:
            cands = list(self.scanners)
        skip, weak = self._anchor_rules(states)
        rows = self.ble.positions(maps, cands, states, self._person_of(), levels=self._levels(), skip=skip, weak=weak)
        self._ble_rows = rows
        irk_trackers = {i["entity_id"] for i in self.ble.irk_addresses(states).values()}
        people = [p for p in self.brain.people.all() if irk_trackers & set(p.sources)]  # only people with an IRK phone get a location
        res = self.ble.evaluate(rows, maps, people)
        self._ble_zones = res["zones"]
        common = {"attribution": "Bifrost"}
        for z in res["zones"] if self.options.get("publish_entities", True) else []:
            self.out.set_state(
                f"binary_sensor.bifrost_zone_{z['slug']}",
                "on" if z["on"] else "off",
                {**common, "friendly_name": f"Bifrost zone {z['name']}", "device_class": "occupancy", "people": z["people"], "floor": z["floor"]},
            )
        for name, loc in res["people"].items() if self.options.get("publish_entities", True) else []:
            self.out.set_state(f"sensor.bifrost_{loc['slug']}_location", loc["where"], {**common, "friendly_name": f"Bifrost {name} location", "icon": "mdi:map-marker-account", "floor": loc["floor"]})
        self.ble.persist(keep={v["id"][4:] for m in maps.values() for v in m.get("devices", []) if v["id"].startswith("ble:")})

    def _bridge_state(self) -> str | None:
        """For the hints in Overview and Setup: the bridge state while Bluetooth is on, else None."""
        if not self.options.get("bluetooth", True) or not self.ble.settings.get("on", True):
            return None
        return (self.ble.status.get("bridge") or {}).get("state")

    def bridge_check(self) -> dict:
        """0.25: ask the Bifrost Bridge for its version. Bluetooth runs only while the answer is "ok"."""
        try:
            st = _bridge.from_info(self.client.bridge_info())
        except HAError as err:
            st = _bridge.from_error(str(err))
        except Exception as err:  # noqa: BLE001 – HA not reachable: say so, try again later
            st = _bridge.from_error(type(err).__name__)
        st["checked"] = datetime.now(UTC).isoformat(timespec="seconds")
        self.ble.status["bridge"] = st
        if st["state"] != _bridge.OK:
            self.ble.status.update(connected=False)
        return st

    def bridge_recheck(self, _body: object = None) -> dict:
        """The "Check again" button: check now and wake the Bluetooth loop."""
        st = self.bridge_check()
        self._bridge_kick.set()
        return st

    def _ble_pos_loop(self) -> None:
        """Positions every POS_S seconds (the decision runs only every update_interval) – small steps for the map."""
        while not self._stop.wait(POS_FAST_S if self.ble.settings.get("calm") == "fast" else POS_S):
            if not self.ble.settings.get("on", True) or not self.ble.status.get("connected"):
                continue
            try:
                with self._lock:
                    cands = list(self.scanners)
                skip, weak = self._anchor_rules(self._states)
                self._ble_rows = self.ble.positions(self._maps(), cands, self._states, self._person_of(), levels=self._levels(), skip=skip, weak=weak)
                self._ble_moves(self._ble_rows, datetime.now(UTC))
                self.ble.status["pos_error"] = None
            except Exception as err:  # noqa: BLE001 – Bluetooth is a bonus, never stop the loop
                text = f"{type(err).__name__}: {err}"[:120]
                if self.ble.status.get("pos_error") != text:  # 0.25.1: visible and logged once, not hidden in debug
                    LOG.warning("Bluetooth positions failed: %s", text, exc_info=True)
                self.ble.status["pos_error"] = text

    def _ble_moves(self, rows: list[dict], now: datetime) -> None:
        """0.24: what a Bluetooth device moving inside means while everybody is away (see blemoves.py)."""
        with self._lock:
            away = bool(self.snap.decision) and self.snap.decision.state in ("away", "leaving")
        motion = [t for t, _s in self.windows.motion]
        mode = self.ble.settings.get("moves", "normal")
        for ev in self.moves.update(rows, now, away, motion, mode):
            r = ev["row"]
            entry = {"kind": ev["kind"], "name": r.get("person") or r.get("label"), "from": ev["from"], "to": ev["to"], "ts": now.isoformat(timespec="seconds")}
            self.ble_move_log = [entry, *self.ble_move_log][:20]
            self.ble.move_log = self.ble_move_log
            LOG.info("Bluetooth move while away: %s", entry)
            if ev["kind"] == "known":
                self._ble_home_until[entry["name"]] = now + timedelta(minutes=10)
                household = any(p.name == r.get("person") and p.kind == "household" for p in self.brain.people.all())
                if household and entry["name"] not in self.moves.pushed_away:
                    self.moves.pushed_away.add(entry["name"])
                    de = f"{entry['name']}: Handy oder Uhr bewegt sich im Haus ({ev['from']} → {ev['to']}), obwohl alle weg sind."
                    en = f"{entry['name']}: a phone or watch moves inside ({ev['from']} → {ev['to']}) although everyone is away."
                    self.send_notification(de if self.language == "de" else en, topic="bluetooth")
            elif ev["kind"] == "unknown":
                de = f"Unbekanntes Bluetooth-Gerät bewegt sich im Haus ({ev['from']} → {ev['to']}), obwohl alle weg sind."
                en = f"Unknown Bluetooth device moves inside ({ev['from']} → {ev['to']}) although everyone is away."
                self.send_notification(de if self.language == "de" else en, topic="bluetooth")
        self.settings.ble_home = tuple(n for n, until in self._ble_home_until.items() if until > now)
        # a device that stayed on one spot for 24 h: ask once whether it is fixed (recommend hiding it on the map)
        for a in sorted(self.ble.moved):  # 0.25.4: a placed device measured far from its spot for an hour
            r = next((x for x in rows if x["address"] == a), {})
            self.brain.inbox.ask("ble_moved", a, {"address": a, "detail": r.get("label"), "count": r.get("placed_err")}, now)
        self.ble.moved.clear()
        for r in self.moves.still_devices(rows, now):
            self.brain.inbox.ask("ble_fixed", r["address"], {"address": r["address"], "detail": r.get("label"), "count": 24}, now)

    def _ble_connected(self) -> None:
        self.ble.status.update(connected=True, error=None, since=datetime.now(UTC).isoformat(timespec="seconds"))

    def start_ble(self) -> None:
        """0.27.4: the bridge link (svc_bridge.py) runs the stream; here only the positions."""
        if self.options.get("bluetooth", True) and hasattr(self.client, "stream_bridge"):
            threading.Thread(target=self._ble_pos_loop, name="bifrost-ble-pos", daemon=True).start()

    # --- everyday life (0.14) ---------------------------------------------------------------
    def _area_of(self) -> dict[str, str | None]:
        with self._lock:
            return {eid: e.info.area for eid, e in self.snap.entities.items()}

    def everyday_view(self) -> dict:
        model = self.store.get_obj("model", "everyday") or {"patterns": [], "durations": {}, "days": 0, "updated": None}
        user = self.store.get_obj("model", "everyday_user") or {}
        now = datetime.now(UTC)
        midnight = now.astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
        today = self.store.events_since(midnight, limit=20000)
        brk = _everyday.breaks(model, today, getattr(self, "_states", {}), self._area_of(), now)
        pats = [{**p, "name": (user.get(p["id"]) or {}).get("name"), "hidden": bool((user.get(p["id"]) or {}).get("hidden"))} for p in model.get("patterns", [])]
        return {"updated": model.get("updated"), "days": model.get("days", 0), "min_days": 14, "patterns": pats, "breaks": brk, "names": self._names(), "entities": self.pattern_entities()}

    def set_everyday(self, body: object) -> dict:
        if not isinstance(body, dict) or not isinstance(body.get("id"), str) or not re.fullmatch(r"ed_[0-9a-f]{10}", body["id"]):
            raise ValueError("invalid pattern id")
        user = self.store.get_obj("model", "everyday_user") or {}
        cur = dict(user.get(body["id"]) or {})
        if "name" in body:
            name = body["name"]
            if name is not None and (not isinstance(name, str) or len(name.strip()) > 60):
                raise ValueError("name: at most 60 characters")
            cur["name"] = (name or "").strip() or None
        if "hidden" in body:
            if not isinstance(body["hidden"], bool):
                raise ValueError("hidden: true/false")
            cur["hidden"] = body["hidden"]
        user[body["id"]] = cur
        if len(user) > 500:
            raise ValueError("too many entries")
        self.store.put_obj("model", "everyday_user", user)
        return {"id": body["id"], **cur}

    def bluetooth_minimap(self) -> dict:
        """0.32: Setup → Bluetooth – where a new gateway helps most."""
        with self._lock:
            cands = list(self.scanners)
        return self.ble.minimap(self._maps(), self._levels(), cands)

    def bluetooth_view(self) -> dict:
        with self._lock:
            cands = list(self.scanners)
        return self.ble.view(self._ble_rows, self.ble.scanner_positions(self._maps(), cands), candidates=cands)

    def why_view(self, person: str) -> dict:
        """0.51 (Part H): "Why here?" for one located person – display only, changes nothing."""
        if not isinstance(person, str) or not person or len(person) > 80:
            raise ValueError("invalid person")
        for r in self._ble_rows or []:
            if r.get("person") == person and r.get("whyhere"):
                return r["whyhere"]
        raise KeyError(person)

    def set_ble_reference(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        return self.ble.set_reference(body)

    def ble_night(self, body: object) -> dict:
        """0.50: answer a night spot proposal (Yes / No) or forget a spot."""
        return self.ble.night_answer(body)

    def set_bluetooth(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        return self.ble.set_settings(body)

    def calib_view(self) -> dict:
        return self.ble.cal_view(self._maps(), getattr(self, "_states", {}))

    def calib_start(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        if not self.ble.status.get("connected"):
            raise ValueError("Bluetooth needs the Bifrost Bridge")
        return self.ble.cal_start(body, self._maps(), getattr(self, "_states", {}))

    def calib_delete(self, body: object) -> dict:
        return self.ble.cal_delete(body.get("index") if isinstance(body, dict) else None)
