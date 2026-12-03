"""House map, layouts, versions, devices on the map, export/import (split out of service.py, 0.26)."""

from __future__ import annotations

import base64
import logging
import re
import time
from datetime import UTC, datetime, timedelta

from . import __version__
from . import blocks as _blocks
from . import house as _house
from . import house3d as _h3
from . import housemap as _housemap
from . import mapversions as _mv
from .categories import CATEGORIES, STATUS_INCLUDED
from .engine import parse_time
from .floorplan import validate_floorplan
from .housemap import clean as _clean_map
from .live import AUTOMATION, SCHEDULED
from .people import is_room_source

LOG = logging.getLogger(__name__.rsplit(".", 1)[0] + ".service")


def _light_look(st: dict) -> dict:
    """On/off, brightness 0–100 and colour (#rrggbb or None) of a light state – for the glow on the maps."""
    at = st.get("attributes") or {}
    bri = at.get("brightness")
    rgb = at.get("rgb_color")
    col = None
    if isinstance(rgb, (list, tuple)) and len(rgb) == 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in rgb):
        col = "#" + "".join(f"{max(0, min(255, int(v))):02x}" for v in rgb)
    members = at.get("entity_id")
    return {
        "on": st.get("state") == "on",
        "bri": round(max(0, min(255, bri)) / 2.55) if isinstance(bri, (int, float)) and not isinstance(bri, bool) else None,
        "rgb": col,
        "group": isinstance(members, list) and bool(members),
    }


def _gw_state(srcs: list[str], sources: dict, placed: set[str], now: float) -> dict:
    """0.37: "used" (sends data and placed), "unplaced" (sends data, not on a map – not used), "silent" (quiet for
    10 min), "none" (no Bluetooth data from it)."""
    if not srcs:
        return {"state": "none"}
    last = max((float((sources.get(s) or {}).get("last") or 0) for s in srcs), default=0.0)
    rate = sum(float((sources.get(s) or {}).get("rate") or 0) for s in srcs)
    ago = round(now - last) if last else None
    on_map = any(s in placed for s in srcs)
    if ago is None:
        st = "none"
    elif ago > 600:
        st = "silent"
    else:
        st = "used" if on_map else "unplaced"
    return {"state": st, "ago": ago, "rate": round(rate, 1), "placed": on_map}


