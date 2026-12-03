"""Bluetooth hub (0.11c): ties the tracker to the house map, people, calibration and the published entities."""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from datetime import datetime, timedelta

from . import bluetooth as bt
from . import gridloc as gl
from . import gwhealth as gwh
from . import nightanchor as na
from . import reference as ref
from . import whyhere
from .bleicons import group_of
from .housemap import open_pairs, room_at

LOG = logging.getLogger(__name__)
HOUSE_KINDS = ("tv", "sensor", "pc", "audio", "device")
LOSS_KEYS = ("ceiling", "wall", "inner", "pairs")  # 0.50: damping per wall and per floor pair
MOVING_KINDS = ("phone", "watch", "tag", "wearable", "band", "tablet")  # 0.35: devices people carry

SILENT_S = 600  # a gateway quiet for 10 minutes is reported as silent


def _slug(name: str) -> str:
    import unicodedata

    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return (re.sub(r"[^a-z0-9]+", "_", s).strip("_") or "x")[:40]


def _mac_int(mac: str) -> int | None:
    try:
        return int(mac.replace(":", "").replace("-", ""), 16)
    except ValueError:
        return None


MAC_STEPS = 2  # Bluetooth MAC = Wi-Fi MAC + 2 on ESP32 Shellys; +0 and +1 also occur
MAC_RANK = {2: 0, 0: 1, 1: 2}  # 0.25.2: when two devices are in reach, +2 wins, then +0, then +1


def _mac_gap(source: str, macs: list[str]) -> int | None:
    s = _mac_int(source)
    if s is None:
        return None
    gaps = [s - v for v in (_mac_int(m) for m in macs) if v is not None and 0 <= s - v <= MAC_STEPS]
    return min(gaps, key=MAC_RANK.__getitem__) if gaps else None


def mac_match(source: str, macs: list[str]) -> bool:
    """A receiver's Bluetooth address is its Wi-Fi MAC or up to two above (Shelly: +2)."""
    return _mac_gap(source, macs) is not None


def match_source(source: str, candidates: list[dict], device_ids: dict[str, str] | None = None) -> dict | None:
    """0.25.2: the HA device of a Bluetooth receiver – by the device ID HA gives, else by the closest MAC."""
    did = (device_ids or {}).get(source)
    if did:
        hit = next((c for c in candidates if c.get("id") == f"dev:{did}"), None)
        if hit:
            return hit
    best, gap = None, None
    for c in candidates:
        g = _mac_gap(source, c.get("macs") or [])
        if g is not None and (gap is None or MAC_RANK[g] < MAC_RANK[gap]):
            best, gap = c, g
    return best


