"""Bluetooth hub (0.11c): ties the tracker to the house map, people, calibration and the published entities."""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from datetime import UTC, datetime

from . import bluetooth as bt
from .housemap import room_at

LOG = logging.getLogger(__name__)
MAX_MOVES = 10
HOUSE_KINDS = ("tv", "sensor", "pc", "audio", "device")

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
        self._off_key: tuple | None = None
        self._offsets: dict[str, float] = {}
        self.status = {"connected": False, "error": None, "since": None, "bridge": {"state": "unknown"}}
        self._lock = threading.Lock()
        self.hidden: set[str] = set(self._load("ble_hidden", []))
        self.settings = {"on": True, "hide_house": False, "calm": "normal", **self._load("ble_settings", {})}
        self.samples: list[dict] = self._load("calib_samples", [])
        self.cal_device: str | None = self.store.get_value("calib_device")
        self.moves: dict[str, list[dict]] = self._load("ble_moves", {})
        self._where: dict[str, str] = {}
        self._restore_fixed()
        self._saved = 0.0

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

    def labels(self, candidates: list[dict]) -> dict[str, dict]:
        """0.25.2: name and area per receiver – the HA device name and area, else the name the receiver reports."""
        self.cands = candidates
        owner = self.owners(candidates)
        out = {}
        for s, v in list(self.tracker.sources.items()):
            c = owner.get(s)
            out[s] = {"name": c["name"], "area": c.get("area"), "ha": True} if c else {"name": v.get("name") or s, "area": None, "ha": False}
        return out

    def set_ha_names(self, devices: list[dict]) -> int:
        """Names of Bluetooth devices that HA knows (device registry, connection bluetooth/mac): the user's name first."""
        names = {}
        for d in devices:
            name = bt.clean_name(d.get("name_by_user") or d.get("name") or "")
            if not name:
                continue
            for c in d.get("connections") or []:
                if isinstance(c, (list, tuple)) and len(c) == 2 and c[0] in ("bluetooth", "mac"):
                    addr = str(c[1]).upper()
                    if bt.ADDR.match(addr):
                        names[addr] = name
        self.ha_names = names
        return len(names)

    def offsets(self, scanners: dict[str, dict]) -> dict[str, float]:
        """Gateway dB corrections from the calibration points (recomputed only when points or gateways change)."""
        key = (len(self.samples), tuple(sorted((s, p["floor"], p["x"], p["y"]) for s, p in scanners.items())))
        if key != self._off_key:
            self._off_key, self._offsets = key, bt.gateway_offsets(self.samples, scanners)
        return self._offsets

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
    def positions(self, maps: dict[str, dict], candidates: list[dict], states: dict[str, dict], person_of: dict[str, str], now: float | None = None) -> list[dict]:
        """Every present device with label, kind and – when gateways are placed – position, floor and room."""
        now = time.time() if now is None else now
        scanners = self.scanner_positions(maps, candidates)
        offsets = self.offsets(scanners)
        irk = self.irk_addresses(states)
        lbl = self.labels(candidates)
        rows = []
        done: set[str] = set()
        # newest first: when an address changed (IRK phone, iBeacon) only the current one is shown and located
        for d in sorted(self.tracker.present(now), key=lambda x: -x.last):
            info = irk.get(d.address)
            key = info["entity_id"] if info else f"beacon:{d.beacon}" if d.beacon else d.address  # calm across address changes
            if key in done:
                continue
            done.add(key)
            vec = self.tracker.vector(d, now)
            fresh = self.tracker.fresh(d, now)
            live = {s: r for s, r in vec.items() if s in fresh}
            best = max((live or vec).items(), key=lambda kv: kv[1]) if vec else (None, None)
            cur = self.smooth.state.get(key, {}).get("floor")
            heard = cur is None or any(scanners.get(s, {}).get("floor") == cur for s, r in vec.items() if r > bt.MIN_RSSI + 5)
            pos = self.smooth.update(key, bt.locate(vec, scanners, self.samples, offsets, fresh) if vec else None, now, self.settings.get("calm", "normal"), heard)
            person = person_of.get(info["entity_id"]) if info else None
            room, why = None, None
            if pos and pos["floor"] in maps:
                fm = maps[pos["floor"]]
                raw = room_at(fm, pos["x"], pos["y"])
                if raw is None:
                    raw = next((r["area"] for r in fm.get("rooms", []) if r.get("outside") and bt.in_rects(r["rects"], pos["x"], pos["y"])), None)
                depth = max((bt.rect_depth(r["rects"], pos["x"], pos["y"]) for r in fm.get("rooms", []) if r["area"] == raw), default=0.0)
                room, why = self.rooms.update(key, raw, depth, now)
            house = not d.rotating and d.kind in HOUSE_KINDS and now - d.first > 12 * 3600
            ha = self.ha_names.get(d.address)
            rows.append(
                {
                    "address": d.address,
                    "key": key,
                    "short": d.address[-5:],
                    "label": info["name"] if info else ha or d.label,
                    "kind": "phone" if info else d.kind,
                    "guess": False if (info or ha) else d.guess,
                    "beacon": bool(d.beacon),
                    # map symbol and names: a phone known by its IRK is a phone unless its adverts say more
                    "icon": d.icon if (d.icon not in ("bt", "brand") or not info) else "iphone",
                    "brand": d.brand,
                    # a short model: from the advertised name, or a sure type label without one ("AirPods")
                    "model": bt.model_name(d.name, d.brand) or (d.label if not d.name and not d.guess and len(d.label) <= 12 else None),
                    "full": (info["name"] if info else ha or d.name or d.label)[:40],
                    "ha": bool(ha),
                    "fixed": not d.rotating,
                    "irk": bool(info),
                    "person": person,
                    "house": house,
                    "hidden": d.address in self.hidden or (house and self.settings.get("hide_house")),
                    "best": lbl.get(best[0], {}).get("name", best[0]) if best[0] else None,
                    "rssi": round(best[1]) if best[1] is not None else None,
                    "scanners": len(vec),
                    # every gateway that hears this device right now, strongest first
                    "seen": [{"name": lbl.get(s, {}).get("name", s), "rssi": round(r)} for s, r in sorted(vec.items(), key=lambda kv: -kv[1])],
                    "pos": pos,
                    "room": room,
                    "room_why": why,
                }
            )
        rows.sort(key=lambda r: (not r["irk"], r["hidden"], -(r["rssi"] or -100)))
        return rows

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
        locs = {}
        for p in people:
            mine = [r for r in rows if r["person"] == p.name and r["pos"]]
            where = (mine[0]["room"] or mine[0]["pos"]["floor"]) if mine else "unknown"
            locs[p.name] = {"slug": _slug(p.name), "where": where, "floor": mine[0]["pos"]["floor"] if mine else None}
            if mine and self._where.get(p.name) != where:
                self._where[p.name] = where
                mv = self.moves.setdefault(p.name, [])
                mv.insert(0, {"to": where, "at": datetime.fromtimestamp(now, UTC).isoformat(timespec="seconds")})
                del mv[MAX_MOVES:]
                self._save("ble_moves", self.moves)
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

    def cal_poll(self) -> dict:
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
            s["live"] = {names.get(k, k): v for k, v in s["live"].items()}
        return s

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
        status = self.cal_poll()  # first: a finished measurement becomes a sample before the list is built
        irk = self.irk_addresses(states)
        devices = [{"id": i["entity_id"], "name": i["name"], "irk": True} for i in irk.values()]
        devices += [{"id": d.address, "name": f"{d.label} ({d.address[-5:]})", "irk": False} for d in self.tracker.present() if not d.rotating][:40]
        return {
            "devices": devices,
            "device": self.cal_device,
            "points": {f: bt.proposals(m) for f, m in maps.items()},
            "samples": [{"i": i, "floor": s["floor"], "x": s["x"], "y": s["y"], "quality": s["quality"], "scanners": s["scanners"]} for i, s in enumerate(self.samples)],
            "accuracy": bt.accuracy(self.samples),
            "status": status,
        }

    NO_BLE = re.compile(r"^(SH[A-Z0-9]{2,}-|SHSW|SHPLG|SHDM|SHIX|SHEM|SHHT|SHWT|SHDW|SHBTN|SHMOS|SHGS|SBBT|SBDW|SBHT|SBMO)|\b(gen ?1|shelly ?1(pm|l)?|shelly ?2\.5|dimmer ?2|plug ?s|h&t|blu)\b", re.I)

    def missing(self, candidates: list[dict]) -> list[dict]:
        """Devices that could be gateways but send nothing – with the likely reason."""
        out = []
        heard = {id(c) for c in self.owners(candidates).values()}
        for c in candidates:
            if id(c) in heard:
                continue
            text = f"{c.get('model') or ''} {c.get('name') or ''}"
            esphome = "esp" in (c.get("manufacturer") or "").lower() or "esphome" in text.lower()
            gen2 = re.search(r"\b(plus|pro|mini|gen ?[2-9]|S[0-9][A-Z]{2})", text, re.I)  # Plus/Pro/Mini/Gen2+ all have Bluetooth
            reason = "esphome" if esphome else "no_ble" if self.NO_BLE.search(text) and not gen2 else "enable"
            out.append({"name": c.get("name"), "model": c.get("model") or "", "area": c.get("area"), "reason": reason})
        return sorted(out, key=lambda x: (x["reason"] != "enable", x["name"] or ""))

    def view(self, rows: list[dict], scanners: dict[str, dict], now: float | None = None, candidates: list[dict] | None = None) -> dict:
        now = time.time() if now is None else now
        hide_house = bool(self.settings.get("hide_house"))
        rows = [{**r, "hidden": r["address"] in self.hidden or (r["house"] and hide_house)} for r in rows]  # switches apply at once
        off = self.offsets(scanners)
        lbl = self.labels(candidates or [])
        place = bt.groups(scanners)  # 0.25.3: gateways at the same place
        srcs = [
            {
                "source": s,
                "name": lbl.get(s, {}).get("name") or v.get("name", s),  # 0.25.2: the HA device name when one matches
                "area": lbl.get(s, {}).get("area"),
                "ha": bool(lbl.get(s, {}).get("ha")),
                "same": [lbl.get(o, {}).get("name", o) for o in sorted(place) if o != s and s in place and place[o] == place[s]],
                "recent": now - v.get("last", 0) < 120,
                "placed": s in scanners,
                "offset": off.get(s),
                "ago": round(now - v["last"]) if v.get("last") else None,  # seconds since it last heard anything
                "rate": v.get("rate"),
            }
            for s, v in sorted(self.tracker.sources.items())
        ]
        # gateways that were heard and went silent for 10 min – usually a Shelly whose scanner stopped (HA restart, update)
        silent = [x for x in srcs if x["ago"] is not None and x["ago"] > SILENT_S]
        return {
            "status": self.status,
            "stream": {**self.tracker.stream, "ago": round(now - self.tracker.stream["last"]) if self.tracker.stream.get("last") else None},
            "settings": self.settings,
            "scanners": srcs,
            "silent": [{"name": x["name"], "minutes": round(x["ago"] / 60)} for x in silent],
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