class HouseMixin:
    """Mixed into BifrostService; uses its attributes (store, brain, snap, ble …)."""

    def house_view(self) -> dict:
        return {**self.brain.house_view(self._names()), "people_inside_min": (self.extra or {}).get("people_inside_min", 0)}

    def live_view(self) -> dict:
        """The house right now: floors and areas from Home Assistant, every used signal with its last change."""
        now = datetime.now(UTC)
        names = self._names()
        house = self.brain.house_view(names)
        house_mod = _house
        unreliable = self.brain.unreliable()
        with self._lock:
            all_ents = dict(self.snap.entities)
            ents = {k: e for k, e in all_ents.items() if e.status == STATUS_INCLUDED}
            floors_of = dict(self.floors)
        with self._stream_lock:
            last = dict(self.live.last)
            path = self.live.last_path(now)
        walk = [x for x in house["map"].get("links", []) if x.get("kind") == "walk"]
        neigh: dict[str, list[dict]] = {}
        for x in walk:
            neigh.setdefault(x["a"], []).append({"entity_id": x["b"], "typical": x.get("typical"), "count": x.get("count")})
            neigh.setdefault(x["b"], []).append({"entity_id": x["a"], "typical": x.get("typical"), "count": x.get("count")})
        sides = house.get("sides", {})
        areas: dict[str | None, list[dict]] = {}
        for eid, e in ents.items():
            if e.category in ("calendar", "devices") or eid.startswith(("calendar.", "person.", "device_tracker.", "zone.", "weather.")):
                continue  # not in a room: shown under People
            lv = last.get(eid)
            st = self._states.get(eid) or {}
            ts = lv.ts if lv else parse_time(st.get("last_changed"), now) if st.get("last_changed") else None
            noise = e.role == "Noise" or eid in unreliable
            sig = {
                "entity_id": eid, "name": e.info.name or eid, "category": e.category, "role": e.role,
                "icon": (CATEGORIES.get(e.category or "") or {}).get("icon", ""),
                "state": (lv.state if lv else st.get("state") or e.state or "")[:64],
                "ts": ts.isoformat() if ts else None, "origin": lv.origin if lv else None, "event": lv.event if lv else "",
                "trend": self.numeric.trend(eid), "noise": noise,
                "side": (sides.get(eid) or {}).get("side"),
                "neighbours": sorted(neigh.get(eid, []), key=lambda n: -(n.get("count") or 0))[:3],
            }  # fmt: skip
            # a room is "active" only through what people do – energy, water and air values only add context
            person_kind = e.category in ("motion", "openings", "manual", "media", "access", "mode_home")
            sig["active"] = bool(person_kind and ts and (now - ts).total_seconds() < 60 and not noise and sig["origin"] not in (AUTOMATION, SCHEDULED))
            vv = (self.brain.value or {}).get(eid) or {}
            sig["value"] = vv.get("verdict")
            sig["archived"] = vv.get("verdict") in ("nothing", "slow")
            areas.setdefault(e.info.area, []).append(sig)
        floors: dict[str | None, dict] = {}
        for area, sigs in areas.items():
            if area is None:
                continue
            fl = floors_of.get(area) or {}
            f = floors.setdefault(fl.get("floor"), {"name": fl.get("floor"), "level": fl.get("level"), "areas": []})
            sigs.sort(key=lambda x: x["ts"] or "", reverse=True)
            f["areas"].append({"name": area, "icon": fl.get("icon"), "signals": sigs, "active": any(x["active"] for x in sigs), "last": sigs[0]["ts"] if sigs else None})
        for f in floors.values():
            f["areas"].sort(key=lambda a: (not a["active"], a["name"].lower()))
        empty_areas = sorted(a for a in floors_of if a not in areas)
        for a in empty_areas:
            fl = floors_of[a]
            floors.setdefault(fl.get("floor"), {"name": fl.get("floor"), "level": fl.get("level"), "areas": []})["areas"].append(
                {"name": a, "icon": fl.get("icon"), "signals": [], "active": False, "last": None}
            )
        floor_list = sorted(floors.values(), key=lambda f: (f["level"] is None, f["level"] if isinstance(f["level"], int) else 0, f["name"] or ""))
        all_sigs = [x for v in areas.values() for x in v]
        latest = max((x for x in all_sigs if x["origin"] and not x["noise"] and x["origin"] not in (AUTOMATION, SCHEDULED)), key=lambda x: x["ts"], default=None)
        area_of = {x["entity_id"]: a for a, v in areas.items() for x in v}
        gaps = [{"kind": "door_no_direction", "entity_id": en["door"]} for en in house.get("entrances", []) if not en.get("direction")]
        gaps += [{"kind": "area_without_signal", "area": a} for a in empty_areas]
        gaps += [{"kind": "signal_without_area", "entity_id": x["entity_id"]} for x in areas.get(None, [])]
        led = (self.extra or {}).get("ledger") or {}
        layouts = {}
        for f in floor_list:
            key = house_mod.floor_key(f["name"])
            names_f = [a["name"] for a in f["areas"]]
            saved = (self.store.get_obj("layout", key) or {}).get("cells")
            cells = {k: v for k, v in (saved or {}).items() if v in names_f} if saved else house_mod.auto_layout(names_f, self.brain.paths)
            if self.migrate_contacts(f["name"] or ""):
                LOG.info("Door/window contacts of %s are now contacts on walls", f["name"])
            if self.migrate_covers(f["name"] or ""):
                LOG.info("Blinds of %s now belong to their windows", f["name"])
            stored = self.store.get_obj("map", key)
            hmap = self.gw_display(_clean_map(stored, names_f)) if stored else _housemap.from_cells(cells)
            # 0.28 (maintainer): nothing is placed by itself any more – devices wait in "Not placed yet"
            layouts[f["name"] or ""] = {
                "key": key,
                "cells": cells,
                "saved": bool(saved),
                "plan": self.brain.has_floorplan(key),
                "map": hmap,
                "map_saved": bool(stored),
                "plans": [
                    {"n": n, "key": _housemap.layer_key(key, n), "v": self.brain.floorplan_version(_housemap.layer_key(key, n))}
                    for n in range(_housemap.MAX_LAYERS)
                    if self.brain.has_floorplan(_housemap.layer_key(key, n))
                ],
            }
        # 0.51: the stair holes Bifrost finds from the stairs – the editor offers them, the map uses them until the owner edits
        lv_of = {f["name"] or "": f["level"] for f in floor_list}
        auto = _housemap.auto_floor_open([{"name": n, "level": lv_of.get(n), "map": lay["map"]} for n, lay in layouts.items()])
        for n, lay in layouts.items():
            lay["floor_open_auto"] = auto.get(n, [])
        lane = self._lane(now, ents)
        room_src = {p.id: [e for e in p.sources if is_room_source(e, self.brain.meta.get(e))] for p in self.brain.people.all()}
        known_areas = {a["name"] for f in floor_list for a in f["areas"]}
        return {
            **house,
            "now": now.isoformat(),
            "floors": floor_list,
            "layouts": layouts,
            "devinfo": self.device_info(),
            "lane": lane,
            "avatars": house_mod.avatars(self.brain.people.all(), room_src, self._states, known_areas, now),
            "unassigned": areas.get(None, []),
            "gaps": gaps,
            "people": [{"name": r.get("name"), "state": r.get("state")} for r in led.get("people", [])],
            "unknown_min": led.get("unknown_min", 0),
            "kpis": {
                "people_home": sum(1 for r in led.get("people", []) if r.get("state") == "home"),
                "active_areas": sum(1 for f in floor_list for a in f["areas"] if a["active"]),
                "last": {"entity_id": latest["entity_id"], "area": area_of.get(latest["entity_id"]), "ts": latest["ts"]} if latest else None,
                "health": self.snap.decision.data_health if self.snap.decision else None,
            },
            "last_path": [{**p, "ts": p["ts"].isoformat(), "area": area_of.get(p["entity_id"]), "category": (ents.get(p["entity_id"]) and ents[p["entity_id"]].category) or ""} for p in path],
            "in_progress": (self.extra or {}).get("in_progress", []),
            "links": [{**x, "a_area": area_of.get(x["a"]), "b_area": area_of.get(x["b"])} for x in walk],
            "names": names,
            "people_inside_min": (self.extra or {}).get("people_inside_min", 0),
            # 0.35: every entity of HA can go on the map – not only the ones Bifrost uses ("suggested" lights too)
            "placeable": self._placeable(all_ents),
            "covers": self._covers(),  # 0.27.2: blinds to link to a window
            "map_colors": self.map_colors(),  # 0.35
            "weather_cfg": self.weather_cfg(),  # 0.36.4
            "weather_opts": self._weather_opts(all_ents),
            "ble": [r for r in self._ble_rows if r["pos"] and not r["hidden"]],
            "ble_check": self.ble.check([r for r in self._ble_rows if not r["hidden"]]),  # 0.25.4
            "zones_state": self._ble_zones,
        }

    LANE_KINDS = ("on", "auto", "access", "home", "away", "block", "event")

    def _lane(self, now: datetime, ents: dict) -> dict:
        """The last hour as an event lane: every edge with its area, plus detected entries/exits."""
        since = now - timedelta(hours=1)
        rows = []
        stamp = now.isoformat()
        for e in reversed(self.store.events_since(since, limit=3000)):
            if e.get("kind") not in self.LANE_KINDS or e["ts"] > stamp:
                continue
            ent = ents.get(e["entity_id"])
            if e.get("kind") == "block":
                res, _, door = str(e.get("state", "")).partition(":")
                rows.append({"ts": e["ts"], "kind": "block", "result": res, "entity_id": door})
                continue
            if ent is None:
                continue
            lane = "people" if e.get("kind") in ("home", "away") else (ent.info.area or "")
            rows.append({"ts": e["ts"], "entity_id": e["entity_id"], "lane": lane, "kind": e["kind"], "category": ent.category, "state": str(e.get("state", ""))[:40]})
        return {"from": since.isoformat(), "to": now.isoformat(), "events": rows[-400:]}

    def _floor_areas(self) -> dict[str, list[str]]:
        with self._lock:
            floors_of = dict(self.floors)
        out: dict[str, list[str]] = {}
        for area, f in floors_of.items():
            out.setdefault(f.get("floor") or "", []).append(area)
        return out

    def set_layout(self, body: object) -> dict:
        floor, cells = _house.validate_layout(body, self._floor_areas())
        key = _house.floor_key(floor)
        self.store.put_obj("layout", key, {"floor": floor, "cells": cells})
        return {"floor": floor, "cells": len(cells)}

    def gw_display(self, m: dict) -> dict:
        """0.51: a placed HA device that is no gateway (a display like Awtrix) shows as a Bluetooth device.

        It keeps its place; the stored map changes only when the owner saves the floor. "nogw" lets the editor
        show one hint. A ble: gateway (a source that forwarded adverts) and a light never change."""
        if not m or not self.ble.has_gw_data():
            return m
        with self._lock:
            cands = list(self.scanners)
        gw_ids = self.ble.gateway_ids(cands)
        devs = m.get("devices") or []
        if not any(d.get("kind") == "scanner" and str(d.get("id", "")).startswith("dev:") and d.get("id") not in gw_ids for d in devs):
            return m
        out = []
        for d in devs:
            if d.get("kind") == "scanner" and str(d.get("id", "")).startswith("dev:") and d.get("id") not in gw_ids:
                d = {**d, "kind": "ble", "nogw": True}
            out.append(d)
        return {**m, "devices": out}

    def _placeable(self, ents: dict) -> dict:
        """What can be put on the house map: Bluetooth scanners and the sensors Bifrost uses."""
        with self._lock:
            scanners = list(self.scanners)
        sensors = [
            {"id": eid, "name": e.info.name or eid, "area": e.info.area, "category": e.category}
            for eid, e in sorted(ents.items())
            if e.status == STATUS_INCLUDED and e.category in ("motion", "openings", "access") and eid.split(".", 1)[0] in ("binary_sensor", "lock", "event", "sensor", "cover")
        ]
        # 0.28: every light of Home Assistant can go on the map (as a lamp or an LED strip) – also the ones Bifrost
        # does not use; a light group is marked, the card never counts it as a lamp
        lights = []
        for eid, e in sorted(ents.items()):
            if not eid.startswith("light.") or e.info.disabled:
                continue
            members = ((self._states.get(eid) or {}).get("attributes") or {}).get("entity_id")
            lights.append({"id": eid, "name": e.info.name or eid, "area": e.info.area, "category": "light", "group": isinstance(members, list) and bool(members)})
        # 0.25.2: one entry per real receiver – a receiver that matches an HA device is that device (alias: its ble: ID)
        owner = self.ble.owners(scanners)
        alias: dict[str, list[str]] = {}
        for src, c in owner.items():
            alias.setdefault(c["id"], []).append(f"ble:{src}")
        # 0.51 (maintainer): a device is a gateway only when HA lists it as a Bluetooth scanner (or it forwarded
        # adverts). Every other device with Bluetooth (a display like Awtrix) is a Bluetooth device – kind "Other".
        # Without any Bluetooth data yet, every candidate is a possible gateway: grey, "not heard yet".
        gw_ids, data = self.ble.gateway_ids(scanners), self.ble.has_gw_data()
        others = [
            {"id": c["id"], "name": c["name"], "model": c.get("model") or "Bluetooth", "area": c.get("area"), "ha": bool(c.get("area")), "icon": "bt", "nogw": True}
            for c in scanners
            if data and c["id"] not in gw_ids
        ]
        scanners = [{**c, "alias": alias.get(c["id"], []), "heard": True, **({} if data else {"pending": True})} for c in scanners if not data or c["id"] in gw_ids]
        extra = [
            {"id": f"ble:{s}", "name": v.get("name") or s, "model": "Bluetooth", "area": None, "heard": True, "alias": [f"ble:{s}"]}
            for s, v in sorted(self.ble.tracker.sources.items())
            if s not in owner
        ]
        # 0.37 (maintainer): per gateway – does it send data, is it placed, so is it used for locating?
        try:
            placed = set(self.ble.scanner_positions(self._maps(), list(self.scanners)))
        except Exception:  # noqa: BLE001 – the status is a hint only
            placed = set()
        now_s = time.time()
        for c in scanners + extra:
            c["gw"] = _gw_state([a[4:] for a in c.get("alias") or [] if a.startswith("ble:")], self.ble.tracker.sources, placed, now_s)
            if c.get("pending"):
                c["gw"] = {"state": "pending"}  # 0.51: no Bluetooth data yet – a possible gateway, never used for locating
        # 0.25.4: fixed devices to place – HA name and HA room first, sorted by room
        ble = [
            {
                "id": f"ble:{r['address']}",
                "name": r["label"] + ("≈" if r["guess"] else ""),
                "model": r["short"],
                "area": r.get("ha_area") or r["room"],
                "ha": bool(r.get("ha_area")),
                "icon": r.get("icon") or "bt",  # 0.36.4: its own symbol on the map
            }
            for r in self._ble_rows
            if r["fixed"]
        ]
        ble.sort(key=lambda x: (not x["ha"], x["area"] or "~", x["name"]))
        ble = others + ble  # 0.51: HA devices with Bluetooth that are no gateway
        return {
            "scanners": scanners + extra,
            "sensors": sensors[:200],
            "ble": ble[:200],
            "lights": lights[:300],
            "things": self._things(ents)[:300],
            "openings": self._openings(ents)[:300],
            "values": self._value_sensors(ents)[:400],
            "water": self._water_ents(ents)[:300],  # 0.36.4: pump, filter, heating and cover of pool and jacuzzi (e.g. Vistapool)
        }

    _WATER_RX = re.compile(r"pool|jacuzzi|whirl|spa\b|hot.?tub|vistapool|filt|pump|heiz|heat|abdeck|cover|deckel", re.IGNORECASE)
    _WATER_DOMS = ("switch", "binary_sensor", "input_boolean", "fan", "select", "sensor", "climate", "water_heater", "cover")

    def _water_ents(self, ents: dict) -> list[dict]:
        """0.36.4: entities that look like pool or jacuzzi technique – by id, name or integration (Vistapool …)."""
        out = []
        for eid, e in sorted(ents.items()):
            if e.info.disabled or eid.split(".", 1)[0] not in self._WATER_DOMS:
                continue
            if self._WATER_RX.search(f"{eid} {e.info.name or ''} {e.info.integration or ''}"):
                out.append({"id": eid, "name": e.info.name or eid, "area": e.info.area})
        return out

    def _value_sensors(self, ents: dict) -> list[dict]:
        """0.35.1: sensors with a number and a unit (temperature, humidity, CO2, redox …) – the owner picks the values
        of a room instead of the first temperature of its area (often a device that only gets warm)."""
        out = []
        for eid, e in sorted(ents.items()):
            if e.info.disabled or eid.split(".", 1)[0] not in ("sensor", "number", "input_number"):
                continue
            unit = (e.info.unit or "").strip()
            dc = (e.info.device_class or "").lower()
            if not unit and not dc:
                continue
            out.append({"id": eid, "name": e.info.name or eid, "area": e.info.area, "dc": dc, "unit": unit[:12]})
        return out

    OPEN_DC = ("door", "window", "garage_door", "opening", "garage")

    def _openings(self, ents: dict) -> list[dict]:
        """0.35.2: every door or window sensor of HA (also ones Bifrost does not use) – the owner links it to a door or
        window on the map and can say door or window, whatever HA's device class says."""
        out = []
        for eid, e in sorted(ents.items()):
            dom, dc = eid.split(".", 1)[0], (e.info.device_class or "").lower()
            if e.info.disabled or dom not in ("binary_sensor", "sensor", "event", "cover", "lock"):
                continue
            if not (e.category == "openings" or (dom == "binary_sensor" and dc in self.OPEN_DC) or (dom == "cover" and dc in ("garage", "gate")) or dom == "lock"):
                continue
            out.append({"id": eid, "name": e.info.name or eid, "area": e.info.area, "contact": _mv.contact_kind(dom, dc)})
        return out

    THING_GROUPS = {"media_player": "media", "climate": "climate", "water_heater": "climate", "humidifier": "climate", "fan": "climate", "cover": "cover", "switch": "switch"}

    def _things(self, ents: dict) -> list[dict]:
        """0.35: media players (Alexa / Echo, TV, speakers), thermostats, blinds without a window and switches / plugs –
        placeable whether or not Bifrost uses them. `kind` picks the symbol on the map."""
        out = []
        for eid, e in sorted(ents.items()):
            dom = eid.split(".", 1)[0]
            grp = self.THING_GROUPS.get(dom)
            if not grp or e.info.disabled or (dom == "cover" and (e.info.device_class or "") in ("garage", "gate")):
                continue
            dc = (e.info.device_class or "").lower()
            name = e.info.name or eid
            kind = grp
            if dom == "media_player":
                low = f"{eid} {name}".lower()
                kind = "tv" if dc == "tv" or any(w in low for w in ("tv", "fernseh", "apple_tv", "television")) else "alexa" if any(w in low for w in ("echo", "alexa")) else "speaker"
            elif dom == "switch" and dc == "outlet":
                kind = "plug"
            out.append({"id": eid, "name": name, "area": e.info.area, "group": grp, "kind": kind})
        return out

    def set_map(self, body: object) -> dict:
        floor, m = _housemap.validate_map(body, self._floor_areas())
        shift = body.get("shift") if isinstance(body, dict) else None
        if shift is not None:
            dx, dy = (shift or {}).get("dx", 0), (shift or {}).get("dy", 0)
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and -80 <= v <= 80 for v in (dx, dy)):
                raise ValueError("shift: dx/dy in metres")
            if dx or dy:
                self.ble.shift_samples(floor, float(dx), float(dy))
        v = self._save_map(floor, m, "save")
        self._map_roles(m)
        try:
            self.apply_sides()  # 0.33: a new map can change inside / outside at once
        except Exception:  # noqa: BLE001
            LOG.exception("Sides from the map failed")
        return {"floor": floor, "rooms": len(m["rooms"]), "devices": len(m["devices"]), "version": v}

    def weather_cfg(self) -> dict:
        """0.36.4: the owner's weather and outdoor light entities."""
        return self.store.get_obj("weather_cfg", "all") or {}

    def set_weather_cfg(self, body: object) -> dict:
        cfg = _housemap.validate_weather(body)
        self.store.put_obj("weather_cfg", "all", cfg)
        return cfg

    def _weather_opts(self, ents: dict) -> dict:
        """0.36.4: candidates per weather key – by domain, device class and unit."""
        out: dict[str, list] = {k: [] for k in _housemap.WEATHER_KEYS}
        for eid, e in sorted(ents.items()):
            if e.info.disabled:
                continue
            dom, dc, unit = eid.split(".", 1)[0], (e.info.device_class or "").lower(), (e.info.unit or "").strip()
            row = {"id": eid, "name": e.info.name or eid, "area": e.info.area, "unit": unit[:12]}
            low = f"{eid} {e.info.name or ''}".lower()
            if dom == "weather":
                out["weather"].append(row)
            if dom != "sensor" and dom != "binary_sensor":
                continue
            if dom == "sensor" and (dc == "illuminance" or unit == "lx"):
                out["lux"].append(row)
            if dom == "sensor" and (dc == "irradiance" or unit in ("W/m²", "W/m2")):
                out["radiation"].append(row)
            if dom == "sensor" and (dc == "power" or unit in ("W", "kW")) and any(w in low for w in ("pv", "solar", "photovolt", "wechselrichter", "inverter")):
                out["pv"].append(row)
            if dc == "precipitation" or dc == "precipitation_intensity" or unit in ("mm", "mm/h") or any(w in low for w in ("rain", "regen", "niederschlag")):
                out["rain"].append(row)
            if "hail" in low or "hagel" in low:
                out["hail"].append(row)
            if dom == "sensor" and (dc == "wind_speed" or unit in ("km/h", "m/s")):
                out["wind"].append(row)
            if dom == "sensor" and dc == "temperature" and any(w in low for w in ("aussen", "außen", "outdoor", "outside", "garten", "garden", "wetter", "weather")):
                out["temp"].append(row)
        return {k: v[:80] for k, v in out.items()}

    def map_colors(self) -> dict:
        """0.40: the map preset, the owner's own colours per preset and the colours to draw (light and dark)."""
        st = _housemap.color_settings(self.store.get_obj("map_colors", "all"))
        return {**_housemap.effective_colors(st), "own": st["own"], "own_shadow": st["shadow"], "presets": _housemap.PRESETS}

    def set_map_colors(self, body: object) -> dict:
        st = _housemap.validate_color_settings(body, self.store.get_obj("map_colors", "all"))
        self.store.put_obj("map_colors", "all", st)
        return self.map_colors()

    def _map_roles(self, m: dict) -> None:
        """0.35: a door role chosen in the map editor is the owner's answer (like the door question)."""
        try:
            owner = {o.get("door"): o.get("role") for o in self.store.list_objs("door_role")}
            changed = False
            for mk in m.get("marks", []):
                eid, role = mk.get("entity_id"), mk.get("role")
                if eid and role and owner.get(eid) != role:
                    self.brain._owner_door_role({"door": eid}, role, datetime.now(UTC))  # noqa: SLF001
                    changed = True
            if changed and self.brain.detector.model:
                model = self.brain.detector.model
                model["roles"] = _blocks.with_owner_roles(model.get("roles", {}), self.store.list_objs("door_role"))
        except Exception:  # noqa: BLE001
            LOG.exception("Door roles from the map failed")

    # --- house configuration with versions (0.18) ----------------------------------------------------
    def _floor(self, floor: object) -> str:
        if not isinstance(floor, str) or floor not in self._floor_areas():
            raise ValueError("unknown floor")
        return floor

    def _save_map(self, floor: str, m: dict, source: str) -> int:
        """Every change of a floor's map is a new version (nothing is ever overwritten without a way back)."""
        key = _house.floor_key(floor)
        old = self.store.get_obj("map", key)
        if old and not self.store.list_versions("map", key):
            self.store.add_version("map", key, old, "before", keep=_mv.KEEP)  # the drawing from before 0.18
        self.store.put_obj("map", key, {"floor": floor, **m})
        return self.store.add_version("map", key, {"floor": floor, **m}, source, _mv.diff(old, m), keep=_mv.KEEP)

    def _base_map(self, floor: str, body: dict) -> dict:
        """The map being edited (validated) if the client sends it, else the stored one."""
        if isinstance(body.get("map"), dict):
            _, m = _housemap.validate_map({**body["map"], "floor": floor}, self._floor_areas())
            return m
        return self._current_map(floor)

    def _current_map(self, floor: str) -> dict:
        names = self._floor_areas().get(floor, [])
        stored = self.store.get_obj("map", _house.floor_key(floor))
        return _clean_map(stored, names) if stored else _housemap.from_cells(_house.auto_layout(names, self.brain.paths))

    def suggest_map(self, body: object) -> dict:
        """Bifrost's suggestion: "add" only adds rooms that are not drawn yet (default); "replace" replaces the drawing
        (only on request). preview=true changes nothing. Never deletes: the result is a new version."""
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        mode = body.get("mode", "add")
        if mode not in ("add", "replace"):
            raise ValueError("mode: add or replace")
        cur = self._base_map(floor, body)
        sug = _housemap.from_cells(_house.auto_layout(self._floor_areas().get(floor, []), self.brain.paths))
        new = _mv.add_missing(cur, sug) if mode == "add" else {**sug, "layers": cur.get("layers", []), "hide": cur.get("hide", [])}
        _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
        summary = _mv.diff(cur, new)
        if body.get("preview", True) is not False:
            return {"floor": floor, "mode": mode, "map": new, "summary": summary, "preview": True}
        v = self._save_map(floor, new, "suggestion")
        return {"floor": floor, "mode": mode, "map": new, "summary": summary, "version": v}

    def reset_map(self, floor: object) -> dict:
        """Older clients: no longer deletes – replaces with the suggestion as a new version."""
        return self.suggest_map({"floor": floor, "mode": "replace", "preview": False})

    def reset_layout(self, floor: object) -> dict:
        floor = self._floor(floor)
        key = _house.floor_key(floor)
        old = self.store.get_obj("layout", key)
        if old:
            self.store.add_version("layout", key, old, "before", keep=_mv.KEEP)
        return {"deleted": self.store.del_obj("layout", key), "kept_as_version": bool(old)}

    def map_versions(self, floor: object) -> dict:
        floor = self._floor(floor)
        return {"floor": floor, "keep": _mv.KEEP, "versions": self.store.list_versions("map", _house.floor_key(floor))}

    def map_version(self, floor: object, version: object) -> dict:
        floor = self._floor(floor)
        if not isinstance(version, int) or isinstance(version, bool) or version < 1:
            raise ValueError("version: number")
        data = self.store.get_version("map", _house.floor_key(floor), version)
        if data is None:
            raise ValueError("unknown version")
        return {"floor": floor, "version": version, "map": _clean_map(data, self._floor_areas().get(floor, []))}

    def _fit_areas(self, floor: str, m: dict) -> tuple[dict, list[str]]:
        """Rooms whose HA area no longer exists on this floor are kept as outside areas and reported (never dropped)."""
        names = set(self._floor_areas().get(floor, []))
        unknown = []
        rooms = []
        if not isinstance(m.get("rooms", []), list) or not all(isinstance(r, dict) for r in m.get("rooms", [])):
            raise ValueError("rooms must be a list of rooms")
        for r in m.get("rooms", []):
            if not r.get("outside") and r.get("area") not in names:
                unknown.append(r.get("area"))
                r = {**r, "outside": True}
            rooms.append(r)
        return {**m, "rooms": rooms}, [u for u in unknown if isinstance(u, str)]

    def restore_map(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        version = body.get("version")
        if not isinstance(version, int) or isinstance(version, bool):
            raise ValueError("version: number")
        data = self.store.get_version("map", _house.floor_key(floor), version)
        if data is None:
            raise ValueError("unknown version")
        fitted, unknown = self._fit_areas(floor, {k: v for k, v in data.items() if k != "floor"})
        _, m = _housemap.validate_map({"floor": floor, **fitted}, self._floor_areas())
        v = self._save_map(floor, m, "restore")
        return {"floor": floor, "version": v, "restored_from": version, "unknown_areas": unknown}

    def pin_map_version(self, body: object) -> dict:
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        version, pinned, label = body.get("version"), body.get("pinned"), body.get("label")
        if not isinstance(version, int) or isinstance(version, bool) or not isinstance(pinned, bool):
            raise ValueError("expected {floor, version, pinned, label}")
        if label is not None and (not isinstance(label, str) or len(label) > 40 or not _housemap.OUTSIDE_NAME.match(label)):
            raise ValueError("label: up to 40 letters")
        if not self.store.pin_version("map", _house.floor_key(floor), version, pinned, label or None):
            raise ValueError("unknown version")
        return {"ok": True}

    # devices into their areas – one button per kind
    PLACE_KINDS = ("gateways", "motion", "presence", "openings", "buttons", "lights", "covers", "access", "media", "climate")

    def _place_items(self, kind: str) -> tuple[list[dict], bool]:
        if kind == "gateways":
            with self._lock:
                cands = list(self.scanners)
            if self.ble.has_gw_data():  # 0.51: only real gateways – never a display or a watch with Bluetooth
                gw_ids = self.ble.gateway_ids(cands)
                cands = [c for c in cands if c["id"] in gw_ids]
            return [{"id": c["id"], "kind": "scanner", "area": c.get("area"), "name": c.get("name")} for c in cands], False
        presence = ("occupancy", "presence")
        with self._lock:
            ents = [(eid, e) for eid, e in self.snap.entities.items() if e.status == STATUS_INCLUDED]

        def match(e) -> bool:  # noqa: ANN001
            dom, cat, dc = e.info.domain, e.category, (e.info.device_class or "")
            return {
                "motion": cat == "motion" and dc not in presence,
                "presence": cat == "motion" and dc in presence,
                "openings": cat == "openings" and dom != "cover",
                "buttons": cat == "manual" and dom in ("event", "button", "input_button", "sensor", "binary_sensor"),
                "lights": cat == "manual" and dom in ("light", "switch"),
                "covers": dom == "cover",
                "access": cat == "access",
                "media": cat == "media",
                "climate": cat == "climate",
            }.get(kind, False)

        items = [{"id": eid, "kind": "sensor", "area": e.info.area, "name": e.info.name or eid} for eid, e in ents if match(e)]
        return sorted(items, key=lambda x: x["name"]), kind in ("openings", "covers")

    def _contacts(self) -> list[dict]:
        """Door/window contacts in use: id, area, contact kind (from device_class), name."""
        with self._lock:
            ents = [(eid, e) for eid, e in self.snap.entities.items() if e.status == STATUS_INCLUDED]
        out = []
        for eid, e in ents:
            dom = e.info.domain
            if (e.category == "openings" and dom in ("binary_sensor", "sensor", "event")) or (dom == "cover" and (e.info.device_class or "") in ("garage", "gate")):
                out.append({"id": eid, "area": e.info.area, "contact": _mv.contact_kind(dom, e.info.device_class), "name": e.info.name or eid})
        return sorted(out, key=lambda x: x["name"])

    def _wall_hints(self) -> tuple[set[str], dict[str, list[str]]]:
        """Entrance doors (learned) and, per room, the neighbours with the most learned paths."""
        model = self.brain.detector.model or {}
        entrances = {e.get("door") for e in model.get("entrances", []) if e.get("door")}
        paths = self.brain.paths or {}
        areas, cells = paths.get("areas") or [], paths.get("cells") or []
        prefer = {}
        for i, a in enumerate(areas):
            row = cells[i] if i < len(cells) else []

            def n(c) -> int:  # noqa: ANN001 – a path cell is {"n": count, "s": seconds}
                return int(c.get("n") or 0) if isinstance(c, dict) else int(c or 0)

            score = {areas[j]: n(row[j] if j < len(row) else 0) + n(cells[j][i] if j < len(cells) and i < len(cells[j]) else 0) for j in range(len(areas)) if j != i}
            prefer[a] = [b for b, v in sorted(score.items(), key=lambda kv: -kv[1]) if v]
        return entrances, prefer

    def _place_contacts(self, cur: dict, floor: str, replace_placed: bool, ids: set[str] | None = None) -> dict:
        items = [c for c in self._contacts() if ids is None or c["id"] in ids]
        here = set(self._floor_areas().get(floor, [])) | {r["area"] for r in cur.get("rooms", [])}
        maps = self._maps()
        elsewhere = {k.get("entity_id") for f, mm in maps.items() if f != floor for k in mm.get("marks", [])}
        mine = [i for i in items if i["id"] not in elsewhere and (not i.get("area") or i["area"] in here)]
        entrances, prefer = self._wall_hints()
        res = _mv.place_contacts(cur, mine, entrances, prefer, replace_placed)
        res["other_floor"] = sum(1 for i in items if i.get("area") and i["area"] not in here)
        return res

    def migrate_contacts(self, floor: str) -> bool:
        """Before 0.19 placed door/window contacts were free devices – turn them into contacts on a wall (new version)."""
        key = _house.floor_key(floor)
        stored = self.store.get_obj("map", key)
        if not stored:
            return False
        contact_ids = {c["id"] for c in self._contacts()}
        old = {d["id"] for d in stored.get("devices", [])} & contact_ids
        if not old:
            return False
        cur = _clean_map(stored, self._floor_areas().get(floor, []))
        res = self._place_contacts({**cur, "devices": [d for d in cur["devices"] if d["id"] not in old]}, floor, False, old)
        new = {**cur, "marks": res["marks"], "devices": [d for d in cur["devices"] if d["id"] not in old]}
        try:
            _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
        except ValueError:
            LOG.warning("Could not move door/window contacts of %s onto walls", floor)
            return False
        self._save_map(floor, new, "migrate")
        return True

    # --- 0.27.2: blinds belong to their windows; devices with an HA area appear in their room ------------
    AUTO_KINDS = ("motion", "presence", "buttons", "lights", "access", "media", "climate")

    def _covers(self) -> list[dict]:
        """Blinds/covers in use (not garage doors or gates – those are doors on the map): id, name, area."""
        with self._lock:
            ents = [(eid, e) for eid, e in self.snap.entities.items() if e.info.domain == "cover"]
        return [{"id": eid, "name": e.info.name or eid, "area": e.info.area} for eid, e in ents if (e.info.device_class or "") not in ("garage", "gate")]

    def _link_covers(self, m: dict) -> list[dict]:
        names = {c["id"]: c["name"] for c in self._contacts()}
        with self._lock:
            area_of = {eid: e.info.area for eid, e in self.snap.entities.items() if e.info.area}
        return _housemap.link_covers(m, self._covers(), names, area_of)

    def migrate_covers(self, floor: str) -> bool:
        """Blinds placed as own devices (before 0.27.2) are attached to the nearest window; covers with the same
        name as a window contact are linked to it. Saves a new version only when something changed."""
        key = _house.floor_key(floor)
        stored = self.store.get_obj("map", key)
        if not stored:
            return False
        cur = _clean_map(stored, self._floor_areas().get(floor, []))
        attached, _kept = _housemap.attach_cover_devices(cur, {c["id"] for c in self._covers()})
        links = self._link_covers(cur)
        if not attached and not links:
            return False
        try:
            _, new = _housemap.validate_map({"floor": floor, **cur}, self._floor_areas())
        except ValueError:
            LOG.warning("Could not attach the blinds of %s to their windows", floor)
            return False
        self._save_map(floor, new, "migrate")
        return True

    def device_info(self) -> dict:
        """Name, entity, HA area, kind and state of everything placed on a map – for the info strip and the list."""
        names = self._names()
        contacts = {c["id"]: c["contact"] for c in self._contacts()}
        with self._lock:
            ents = dict(self.snap.entities)
            scanners = {c["id"]: c for c in self.scanners}
        gw_lbl = self.ble.labels(list(scanners.values()))
        gw_ids = self.ble.gateway_ids(list(scanners.values())) if self.ble.has_gw_data() else set(scanners)  # 0.51
        out = {}
        placeable = [eid for eid, e in ents.items() if e.status == STATUS_INCLUDED and (e.category in ("motion", "openings", "manual", "access", "media", "climate") or e.info.domain == "cover")]
        on_maps = [i for m in self._maps().values() for i in [d["id"] for d in m.get("devices", [])] + [k[f] for k in m.get("marks", []) for f in ("entity_id", "cover") if k.get(f)]]
        placeable += [c["id"] for c in self._covers()]  # 0.27.2: every blind can belong to a window
        placeable += [eid for eid in ents if eid.startswith("light.")]  # 0.28: lamps and LED strips
        placeable += [eid for eid in ents if eid.split(".", 1)[0] in self.THING_GROUPS]  # 0.35: media, thermostats, switches
        placeable += [o["id"] for o in self._openings(ents)]  # 0.35.2: every door or window sensor
        on_maps += [s["id"] for m in self._maps().values() for s in m.get("strips", [])]
        for eid in on_maps + list(scanners) + placeable:  # also what is not placed yet – the editor names it right away
            if eid in out:
                continue
            if eid in scanners:
                c = scanners[eid]
                out[eid] = {"name": c.get("name") or eid, "entity": eid, "area": c.get("area"), "kind": "gateway" if eid in gw_ids else "ble", "state": None, "since": None}
                continue
            if eid.startswith("ble:") and eid[4:] in gw_lbl:  # 0.25.2: a receiver placed under its ble: ID shows the HA name
                g = gw_lbl[eid[4:]]
                out[eid] = {"name": g["name"], "entity": eid, "area": g.get("area"), "kind": "gateway", "state": None, "since": None}
                continue
            e = ents.get(eid)
            st = self._states.get(eid) or {}
            out[eid] = {
                "name": names.get(eid) or (e.info.name if e else None) or eid,
                "entity": eid,
                "area": e.info.area if e else None,
                "kind": contacts.get(eid) or (e.category if e else "device"),
                "state": st.get("state"),
                "since": st.get("last_changed"),
            }
            if eid.startswith("light."):  # 0.28: lamps and LED strips glow in their colour and brightness
                out[eid].update(_light_look(st))
            if eid.startswith("cover."):  # 0.27.2: blind position (100 = open) for the window on the map
                pos = (st.get("attributes") or {}).get("current_position")
                out[eid]["pos"] = pos if isinstance(pos, (int, float)) and not isinstance(pos, bool) else (0 if st.get("state") == "closed" else 100 if st.get("state") == "open" else None)
        return out

    def place_devices(self, body: object) -> dict:
        """Put the devices of one kind into the room of their HA area on this floor's map (preview by default)."""
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor = self._floor(body.get("floor"))
        kind = body.get("kind")
        if kind == "auto":  # single devices from the list: find their kind
            ids = body.get("ids")
            if not isinstance(ids, list) or not ids or len(ids) > 50 or not all(isinstance(x, str) for x in ids):
                raise ValueError("ids: list of entity ids")
            contact_ids = {c["id"] for c in self._contacts()}
            if all(i in contact_ids for i in ids):
                return self.place_devices({**body, "kind": "openings"})
            for k in self.PLACE_KINDS:
                if k != "openings" and {i["id"] for i in self._place_items(k)[0]} & set(ids):
                    return self.place_devices({**body, "kind": k})
            raise ValueError("cannot place these devices")
        if kind not in self.PLACE_KINDS:
            raise ValueError("unknown kind")
        replace_placed = body.get("replace_placed", False) is True
        cur = self._base_map(floor, body)
        only = body.get("ids")
        if only is not None and (not isinstance(only, list) or len(only) > 200 or not all(isinstance(x, str) for x in only)):
            raise ValueError("ids: list of entity ids")
        if kind == "covers":
            links = self._link_covers(cur)
            linked = {mk.get("cover") for mk in cur.get("marks", []) if mk.get("cover")}
            res = {
                "devices": cur.get("devices", []),
                "marks": cur.get("marks", []),
                "placed": [{"id": x["cover"], "name": x["cover"]} for x in links],
                "cannot": [{"id": c["id"], "name": c["name"], "reason": "no_window"} for c in self._covers() if c["id"] not in linked and c.get("area") in set(self._floor_areas().get(floor, []))],
            }
            if body.get("preview", True) is not False or not links:
                return {"floor": floor, "kind": kind, **res, "preview": True}
            _, new = _housemap.validate_map({"floor": floor, **cur}, self._floor_areas())
            return {"floor": floor, "kind": kind, **res, "version": self._save_map(floor, new, "auto_place")}
        if kind == "openings":
            res = self._place_contacts(cur, floor, replace_placed, set(only) if only else None)
            if body.get("preview", True) is not False:
                return {"floor": floor, "kind": kind, **res, "preview": True}
            new = {**cur, "marks": res["marks"], "devices": res["devices"]}
            _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
            return {"floor": floor, "kind": kind, **res, "version": self._save_map(floor, new, "auto_place")}
        items, wall = self._place_items(kind)
        if only:
            items = [i for i in items if i["id"] in set(only)]
        here = set(self._floor_areas().get(floor, [])) | {r["area"] for r in cur.get("rooms", [])}
        maps = self._maps()
        elsewhere = {d["id"] for f, m in maps.items() if f != floor for d in m.get("devices", [])}
        mine = [i for i in items if i.get("area") in here]
        other_floor = [i for i in items if i.get("area") and i["area"] not in here]
        res = _mv.place(cur, [i for i in mine + [i for i in items if not i.get("area")] if i["id"] not in elsewhere], replace_placed, wall)
        res["cannot"] = [c for c in res["cannot"] if c["reason"] != "no_area" or c["id"] not in elsewhere]
        res["other_floor"] = len(other_floor)
        if body.get("preview", True) is not False:
            return {"floor": floor, "kind": kind, **res, "preview": True}
        new = {**cur, "devices": res["devices"]}
        _, new = _housemap.validate_map({"floor": floor, **new}, self._floor_areas())
        v = self._save_map(floor, new, "auto_place")
        return {"floor": floor, "kind": kind, **res, "version": v}

    def align_suggest(self, body: object) -> dict:
        """0.32: a proposal for the floor's align (stairs on stairs) – from the map in the editor; nothing is stored."""
        if not isinstance(body, dict):
            raise ValueError("invalid body")
        floor, m = _housemap.validate_map(body, self._floor_areas())
        maps = {**self._maps(), floor: m}
        levels = self._levels()
        return {"floor": floor, "suggest": _h3.suggest_align(maps, levels, floor), "stairs_m": _h3.stairs_offset(maps, levels, floor), "below": _h3.below(maps, levels, floor)}

    def place_counts(self, floor: object) -> dict:
        """How many devices of each kind could be placed on this floor right now (for the buttons)."""
        floor = self._floor(floor)
        out = {}
        for k in self.PLACE_KINDS:
            r = self.place_devices({"floor": floor, "kind": k, "preview": True})
            out[k] = {"place": len(r["placed"]), "cannot": len(r["cannot"])}
        return {"floor": floor, "kinds": out}

    # export / import of the whole house configuration
    def export_house(self, with_plans: bool = True) -> dict:
        floors = {}
        for floor in self._floor_areas():
            key = _house.floor_key(floor)
            m = self.store.get_obj("map", key)
            if not m:
                continue
            entry = {"map": {k: v for k, v in m.items() if k != "floor"}, "plans": {}}
            if with_plans:
                for n in range(_housemap.MAX_LAYERS):
                    fp = self.brain.floorplan_bytes(_housemap.layer_key(key, n))
                    if fp:
                        entry["plans"][str(n)] = base64.b64encode(fp[0]).decode()
            floors[floor] = entry
        return {"bifrost": __version__, "kind": "house", "created": datetime.now(UTC).isoformat(timespec="seconds"), "floors": floors, "calibration": list(self.ble.samples)}

    def import_house(self, body: object) -> dict:
        """Check everything first, then write: each floor as a new version, unknown areas kept as outside areas."""
        if not isinstance(body, dict) or body.get("kind") != "house" or not isinstance(body.get("floors"), dict):
            raise ValueError("not a Bifrost house export")
        areas = self._floor_areas()
        todo, report = [], {"floors": [], "unknown_floors": [], "unknown_areas": {}}
        for floor, entry in body["floors"].items():
            if not isinstance(floor, str) or not isinstance(entry, dict) or not isinstance(entry.get("map"), dict):
                raise ValueError("invalid floor entry")
            if floor not in areas:
                report["unknown_floors"].append(floor[:60])
                continue
            fitted, unknown = self._fit_areas(floor, entry["map"])
            _, m = _housemap.validate_map({"floor": floor, **fitted}, areas)
            plans = entry.get("plans") or {}
            if not isinstance(plans, dict) or any(k not in {str(n) for n in range(_housemap.MAX_LAYERS)} or not isinstance(v, str) for k, v in plans.items()):
                raise ValueError("invalid plans")
            for v in plans.values():
                validate_floorplan(v)  # PNG/JPEG only, size-checked – before anything is written
            todo.append((floor, m, plans))
            if unknown:
                report["unknown_areas"][floor] = unknown
        cal = body.get("calibration")
        if cal is not None and not isinstance(cal, list):
            raise ValueError("invalid calibration")
        for floor, m, plans in todo:
            self._save_map(floor, m, "import")
            for n, img in plans.items():
                self.brain.floorplan(img, _housemap.layer_key(_house.floor_key(floor), int(n)))
            report["floors"].append(floor)
        if cal:
            report["calibration"] = self.ble.import_samples(cal, set(areas))
        return report

    def set_floorplan(self, body: object) -> dict:
        if not isinstance(body, dict) or not isinstance(body.get("floor"), str) or body["floor"] not in self._floor_areas():
            raise ValueError("unknown floor")
        img = body.get("image")
        if not isinstance(img, str) or not img:
            raise ValueError("image missing")
        n = body.get("layer", 0)
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < _housemap.MAX_LAYERS:
            raise ValueError("layer: 0..3")
        self.brain.floorplan(img, _housemap.layer_key(_house.floor_key(body["floor"]), n))
        return {"ok": True, "layer": n, "key": _housemap.layer_key(_house.floor_key(body["floor"]), n)}

    def delete_floorplan(self, floor: object, layer: object = 0) -> dict:
        if not isinstance(floor, str) or floor not in self._floor_areas():
            raise ValueError("unknown floor")
        if not isinstance(layer, int) or isinstance(layer, bool) or not 0 <= layer < _housemap.MAX_LAYERS:
            raise ValueError("layer: 0..3")
        self.brain.delete_floorplan(_housemap.layer_key(_house.floor_key(floor), layer))
        return {"ok": True}