class BleHub:
    def __init__(self, store) -> None:  # noqa: ANN001
        self.store = store
        self.tracker = bt.Tracker()
        self.cal = bt.Calibration(self.tracker)
        self.zones = bt.Hysteresis(20, 60)
        self.smooth = bt.Smoother()
        self.cands: list[dict] = []  # 0.25.2: the last HA gateway candidates, for names where no list is passed
        self.rooms = bt.RoomKeeper()
        self.ha_names: dict[str, str] = {}  # address → name from HA's device registry
        self.ha_areas: dict[str, str] = {}  # 0.25.4: address → HA area of that device
        self.refs = ref.References(self._load("ble_refs", {}))  # 0.25.4: fixed devices as a reference
        self._ref_cache: dict = {"t": 0.0, "placed": {}, "living": [], "prints": {}, "outliers": {}, "weak": [], "drift": []}
        self.moved: set[str] = set()  # 0.25.4: placed devices that look moved – the service asks once
        self.rooms_seen: dict[str, set[str]] = {}  # 0.35: device key → rooms it was seen in (at most 3)
        self._off_key: tuple | None = None
        self._offsets: dict[str, float] = {}
        self.status = {"connected": False, "error": None, "since": None, "bridge": {"state": "unknown"}}
        self._lock = threading.Lock()
        self.hidden: set[str] = set(self._load("ble_hidden", []))
        # 0.51: HA devices that were ever matched to a real Bluetooth scanner – they stay gateways after a restart
        self.gw_known: set[str] = {str(x) for x in (self._load("gw_known", []) or []) if isinstance(x, str)}
        self.settings = {"on": True, "hide_house": False, "calm": "normal", **self._load("ble_settings", {})}
        self.samples: list[dict] = self._load("calib_samples", [])
        self.cal_device: str | None = self.store.get_value("calib_device")
        self.loc = gl.Locator()  # 0.32: locating as a probability map
        self.loc.tx.off = {k: float(v) for k, v in (self._load("ble_txoff", {}) or {}).items() if isinstance(v, (int, float))}
        # 0.37: the weak points from motion sensors stay after a restart; the learned damping comes from all points
        for a in (self._load("ble_anchors", []) or [])[-200:]:
            if isinstance(a, dict) and isinstance(a.get("vec"), dict) and a.get("floor") is not None:
                self.loc.anchor_samples.append(a)
        self._anchors_saved = len(self.loc.anchor_samples)
        self._loss: dict | None = self._load("ble_loss", None) or None
        self.night = na.NightWatch(self._load("ble_night", {}))  # 0.50: night anchor
        self.beacons: dict[str, dict] = {}  # 0.50: phones that send an iBeacon (Companion app)
        self._heard_beacons: set[str] = set()
        self._loss_key: tuple | None = None
        self._eval: dict = {"key": None, "res": None}
        self._mini: dict = {"key": None, "res": None}
        self._tx_learned = 0.0
        self._restore_fixed()
        self._saved = 0.0
        self.health = gwh.GatewayHealth(self._load("gw_health", {}))  # 0.50: 7 days per gateway, pairs at one place

    # --- storage ---------------------------------------------------------------------
    def _load(self, key: str, default):  # noqa: ANN001, ANN202
        try:
            v = json.loads(self.store.get_value(key) or "null")
        except ValueError:
            v = None
        return default if v is None else v

    def _save(self, key: str, value) -> None:  # noqa: ANN001
        self.store.set_value(key, json.dumps(value))

    def _restore_fixed(self) -> None:
        for addr, r in (self._load("ble_fixed", {}) or {}).items():
            if not bt.ADDR.match(addr):
                continue
            d = bt.Device(addr, float(r.get("last", 0)))
            d.first = float(r.get("first", d.last))
            d.label, d.kind, d.guess, d.name = r.get("label", "Bluetooth"), r.get("kind", "device"), bool(r.get("guess", True)), bt.clean_name(r.get("name", ""))
            d.beacon = r.get("beacon") if isinstance(r.get("beacon"), str) else None
            d.icon = r.get("icon") if r.get("icon") in bt.bleicons.ICONS else "bt"
            d.brand = bt.clean_name(r.get("brand")) or None
            if d.label == "Find My" or d.rotating:
                continue  # saved by older versions although the address changes – not worth keeping
            self.tracker.devices[addr] = d

    def persist(self, now: float | None = None, keep: set[str] | None = None) -> None:
        now = time.time() if now is None else now
        if now - self._saved < 300:
            return
        self._saved = now
        self.tracker.prune(now, keep=(keep or set()) | self.hidden)
        fixed = {
            d.address: {
                "label": d.label,
                "kind": d.kind,
                "guess": d.guess,
                "name": d.name,
                "first": round(d.first),
                "last": round(d.last),
                "icon": d.icon,
                **({"beacon": d.beacon} if d.beacon else {}),
                **({"brand": d.brand} if d.brand else {}),
            }
            for d in list(self.tracker.devices.values())
            if not d.rotating
        }
        self._save("ble_fixed", fixed)
        self._save("ble_refs", self.refs.to_json())
        self._save("gw_health", self.health.data())

    def health_tick(self, now: float | None = None) -> list[str]:
        """0.50: one step of gateway health. Returns the names of gateways silent for more than 30 minutes (once per gap)."""
        now = time.time() if now is None else now
        with self.tracker._lock:
            sources = {k: dict(v) for k, v in self.tracker.sources.items()}
            devices = list(self.tracker.devices.values())
        self.health.pair_tick(devices, now)
        return [sources[s].get("name") or s for s in self.health.tick(sources, now)]

    # --- settings ------------------------------------------------------------------------
    def set_settings(self, body: dict) -> dict:
        if "on" in body:
            if not isinstance(body["on"], bool):
                raise ValueError("on: true/false")
            self.settings["on"] = body["on"]
        if "hide_house" in body:
            if not isinstance(body["hide_house"], bool):
                raise ValueError("hide_house: true/false")
            self.settings["hide_house"] = body["hide_house"]
        if "calm" in body:
            if body["calm"] not in bt.CALM:
                raise ValueError("calm: calm, normal or fast")
            self.settings["calm"] = body["calm"]
        if "method" in body:  # 0.32
            if body["method"] not in gl.METHODS:
                raise ValueError("method: auto, classic or grid")
            self.settings["method"] = body["method"]
        if "build" in body:  # 0.48: the house type is gone – damping is learned; an old client is not refused
            self.settings.pop("build", None)
        for key, lo, hi in (("cell", 0.5, 2.0), ("garden", 0.0, 40.0)):
            if key in body:
                v = body[key]
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
                    raise ValueError(f"{key}: {lo} … {hi}")
                self.settings[key] = round(float(v), 2)
        if "moves" in body:
            if body["moves"] not in ("off", "info", "normal"):
                raise ValueError("moves: off, info or normal")
            self.settings["moves"] = body["moves"]
        if "address" in body:
            addr = str(body.get("address") or "").upper()
            if not bt.ADDR.match(addr) or not isinstance(body.get("hidden"), bool):
                raise ValueError("expected {address, hidden}")
            (self.hidden.add if body["hidden"] else self.hidden.discard)(addr)
            self._save("ble_hidden", sorted(self.hidden))
        self._save("ble_settings", self.settings)
        return {"settings": self.settings, "hidden": len(self.hidden)}

    # --- mapping scanners and phones ------------------------------------------------------
    def scanner_positions(self, maps: dict[str, dict], candidates: list[dict]) -> dict[str, dict]:
        """source address → {floor, x, y, id} for every placed scanner."""
        out = {}
        owner = self.owners(candidates)
        for floor, m in maps.items():
            for dev in m.get("devices", []):
                if dev.get("kind") != "scanner":
                    continue
                pos = {"floor": floor, "x": dev["x"], "y": dev["y"], "id": dev["id"]}
                if dev["id"].startswith("ble:"):
                    out[dev["id"][4:]] = pos
                    continue
                for s, c in owner.items():
                    if c["id"] == dev["id"]:
                        out.setdefault(s, pos)  # a receiver placed under its own ble: ID keeps that place
        return out

    def owners(self, candidates: list[dict]) -> dict[str, dict]:
        """0.25.2: receiver source → its HA device (only receivers that match one)."""
        ids = getattr(self.tracker, "gateway_devices", {})
        out = {}
        for s in list(self.tracker.sources):
            c = match_source(s, candidates, ids)
            if c:
                out[s] = c
        return out

    def gateway_ids(self, candidates: list[dict]) -> set[str]:
        """0.51 (maintainer: "Awtrix is just a Bluetooth device"): the HA devices that really are gateways.

        A gateway is a device that HA lists as a Bluetooth scanner (the bridge's scanner list) or a source that
        forwarded adverts. A device that only has a Bluetooth connection in HA is a Bluetooth device, not a gateway.
        Devices matched once are remembered, so a gateway that is offline after a restart stays a gateway."""
        ids = getattr(self.tracker, "gateway_devices", {})
        srcs = set(self.tracker.sources) | set(getattr(self.tracker, "gateways", []) or [])
        found = set()
        for s in srcs:
            c = match_source(s, candidates, ids)
            if c:
                found.add(c["id"])
        if found - self.gw_known:
            self.gw_known |= found
            self._save("gw_known", sorted(self.gw_known)[:500])
        return found | (self.gw_known & {c.get("id") for c in candidates})

    def has_gw_data(self) -> bool:
        """0.51: Bifrost knows which devices are gateways – the bridge sent its scanner list or adverts came in."""
        return bool(self.tracker.sources or getattr(self.tracker, "gateways", None) or self.gw_known)

    def labels(self, candidates: list[dict]) -> dict[str, dict]:
        """0.25.2: name and area per receiver – the HA device name and area, else the name the receiver reports."""
        self.cands = candidates
        owner = self.owners(candidates)
        out = {}
        for s, v in list(self.tracker.sources.items()):
            c = owner.get(s)
            out[s] = {"name": c["name"], "area": c.get("area"), "ha": True} if c else {"name": v.get("name") or s, "area": None, "ha": False}
        return out

    def set_ha_names(self, devices: list[dict], areas: dict[str, str] | None = None) -> int:
        """Names (and 0.25.4: areas) of Bluetooth devices that HA knows (device registry, connection bluetooth/mac)."""
        names, where = {}, {}
        for d in devices:
            name = bt.clean_name(d.get("name_by_user") or d.get("name") or "")
            area = (areas or {}).get(d.get("area_id") or "")
            for c in d.get("connections") or []:
                if isinstance(c, (list, tuple)) and len(c) == 2 and c[0] in ("bluetooth", "mac"):
                    addr = str(c[1]).upper()
                    if bt.ADDR.match(addr):
                        if name:
                            names[addr] = name
                        if area:
                            where[addr] = str(area)[:64]
        self.ha_names, self.ha_areas = names, where
        return len(names)

    def offsets(self, scanners: dict[str, dict], extra: list[dict] | None = None, weak: list[dict] | None = None) -> dict[str, float]:
        """Gateway dB corrections from the calibration points (recomputed only when points or gateways change).
        0.25.4: living points of placed devices count like manual points; room fingerprints (weak) only fill gaps."""
        extra, weak = extra or [], weak or []
        key = (len(self.samples), len(extra), len(weak), self._ref_cache.get("t"), tuple(sorted((s, p["floor"], p["x"], p["y"]) for s, p in scanners.items())))
        if key != self._off_key:
            strong = bt.gateway_offsets(self.samples + extra, scanners)
            fill = bt.gateway_offsets(self.samples + extra + weak, scanners) if weak else {}
            self._off_key, self._offsets = key, {**{s: v for s, v in fill.items() if s not in strong}, **strong}
        return self._offsets

    # --- 0.25.4: references --------------------------------------------------------------------
    @staticmethod
    def placed_devices(maps: dict[str, dict]) -> dict[str, dict]:
        """Fixed Bluetooth devices placed on a map (kind ble): address → spot."""
        out = {}
        for floor, m in maps.items():
            for v in m.get("devices", []):
                if v.get("kind") == "ble" and str(v.get("id", "")).startswith("ble:"):
                    out[v["id"][4:]] = {"floor": floor, "x": v["x"], "y": v["y"]}
        return out

    def references(self, maps: dict[str, dict], now: float) -> dict:
        """Living points, room fingerprints, outliers and drift – recomputed every 15 min."""
        c = self._ref_cache
        placed = self.placed_devices(maps)
        sig = (tuple(sorted((k, v["floor"], v["x"], v["y"]) for k, v in placed.items())), tuple(sorted(maps)))
        if now - c["t"] < 900 and c.get("sig") == sig:
            return c
        fixed = {a for a, d in list(self.tracker.devices.items()) if not d.rotating}
        prints, outliers = self.refs.rooms(self.ha_areas, fixed, now)
        c.update(
            t=now,
            sig=sig,
            placed=placed,
            living=self.refs.living_points(placed, now),
            prints=prints,
            outliers=outliers,
            weak=ref.References.pseudo_points(prints, maps),
            drift=self.refs.drift(prints, self.ha_areas, fixed, now),
        )
        return c

    def set_reference(self, body: dict) -> dict:
        addr = str(body.get("address") or "").upper()
        if not bt.ADDR.match(addr) or not isinstance(body.get("on"), bool):
            raise ValueError("address and on (true/false) needed")
        self.refs.set_use(addr, body["on"])
        self._ref_cache["t"] = 0.0
        self._save("ble_refs", self.refs.to_json())
        return {"address": addr, "on": body["on"]}

    @staticmethod
    def irk_addresses(states: dict[str, dict]) -> dict[str, dict]:
        """Current address of each phone resolved by HA's Private BLE Device (tracker attribute current_address)."""
        out = {}
        for eid, st in states.items():
            if not eid.startswith("device_tracker."):
                continue
            a = st.get("attributes") or {}
            addr = str(a.get("current_address") or "").upper()
            if bt.ADDR.match(addr):
                out[addr] = {"entity_id": eid, "name": str(a.get("friendly_name") or eid)}
        return out

    # --- positions --------------------------------------------------------------------------
    # --- 0.32: probability map ----------------------------------------------------------------
    @staticmethod
    def anchors(maps: dict[str, dict], states: dict[str, dict], now: float, skip: set[str] | None = None, weak: set[str] | None = None) -> list[dict]:
        """Motion sensors that fire right now (on, or changed in the last 20 s) – placed ones with their coverage."""
        out = []
        for floor, m in maps.items():
            for dev in m.get("devices", []):
                eid = dev.get("id", "")
                if not eid.startswith("binary_sensor.") or eid in (skip or set()):
                    continue
                st = states.get(eid) or {}
                if (st.get("attributes") or {}).get("device_class") not in ("motion", "occupancy", "presence"):
                    continue
                try:
                    age = now - datetime.fromisoformat(str(st.get("last_changed"))).timestamp()
                except ValueError:
                    age = 1e9
                if st.get("state") == "on" or age <= 20:
                    a = {
                        "id": f"{floor}|{eid}",
                        "floor": floor,
                        "name": (st.get("attributes") or {}).get("friendly_name") or eid,
                        **{k: dev[k] for k in ("x", "y", "mount", "range", "dir", "angle") if k in dev},
                    }
                    if eid in (weak or set()):
                        a.pop("mount", None)  # pets reach it: counts like an unplaced sensor (weaker)
                    out.append(a)
        return out

    def method(self, grid: gl.Grid | None, samples: list[dict], scanners: dict[str, dict], offsets: dict[str, float]) -> str:
        m = self.settings.get("method", "auto")
        if grid is None or m == "classic":
            return "classic"
        if m == "grid":
            return "grid"
        key = (self.loc.sig, len(samples))
        if self._eval["key"] != key:
            self._eval = {"key": key, "res": gl.evaluate(grid, samples, scanners, lambda v, sc, o: bt.locate(v, sc, o, offsets))}
        return "grid" if gl.better(self._eval["res"]) else "classic"

    def _txoff(self, key: str) -> float:
        """0.50: a Companion app beacon says its power at 1 m – a start value until the offset is learned."""
        comp = self.beacons.get(key)
        if key not in self.loc.tx.off and comp and comp.get("measured") is not None:
            return max(-15.0, min(15.0, comp["measured"] - gl.A0))
        return self.loc.tx.get(key)

    def _loc_settings(self) -> dict:
        return {**self.settings, "loss": {k: v for k, v in (self._loss or {}).items() if k in LOSS_KEYS} or None}

    def _learn_loss(self, grid: gl.Grid, samples: list[dict]) -> None:
        """0.37 (maintainer): learn the wall and ceiling damping when a calibration point (or a motion point) is added."""
        pts = samples + list(self.loc.anchor_samples)
        key = (len(samples), len(self.loc.anchor_samples) // 10, tuple(sorted(grid.gw)))
        if key == self._loss_key:
            return
        self._loss_key = key
        if len(self.loc.anchor_samples) != self._anchors_saved:  # keep the motion points over a restart
            self._anchors_saved = len(self.loc.anchor_samples)
            self._save("ble_anchors", list(self.loc.anchor_samples))
        try:
            res = gl.fit_loss(grid, pts)
        except Exception:  # noqa: BLE001 – the fixed values stay
            LOG.exception("Learning the damping failed")
            return
        if res != self._loss:
            self._loss = res
            self._save("ble_loss", res)

    def locating_view(self) -> dict:
        """0.32: method in use, the comparison over the calibration points, a dominant gateway, learned transmit offsets."""
        g = self.loc.grid
        lbl = self.labels(self.cands or [])
        return {
            "method": self.settings.get("method", "auto"),
            "used": getattr(self, "_used", "classic"),
            "cell": self.settings.get("cell", gl.CELL_M),
            "garden": self.settings.get("garden", gl.GARDEN_M),
            "cells": len(g.cf) if g else 0,
            "eval": self._eval.get("res"),
            "dominant": [{**x, "name": lbl.get(x["id"], {}).get("name", x["id"])} for x in self.loc.dominant()],
            "tx": [{"key": k[-12:], "db": v, "n": self.loc.tx.n.get(k, 0)} for k, v in sorted(self.loc.tx.off.items(), key=lambda kv: -abs(kv[1]))[:12]],
            "anchor_points": len(self.loc.anchor_samples),
            "loss": {**gl.LOSS_START, **{k: v for k, v in (self._loss or {}).items() if k in LOSS_KEYS}},  # 0.50: + inner, pairs
            "loss_learned": self._loss,  # 0.37: learned damping (None = fixed values)
            "anchors": [
                {"floor": a["floor"], "x": a["x"], "y": a["y"], "scanners": len(a.get("vec") or {}), **({"src": "night"} if a.get("src") == "night" else {})}
                for a in list(self.loc.anchor_samples)[-200:]
            ],
            "night": self.night.view(),  # 0.50: night anchor proposals and spots
            "phone_beacons": [{"key": k, "name": v["name"], "on": v["on"], "heard": k in self._heard_beacons, "measured": v["measured"]} for k, v in sorted(self.beacons.items())][:12],
        }

    def night_answer(self, body: object) -> dict:
        """0.50: "Yes" / "No" to a night spot proposal, or "forget" a confirmed spot."""
        if not isinstance(body, dict):
            raise ValueError("body must be an object")
        key, answer = str(body.get("key") or ""), body.get("answer")
        if not na.KEY_RE.match(key) or answer not in ("yes", "no", "forget"):
            raise ValueError("key or answer not valid")
        ok = self.night.forget(key) if answer == "forget" else self.night.answer(key, answer == "yes")
        if not ok:
            raise ValueError("no such night spot")
        self._save("ble_night", self.night.saved())
        return self.night.view()

    def _night_tick(self, maps: dict[str, dict], now: float) -> None:
        """0.50: after the night, judge it once; confirmed spots give one calibration point each."""
        if na.in_night(datetime.fromtimestamp(now).hour) or not self.night._looks:
            return

        def centre(floor: str, room: str):  # noqa: ANN202
            return ref.room_centre(maps[floor].get("rooms", []), room) if floor in maps else None

        pts = self.night.morning(centre)
        for p in pts:
            self.loc.anchor_samples.append({**p, "t": now})
        self._save("ble_night", self.night.saved())

    def minimap(self, maps: dict[str, dict], levels: dict[str, int | None], candidates: list[dict]) -> dict:
        """0.32: uncertainty per cell and the top 3 places for one more gateway (cached until the map changes)."""
        scanners = self.scanner_positions(maps, candidates)
        grid = self.loc.ensure(maps, levels, scanners, self._loc_settings(), self.offsets(scanners))
        if grid is None:
            return {"cells": {}, "top": [], "now": None}
        if self._mini["key"] != self.loc.sig:
            self._mini = {"key": self.loc.sig, "res": gl.uncertainty(grid)}
        return self._mini["res"]

    def positions(
        self,
        maps: dict[str, dict],
        candidates: list[dict],
        states: dict[str, dict],
        person_of: dict[str, str],
        now: float | None = None,
        levels: dict[str, int | None] | None = None,
        skip: set[str] | None = None,
        weak: set[str] | None = None,
    ) -> list[dict]:
        """Every present device with label, kind and – when gateways are placed – position, floor and room."""
        now = time.time() if now is None else now
        scanners = self.scanner_positions(maps, candidates)
        rc = self.references(maps, now)  # 0.25.4: living points, room fingerprints, outliers
        self.beacons = na.companion_beacons(states)  # 0.50: phones that send an iBeacon
        self._heard_beacons = set()
        self._night_tick(maps, now)
        offsets = self.offsets(scanners, rc["living"], rc["weak"])
        samples_all = self.samples + rc["living"]
        irk = self.irk_addresses(states)
        lbl = self.labels(candidates)
        gw_floors = {p.get("floor") for p in scanners.values()}
        rows = []
        done: set[str] = set()
        todo = []
        # newest first: when an address changed (IRK phone, iBeacon) only the current one is shown and located
        for d in sorted(self.tracker.present(now), key=lambda x: -x.last):
            info = irk.get(d.address)
            key = info["entity_id"] if info else f"beacon:{d.beacon}" if d.beacon else d.address  # calm across address changes
            if key in done:
                continue
            done.add(key)
            todo.append((d, info, key, self.tracker.vector(d, now), self.tracker.fresh(d, now)))
        # 0.32: the probability map for the devices that matter (phones, watches, tags, people) – all in one step
        grid = self.loc.ensure(maps, levels or {}, scanners, self._loc_settings(), offsets) if self.settings.get("method", "auto") != "classic" else None
        if grid is not None:
            self._learn_loss(grid, samples_all)
        use = self.method(grid, samples_all + list(self.loc.anchor_samples), scanners, offsets) if grid is not None else "classic"
        gres: dict[str, dict] = {}
        self._used = use
        if use == "grid":
            live_gw = {s for s, v in self.tracker.sources.items() if now - (v.get("last") or 0) <= bt.STALE_S}
            items = []
            for d, info, key, vec, fresh in todo:
                if vec and (info or d.beacon or person_of.get(key) or (not d.rotating and d.kind in ("phone", "watch", "tag", "wearable"))):
                    live = {s: r for s, r in vec.items() if s in fresh}
                    self.loc.tx.feed(key, live, now)
                    items.append({"key": key, "vec": live or vec, "live": live_gw, "txoff": self._txoff(key), "rssi": max(vec.values())})
            items = sorted(items, key=lambda i: -i["rssi"])[:16]
            gres = self.loc.step(items, self.anchors(maps, states, now, skip, weak), now)
            for res in gres.values():  # names instead of addresses for "why here?"
                w = res.get("why") or {}
                w["missed_ids"] = list(w.get("missed", []))  # 0.51: addresses only for "Details"
                for h in w.get("heard", []):
                    h["name"] = lbl.get(h["id"], {}).get("name", h["id"])
                w["missed"] = [lbl.get(s, {}).get("name", s) for s in w.get("missed", [])]
            if now - self._tx_learned > 600:
                self._tx_learned = now
                self.loc.tx.learn()
                self._save("ble_txoff", self.loc.tx.off)
        for d, info, key, vec, fresh in todo:
            if not d.rotating:
                self.refs.feed(d.address, {s: r for s, r in vec.items() if s in fresh}, now)
            live = {s: r for s, r in vec.items() if s in fresh}
            best = max((live or vec).items(), key=lambda kv: kv[1]) if vec else (None, None)
            cur = self.smooth.state.get(key, {}).get("floor")
            heard = cur is None or any(scanners.get(s, {}).get("floor") == cur for s, r in vec.items() if r > bt.MIN_RSSI + 5)
            own = [p for p in samples_all if p.get("addr") != d.address]  # a placed device never locates itself by its own point
            raw0 = gres.get(key) or (bt.locate(vec, scanners, own, offsets, fresh) if vec else None)
            pos = self.smooth.update(key, raw0, now, self.settings.get("calm", "normal"), heard)
            comp = self.beacons.get(key)  # 0.50: a phone that sends an iBeacon via the Companion app
            if comp:
                self._heard_beacons.add(key)
            person = person_of.get(info["entity_id"]) if info else (person_of.get(key) or person_of.get(comp["tracker"])) if comp else None
            room, why = None, None
            if pos and pos["floor"] in maps:
                fm = maps[pos["floor"]]
                raw = room_at(fm, pos["x"], pos["y"])
                if raw is None:
                    raw = next((r["area"] for r in fm.get("rooms", []) if r.get("outside") and bt.in_rects(r["rects"], pos["x"], pos["y"])), None)
                depth = max((bt.rect_depth(r["rects"], pos["x"], pos["y"]) for r in fm.get("rooms", []) if r["area"] == raw), default=0.0)
                room, why = self.rooms.update(key, raw, depth, now, open_pairs(fm))
            extra = self._reference_row(d, pos, room, maps, rc, now)
            if extra.get("shown"):
                pos, room = extra.pop("shown")
            house = not d.rotating and d.kind in HOUSE_KINDS and now - d.first > 12 * 3600
            if room:  # 0.35: rooms this device was seen in (a device in two or more rooms moves through the house)
                seen_in = self.rooms_seen.setdefault(key, set())
                if len(seen_in) < 3:
                    seen_in.add(room)
            ha = self.ha_names.get(d.address) or (comp["name"] if comp else None)
            if person and live and pos:  # 0.50: night anchor – the looks of a person's phone at night
                lt = datetime.fromtimestamp(now)
                self.night.feed(key, person, live, pos.get("floor"), room, lt.hour, (lt + timedelta(hours=24 - na.NIGHT[0])).toordinal(), now)
            # 0.37 (maintainer): the strongest gateway is close but not on the map – locating cannot use it
            near_up = lbl.get(best[0], {}).get("name", best[0]) if best[0] and best[0] not in scanners and (best[1] or -200) > -68 else None
            rows.append(
                {
                    "near_unplaced": near_up,
                    "address": d.address,
                    "key": key,
                    "short": d.address[-5:],
                    "label": info["name"] if info else ha or d.label,
                    "kind": "phone" if (info or comp) else d.kind,
                    "companion": bool(comp),
                    "guess": False if (info or ha) else d.guess,
                    "beacon": bool(d.beacon),
                    # map symbol and names: a phone known by its IRK is a phone unless its adverts say more
                    "icon": d.icon if (d.icon not in ("bt", "brand") or not (info or comp)) else "iphone" if info else "android",
                    "brand": d.brand,
                    # a short model: from the advertised name, or a sure type label without one ("AirPods")
                    "model": bt.model_name(d.name, d.brand) or (d.label if not d.name and not d.guess and len(d.label) <= 12 else None),
                    "full": (info["name"] if info else ha or d.name or d.label)[:40],
                    "ha": bool(ha),
                    "fixed": not d.rotating,
                    "irk": bool(info),
                    "person": person,
                    "house": house,
                    # 0.35: only devices that move through the house are drawn on the maps without being placed
                    "moving": bool(info or person or d.beacon or d.kind in MOVING_KINDS or len(self.rooms_seen.get(key, ())) > 1),
                    "hidden": d.address in self.hidden or (house and self.settings.get("hide_house")),
                    "best": lbl.get(best[0], {}).get("name", best[0]) if best[0] else None,
                    "rssi": round(best[1]) if best[1] is not None else None,
                    "scanners": len(vec),
                    # every gateway that hears this device right now, strongest first
                    "seen": [{"name": lbl.get(s, {}).get("name", s), "rssi": round(r)} for s, r in sorted(vec.items(), key=lambda kv: -kv[1])],
                    "pos": pos,
                    "room": room,
                    "room_why": why,
                    "zone": (raw0 or {}).get("zone") if (raw0 or {}).get("method") == "grid" else None,  # 0.32: garden side
                    "ago": round(now - d.last),
                    **extra,
                }
            )
            if person:  # 0.51 (Part H): "Why here?" for each located person – display only
                rows[-1]["whyhere"] = whyhere.explain(rows[-1], list(maps), gw_floors)
        rows.sort(key=lambda r: (not r["irk"], r["hidden"], -(r["rssi"] or -100)))
        return rows

    def _reference_row(self, d: bt.Device, pos: dict | None, room: str | None, maps: dict[str, dict], rc: dict, now: float) -> dict:
        """0.25.4: HA room, placed spot, reference state and checks for one device row."""
        a = d.address
        ha_area = self.ha_areas.get(a)
        st = self.refs.status(a, now, not d.rotating)
        out: dict = {"ha_area": ha_area, "measured_room": room, "room_src": "measured", "ref": {"state": "outlier" if a in rc["outliers"] else st, "use": a not in self.refs.off}}
        if a in rc["outliers"]:
            out["ref"]["db"] = rc["outliers"][a]["db"]
        spot = rc["placed"].get(a)
        if spot and not d.rotating and spot["floor"] in maps:
            if pos and pos.get("floor") == spot["floor"]:
                dist = round(((pos["x"] - spot["x"]) ** 2 + (pos["y"] - spot["y"]) ** 2) ** 0.5, 1)
                out["placed_err"] = dist
                if self.refs.placed_error(a, dist, now):
                    self.moved.add(a)
            shown = {**(pos or {}), "floor": spot["floor"], "x": spot["x"], "y": spot["y"], "err": 0.3, "method": "placed"}
            out.update(room_src="placed", shown=(shown, room_at(maps[spot["floor"]], spot["x"], spot["y"]) or room))
            return out
        if ha_area and not d.rotating:
            floor = next((f for f, m in maps.items() if any(r.get("area") == ha_area for r in m.get("rooms", []))), None)
            if floor:
                out["room_src"] = "ha"
                out["mismatch"] = self.refs.room_mismatch(a, room, ha_area, now)
                if room != ha_area:
                    c = ref.room_centre(maps[floor].get("rooms", []), ha_area)
                    shown = {**(pos or {"err": 2.0}), "floor": floor, "x": round(c[0], 2), "y": round(c[1], 2), "method": "ha_room"} if c else pos
                    out["shown"] = (shown, ha_area)
                return out
        if d.rotating or not ha_area:
            vec = self.refs.vec(a, now, 1) or (self.tracker.vector(d, now) if hasattr(d, "rssi") else {})
            out["room_print"] = ref.References.nearest_room(vec, rc["prints"])
        return out

    def check(self, rows: list[dict]) -> dict:
        """0.25.4: per floor – fixed HA devices measured in their HA room, and the median error of placed devices."""
        out: dict[str, dict] = {}
        for r in rows:
            f = (r.get("pos") or {}).get("floor")
            if not f:
                continue
            c = out.setdefault(f, {"right": 0, "total": 0, "errs": []})
            if r.get("room_src") == "ha" and r.get("measured_room"):
                c["total"] += 1
                c["right"] += r["measured_room"] == r.get("ha_area")
            if r.get("placed_err") is not None:
                c["errs"].append(r["placed_err"])
        return {f: {"right": c["right"], "total": c["total"], "placed": len(c["errs"]), "placed_err": round(sorted(c["errs"])[len(c["errs"]) // 2], 1) if c["errs"] else None} for f, c in out.items()}

    # --- zones and person locations ------------------------------------------------------------
    def evaluate(self, rows: list[dict], maps: dict[str, dict], people: list, now: float | None = None) -> dict:
        """Zone occupancy (with hysteresis) and where each person with an IRK phone is."""
        now = time.time() if now is None else now
        bound = [r for r in rows if r["person"] and r["pos"]]
        zones = []
        for floor, m in maps.items():
            for z in m.get("zones", []):
                inside = [r for r in bound if r["pos"]["floor"] == floor and bt.in_rects(z["rects"], r["pos"]["x"], r["pos"]["y"])]
                key = f"{floor}|{z['name']}"
                on = self.zones.update(key, bool(inside), now)
                zones.append({"name": z["name"], "slug": _slug(z["name"]), "floor": floor, "on": on, "people": sorted({r["person"] for r in inside}) if on else []})
        # 0.26.2: two zones with the same name on two floors must not share one entity – the second one gets the floor
        seen: dict[str, int] = {}
        for z in zones:
            seen[z["slug"]] = seen.get(z["slug"], 0) + 1
        for z in zones:
            if seen[z["slug"]] > 1:
                z["slug"] = f"{z['slug']}_{_slug(str(z['floor']))}"
        locs = {}
        for p in people:
            mine = [r for r in rows if r["person"] == p.name and r["pos"]]
            where = (mine[0]["room"] or mine[0]["pos"]["floor"]) if mine else "unknown"
            locs[p.name] = {"slug": _slug(p.name), "where": where, "floor": mine[0]["pos"]["floor"] if mine else None}
        return {"zones": zones, "people": locs}

    def shift_samples(self, floor: str, dx: float, dy: float) -> int:
        """The map of a floor grew to the left/top: its calibration points move along (others stay)."""
        n = 0
        for s in self.samples:
            if s.get("floor") == floor:
                s["x"], s["y"] = round(s["x"] + dx, 2), round(s["y"] + dy, 2)
                n += 1
        if n:
            self._save("calib_samples", self.samples)
        return n

    def import_samples(self, samples: list, floors: set[str]) -> int:
        """Calibration points from a house export (validated; replaces the current ones)."""
        good = []
        for s in samples[:400]:
            if not isinstance(s, dict) or s.get("floor") not in floors:
                continue
            x, y, vec = s.get("x"), s.get("y"), s.get("vec")
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 80 for v in (x, y)) or not isinstance(vec, dict) or not vec:
                continue
            if not all(isinstance(k, str) and len(k) <= 40 and isinstance(r, (int, float)) and not isinstance(r, bool) and -120 <= r <= 0 for k, r in vec.items()) or len(vec) > 64:
                continue
            quality = s.get("quality") if s.get("quality") in ("good", "ok", "weak") else "ok"
            vec_up = {k.upper(): float(r) for k, r in vec.items()}
            good.append({"floor": s["floor"], "x": float(x), "y": float(y), "vec": vec_up, "quality": quality, "scanners": len(vec), "at": str(s.get("at") or "")[:40]})
        if good:
            self.samples = good
            self._save("calib_samples", self.samples)
        return len(good)

    # --- calibration ------------------------------------------------------------------------------
    def cal_start(self, body: dict, maps: dict[str, dict], states: dict[str, dict]) -> dict:
        dev, floor = str(body.get("device") or ""), body.get("floor")
        if floor not in maps:
            raise ValueError("unknown floor")
        x, y = body.get("x"), body.get("y")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (x, y)):
            raise ValueError("x and y must be numbers")
        m = maps[floor]
        if not (0 <= x <= m.get("w", 80) and 0 <= y <= m.get("h", 80)):
            raise ValueError("point outside the floor")
        addr = self.resolve(dev, states)
        if not addr:
            raise ValueError("device not heard right now")
        self.cal_device = dev
        self.store.set_value("calib_device", dev)
        return self.cal.start(addr, floor, round(float(x), 1), round(float(y), 1))

    def resolve(self, dev: str, states: dict[str, dict]) -> str | None:
        """A calibration device: an IRK tracker (its current address) or a fixed address."""
        if dev.startswith("device_tracker."):
            for addr, info in self.irk_addresses(states).items():
                if info["entity_id"] == dev:
                    return addr
            return None
        dev = dev.upper()
        return dev if bt.ADDR.match(dev) and dev in self.tracker.devices else None

    def cal_poll(self, placed: set[str] | None = None) -> dict:
        """0.36.4: with `placed`, the live list shows only Bluetooth proxies placed on a map (one row per proxy)."""
        s = self.cal.status()
        done = self.cal.finish()
        if done:
            if done["vec"]:
                self.samples.append(done)
                del self.samples[: max(0, len(self.samples) - bt.MAX_SAMPLES)]
                self._save("calib_samples", self.samples)
            s = {"running": False, "last": done}
        names = {src: v["name"] for src, v in self.labels(self.cands).items()}
        if s.get("live"):
            live: dict[str, float] = {}
            for k, v in s["live"].items():
                if placed is not None and k not in placed:
                    continue  # not a placed proxy (a phone relay, an unplaced receiver …) – it cannot help calibrate
                n = names.get(k, k)
                live[n] = max(v, live.get(n, -999.0))
            s["live"] = live
        if placed is not None and isinstance(s.get("last"), dict):
            s["last"] = {**s["last"], "scanners": sum(1 for k in s["last"].get("vec", {}) if k in placed)}
        return s

    @staticmethod
    def _placed_count(sample: dict, placed: set[str]) -> int:
        """0.36.4: proxies of a sample that are placed on a map – the others cannot help calibrate."""
        return sum(1 for k in sample.get("vec", {}) if k in placed) if placed else sample["scanners"]

    def cal_delete(self, index: object) -> dict:
        if index == "all":
            self.samples = []
        elif isinstance(index, int) and not isinstance(index, bool) and 0 <= index < len(self.samples):
            self.samples.pop(index)
        else:
            raise ValueError("index or 'all'")
        self._save("calib_samples", self.samples)
        return {"samples": len(self.samples)}

    def cal_view(self, maps: dict[str, dict], states: dict[str, dict]) -> dict:
        placed = set(self.scanner_positions(maps, self.cands))
        status = self.cal_poll(placed)  # first: a finished measurement becomes a sample before the list is built
        irk = self.irk_addresses(states)
        devices = [{"id": i["entity_id"], "name": i["name"], "irk": True} for i in irk.values()]
        devices += [{"id": d.address, "name": f"{d.label} ({d.address[-5:]})", "irk": False} for d in self.tracker.present() if not d.rotating][:40]
        return {
            "devices": devices,
            "device": self.cal_device,
            "points": {f: bt.proposals(m) for f, m in maps.items()},
            "samples": [{"i": i, "floor": s["floor"], "x": s["x"], "y": s["y"], "quality": s["quality"], "scanners": self._placed_count(s, placed)} for i, s in enumerate(self.samples)],
            "accuracy": bt.accuracy(self.samples),
            "status": status,
        }

    NO_BLE = re.compile(r"^(SH[A-Z0-9]{2,}-|SHSW|SHPLG|SHDM|SHIX|SHEM|SHHT|SHWT|SHDW|SHBTN|SHMOS|SHGS|SBBT|SBDW|SBHT|SBMO)|\b(gen ?1|shelly ?1(pm|l)?|shelly ?2\.5|dimmer ?2|plug ?s|h&t|blu)\b", re.I)

    def missing(self, candidates: list[dict]) -> list[dict]:
        """Devices that could be gateways but send nothing – with the likely reason."""
        out = []
        heard = {id(c) for c in self.owners(candidates).values()}
        for c in candidates:
            if id(c) in heard or c.get("listen") is False:
                continue  # 0.51: a device that only has a Bluetooth connection (a display, a watch) is no gateway
            text = f"{c.get('model') or ''} {c.get('name') or ''}"
            esphome = "esp" in (c.get("manufacturer") or "").lower() or "esphome" in text.lower()
            gen2 = re.search(r"\b(plus|pro|mini|gen ?[2-9]|S[0-9][A-Z]{2})", text, re.I)  # Plus/Pro/Mini/Gen2+ all have Bluetooth
            reason = "esphome" if esphome else "no_ble" if self.NO_BLE.search(text) and not gen2 else "enable"
            out.append({"name": c.get("name"), "model": c.get("model") or "", "area": c.get("area"), "reason": reason})
        return sorted(out, key=lambda x: (x["reason"] != "enable", x["name"] or ""))

    def view(self, rows: list[dict], scanners: dict[str, dict], now: float | None = None, candidates: list[dict] | None = None) -> dict:
        now = time.time() if now is None else now
        hide_house = bool(self.settings.get("hide_house"))
        # switches apply at once; 0.48: the group of the symbol library (personal, entertainment, tags …) for the list
        rows = [{**r, "hidden": r["address"] in self.hidden or (r["house"] and hide_house), "group": group_of(str(r.get("icon") or "bt"))} for r in rows]
        off = self.offsets(scanners)
        lbl = self.labels(candidates or [])
        place = bt.groups(scanners)  # 0.25.3: gateways at the same place
        passive = set(gwh.passive_scanners(self.tracker.sources))
        known = {frozenset((a, b)) for a in place for b in place if a != b and place[a] == place[b]}

        def _nm(x: str) -> str:
            return lbl.get(x, {}).get("name") or self.tracker.sources.get(x, {}).get("name", x)

        close = [{"a": _nm(a), "b": _nm(b)} for a, b in self.health.same_place(known)]
        srcs = [
            {
                "source": s,
                "name": lbl.get(s, {}).get("name") or v.get("name", s),  # 0.25.2: the HA device name when one matches
                "area": lbl.get(s, {}).get("area"),
                "ha": bool(lbl.get(s, {}).get("ha")),
                "same": [lbl.get(o, {}).get("name", o) for o in sorted(place) if o != s and s in place and place[o] == place[s]],
                "drift": [x for x in self._ref_cache.get("drift", []) if x["gateway"] == s],
                "recent": now - v.get("last", 0) < 120,
                "placed": s in scanners,
                "offset": off.get(s),
                "ago": round(now - v["last"]) if v.get("last") else None,  # seconds since it last heard anything
                "rate": v.get("rate") if now - v.get("last", 0) < 120 else 0,  # 0.50 review: a silent gateway does not keep its old rate
                "week": self.health.strip(s, now),  # 0.50: share heard per day, gaps, longest gap
                "passive": s in passive,  # 0.50: few names – the scan is probably passive
            }
            for s, v in sorted(self.tracker.sources.items())
        ]
        # gateways that were heard and went silent for 10 min – usually a Shelly whose scanner stopped (HA restart, update)
        silent = [x for x in srcs if x["ago"] is not None and x["ago"] > SILENT_S]
        return {
            "status": self.status,
            "stream": {**self.tracker.stream, "ago": round(now - self.tracker.stream["last"]) if self.tracker.stream.get("last") else None},
            "settings": self.settings,
            "locating": self.locating_view(),
            "scanners": srcs,
            "silent": [{"name": x["name"], "minutes": round(x["ago"] / 60)} for x in silent],
            "close": close,  # 0.50: two gateways that hear almost the same – one can probably move
            "moves": list(getattr(self, "move_log", []))[:10],
            "devices": rows,
            "missing": self.missing(candidates or []),
            "counts": {
                "present": len(rows),
                "fixed": sum(1 for r in rows if r["fixed"]),
                "rotating": sum(1 for r in rows if not r["fixed"]),
                "irk": sum(1 for r in rows if r["irk"]),
                "hidden": sum(1 for r in rows if r["hidden"]),
                "gateways": len(self.tracker.gateways) or len(srcs),  # 0.25: the bridge's gateway list, as in HA
            },
        }
