"""0.27: data for the dashboard card `custom:bifrost-floor-card` – pure logic, no Home Assistant import.

The Bifrost app (admin) sends the map and the live dots with `bifrost_bridge/card_publish`. Every logged-in user
may read them with `bifrost_bridge/card_subscribe` (read only, like the person entities). This module checks the
shape and the size of what the app sends, so the card never gets more than it can draw.
"""

from __future__ import annotations

import json
import math
import re

MAX_BYTES = 512 * 1024
MAX_FLOORS = 8
MAX_RECTS = 240
MAX_MARKS = 120
MAX_DEVICES = 240
MAX_OPEN = 200
MAX_PEOPLE = 30
MAX_BLE = 300
MAX_STRIPS = 60  # 0.28
MAX_STRIP_PTS = 20
MAX_FURN = 120
MAX_HIDE = 200
LAMPS = ("ceiling", "pendant", "floor", "spot", "bedside", "globe")
LEVELS = ("ceiling", "wall", "floor")
FURN = (
    "kitchen", "island", "table", "sofa", "bed", "wardrobe", "desk", "bath", "shower", "wc", "sink", "mirror", "tv", "nightstand", "pool", "jacuzzi", "car",
    "sideboard", "shelf", "cupboard",  # 0.35
    "sofa_corner", "pergola",  # 0.36
    "screen",  # 0.36.4: projection screen and projector
    "monitor", "wall_display", "fireplace", "aquarium",  # 0.53: things that glow
)  # fmt: skip
OPENINGS = ("swing", "slide", "double", "gate", "tilt", "tilt_turn")  # 0.35: windows open like doors, or tilt
DEV_KINDS = ("scanner", "sensor", "ble", "thing")  # 0.35: thing = media player, thermostat, blind, switch
PRESET_IDS = ("neon", "white", "grey")  # 0.40
SHADOW_IDS = ("off", "soft", "strong")  # 0.40
ICON_STYLE_IDS = ("auto", "chip", "bubble", "drop", "clay", "cube")  # 0.44: same list as housemap.ICON_STYLES
MAP_STYLE_IDS = ("standard", "clay", "diorama")  # 0.48: same list as housemap.MAP_STYLES
LEGACY_STYLE_IDS = ("signal", "glass", "aurora", "glas", "modell", "stockwerke", "rueckblick")  # 0.48: old names mean "standard"
STATUS_IDS = ("people", "temp", "hum", "light", "motion", "open", "media", "air", "power", "blinds")  # 0.45: housemap.STATUS_KEYS
COLOR_KEYS = ("walls", "floors", "doors", "windows", "outside", "furniture", "stairs", "glow", "motion", "people", "pergola")  # 0.36.6: pergola
_HEX = re.compile(r"^#[0-9a-f]{6}$")
COORD = (-100.0, 200.0)
_ENTITY = re.compile(r"^[a-z_]+\.[a-z0-9_]{1,120}$")
_DEV_ID = re.compile(r"^(?:[a-z_]+\.[a-z0-9_]+|dev:[A-Za-z0-9_-]{1,64}|ble:[0-9A-F:]{2,40})$")
_WORD = re.compile(r"^[a-z_]{1,20}$")
GROUPS = ("personal", "entertainment", "tags", "health", "household", "sensors", "mobility", "unknown")


class CardDataError(ValueError):
    """The app sent something the card cannot use."""


def _s(v: object, n: int = 60) -> str:
    if not isinstance(v, str):
        raise CardDataError("text expected")
    return v[:n]


def _f(v: object, lo: float = COORD[0], hi: float = COORD[1]) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise CardDataError("number expected")
    return round(min(hi, max(lo, float(v))), 2)


def _list(v: object, n: int) -> list:
    if v is None:
        return []
    if not isinstance(v, list):
        raise CardDataError("list expected")
    return v[:n]


def _rect(q: object) -> list[float]:
    if not (isinstance(q, list) and len(q) == 4):
        raise CardDataError("rectangle [x, y, w, h] expected")
    return [_f(q[0]), _f(q[1]), _f(q[2], 0.01, 200), _f(q[3], 0.01, 200)]


def _word(v: object, allowed: tuple[str, ...] | None = None) -> str | None:
    if v is None:
        return None
    if not isinstance(v, str) or not _WORD.match(v) or (allowed and v not in allowed):
        raise CardDataError("unknown word")
    return v


def _mark(m: object) -> dict:
    if not isinstance(m, dict) or m.get("kind") not in ("door", "window"):
        raise CardDataError("mark: door or window")
    out: dict = {"kind": m["kind"], "x": _f(m.get("x")), "y": _f(m.get("y"))}
    if m.get("r") in (45, 90, 135):
        out["r"] = m["r"]
    for key, allowed in (("opening", OPENINGS), ("hinge", ("left", "right")), ("swing", ("in", "out")), ("contact", ("door", "garage_door", "window", "opening")), ("side", ("a", "b"))):
        w = _word(m.get(key), allowed)
        if w:
            out[key] = w
    if m.get("tall") is True and out["kind"] == "window":  # 0.35.1: floor-length window
        out["tall"] = True
    if m.get("len") is not None:
        out["len"] = _f(m["len"], 0.4, 6)  # width in metres, as the app checks it
    for key in ("entity_id", "cover"):  # cover (0.27.2): the blind that belongs to this window or door
        eid = m.get(key)
        if eid is not None:
            if not isinstance(eid, str) or not _ENTITY.match(eid) or (key == "cover" and not eid.startswith("cover.")):
                raise CardDataError("invalid entity id")
            out[key] = eid
    return out


def _floor(f: object) -> dict:
    if not isinstance(f, dict):
        raise CardDataError("floor: object expected")
    rooms, n = [], 0
    for r in _list(f.get("rooms"), MAX_RECTS):
        if not isinstance(r, dict):
            raise CardDataError("room: object expected")
        rects = [_rect(q) for q in _list(r.get("rects"), 16)]
        n += len(rects)
        if not rects or n > MAX_RECTS:
            continue
        room = {"area": _s(r.get("area")), "rects": rects}
        if r.get("outside") is True:
            room["outside"] = True
        for key in ("temp", "hum"):  # 0.35.1: the owner's sensors for this room
            v = r.get(key)
            if isinstance(v, str) and (v == "none" or _ENTITY.match(v)):  # 0.36.6: "none" = show nothing
                room[key] = v
        vals = [v for v in _list(r.get("values"), 6) if isinstance(v, str) and _ENTITY.match(v)]
        if vals:
            room["values"] = vals
        st = r.get("status")  # 0.45: up to 3 values in the status line of the room
        if isinstance(st, list):
            room["status"] = list(dict.fromkeys(k for k in st[:3] if isinstance(k, str) and k in STATUS_IDS))
        rooms.append(room)
    devices = []
    for d in _list(f.get("devices"), MAX_DEVICES):
        if not isinstance(d, dict) or d.get("kind") not in DEV_KINDS or not isinstance(d.get("id"), str) or not _DEV_ID.match(d["id"]):
            raise CardDataError("device: id and kind expected")
        dev = {"id": d["id"], "kind": d["kind"], "x": _f(d.get("x")), "y": _f(d.get("y"))}
        lamp = _word(d.get("lamp"), LAMPS) if d["id"].startswith("light.") else None
        if lamp:
            dev["lamp"] = lamp
        _glow(d, dev)
        devices.append(dev)
    strips = []
    for s in _list(f.get("strips"), MAX_STRIPS):
        if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not _ENTITY.match(s["id"]) or not s["id"].startswith("light."):
            raise CardDataError("LED strip: a light entity id")
        pts = _list(s.get("pts"), MAX_STRIP_PTS)
        if len(pts) < 2 or not all(isinstance(p, list) and len(p) == 2 for p in pts):
            raise CardDataError("LED strip: 2 or more points [x, y]")
        st = {"id": s["id"], "pts": [[_f(p[0]), _f(p[1])] for p in pts], "level": _word(s.get("level"), LEVELS) or "ceiling"}
        if s.get("style") == "spots":
            st["style"] = "spots"
            lamp = _word(s.get("lamp"), LAMPS) if isinstance(s.get("lamp"), str) and s.get("lamp") in LAMPS else None
            if lamp:
                st["lamp"] = lamp
        _glow(s, st)
        strips.append(st)
    furniture = []
    for fu in _list(f.get("furniture"), MAX_FURN):
        if not isinstance(fu, dict):
            raise CardDataError("furniture: object expected")
        kind = _word(fu.get("kind"), FURN)
        if kind:
            item = {"kind": kind, "r": _rect(fu.get("r"))}
            link = fu.get("link")
            if isinstance(link, str) and _ENTITY.match(link) and link.split(".")[0] in _LINK_DOMS:
                item["link"] = link
            _furn_extra(fu, item)
            furniture.append(item)
    hide = []
    for eid in _list(f.get("hide"), MAX_HIDE):
        if isinstance(eid, str) and _ENTITY.match(eid) and eid not in hide:
            hide.append(eid)
    opens = []
    for p in _list(f.get("open"), MAX_OPEN):
        if not (isinstance(p, list) and len(p) == 4):
            raise CardDataError("open wall: [x1, y1, x2, y2]")
        opens.append([_f(v) for v in p])
    al = f.get("align") if isinstance(f.get("align"), dict) else {}
    level = f.get("level")
    out = {
        "name": _s(f.get("name")),
        "level": level if isinstance(level, int) and not isinstance(level, bool) and -10 <= level <= 50 else None,
        "w": _f(f.get("w"), 1, 200),
        "h": _f(f.get("h"), 1, 200),
        "rooms": rooms,
        "stairs": [_rect(q) for q in _list(f.get("stairs"), 40)],
        "marks": [_mark(m) for m in _list(f.get("marks"), MAX_MARKS)],
        "devices": devices,
        "strips": strips,
        "furniture": furniture,
        "hide": hide,
        "open": opens,
        "walls": [[_f(v) for v in g] for g in _list(f.get("walls"), 120) if isinstance(g, list) and len(g) == 4],  # 0.36.1
        "align": {
            "turn": al.get("turn") if al.get("turn") in (0, 90, 180, 270) else 0,
            "dx": _f(al.get("dx", 0), -80, 80),
            "dy": _f(al.get("dy", 0), -80, 80),
            **{
                k: round(min(2.0, max(0.5, float(al[k]))), 4)
                for k in ("scale", "scale_x", "scale_y")
                if isinstance(al.get(k), (int, float)) and not isinstance(al.get(k), bool) and math.isfinite(al[k])
            },  # 0.36.1
        },
    }
    if f.get("outside_only") is True:
        out["outside_only"] = True
    holes = []
    for o in _list(f.get("floor_open"), 20):  # 0.51: stair hole or open space – no floor there
        if not isinstance(o, dict) or o.get("kind") not in ("stair", "open"):
            raise CardDataError("floor opening: {rect, kind stair|open}")
        holes.append({"rect": _rect(o.get("rect")), "kind": o["kind"]})
    if holes:
        out["floor_open"] = holes
    for key, lo, hi in (("height_m", 1.8, 8.0), ("elevation_m", -20.0, 60.0)):  # 0.35: real wall height
        if f.get(key) is not None:
            out[key] = _f(f[key], lo, hi)
    info = []
    for it in _list(f.get("stair_info"), len(out["stairs"])):
        row: dict = {}
        if isinstance(it, dict):
            if it.get("dir") in ("up", "down"):
                row["dir"] = it["dir"]
            if it.get("link") is True:
                row["link"] = True
            pts = _list(it.get("path"), 6)
            if len(pts) >= 2 and all(isinstance(p, list) and len(p) == 2 for p in pts):
                row["path"] = [[_f(p[0]), _f(p[1])] for p in pts]
            if it.get("w") is not None:
                row["w"] = _f(it["w"], 0.5, 4)
        info.append(row)
    if any(info):
        out["stair_info"] = info
    return out


_LINK_DOMS = ("light", "media_player", "switch", "device_tracker", "binary_sensor", "input_boolean", "fan", "select", "sensor", "climate")  # 0.36.4; 0.53: climate for a fireplace


def _furn_extra(fu: dict, item: dict) -> None:
    """0.36: corner sofa, pergola (roof, side blinds, height) and pool values – as the app checks them."""
    if fu.get("back") in (0, 1, 2, 3) and not isinstance(fu.get("back"), bool):  # 0.36.8: side at the wall after a turn
        item["back"] = fu["back"]
    if item["kind"] in ("kitchen", "island"):  # 0.37: hob and sink, as the app checks them
        for key in ("hob", "sink"):
            if isinstance(fu.get(key), bool):
                item[key] = fu[key]
    if item["kind"] == "sofa_corner":
        if fu.get("turn") in (1, 2, 3) and not isinstance(fu.get("turn"), bool):
            item["turn"] = fu["turn"]
        if fu.get("mirror") is True:
            item["mirror"] = True
        if fu.get("depth") is not None:
            item["depth"] = _f(fu["depth"], 0.5, 1.5)
    if item["kind"] == "pergola":
        roof = fu.get("roof")
        if isinstance(roof, str) and _ENTITY.match(roof) and roof.startswith("cover."):
            item["roof"] = roof
        sides = fu.get("sides") if isinstance(fu.get("sides"), dict) else {}
        ok = {k: v for k, v in sides.items() if k in ("top", "right", "bottom", "left") and isinstance(v, str) and _ENTITY.match(v) and v.startswith("cover.")}
        if ok:
            item["sides"] = ok
        if fu.get("height") is not None:
            item["height"] = _f(fu["height"], 2, 4)
    if item["kind"] == "screen" and fu.get("throw") is not None:  # 0.36.4: projector distance
        item["throw"] = _f(fu["throw"], 1, 10)
    if item["kind"] in ("pool", "jacuzzi"):
        # 0.36.4: heating and cover, as the app checks them
        for key, doms in (("heat", ("switch", "binary_sensor", "climate", "water_heater", "input_boolean", "select", "sensor")), ("cover", ("cover", "binary_sensor", "switch", "input_boolean"))):
            v = fu.get(key)
            if isinstance(v, str) and _ENTITY.match(v) and v.split(".")[0] in doms:
                item[key] = v
        vals = [v for v in _list(fu.get("values"), 6) if isinstance(v, str) and _ENTITY.match(v)]
        if vals:
            item["values"] = vals


def _glow(d: dict, out: dict) -> None:
    """0.35: glow radius (m) and strength (%) of a lamp, as the app checks it."""
    if d.get("glow_r") is not None:
        out["glow_r"] = _f(d["glow_r"], 0.5, 8)
    if d.get("glow_p") is not None:
        out["glow_p"] = round(_f(d["glow_p"], 10, 200))


_WEATHER = {
    "weather": ("weather",),
    "lux": ("sensor",),
    "radiation": ("sensor",),
    "pv": ("sensor",),
    "rain": ("sensor", "binary_sensor"),
    "hail": ("sensor", "binary_sensor"),
    "wind": ("sensor",),
    "temp": ("sensor",),
}


def _colors(c: object) -> dict | None:
    if not isinstance(c, dict):
        return None
    out = {}
    for scheme in ("light", "dark"):
        part = c.get(scheme)
        if isinstance(part, dict):
            out[scheme] = {k: v for k, v in part.items() if k in COLOR_KEYS and isinstance(v, str) and _HEX.match(v)}
    if c.get("preset") in PRESET_IDS:
        out["preset"] = c["preset"]  # 0.40: the map preset (neon, white, grey)
    if c.get("shadow") in SHADOW_IDS:
        out["shadow"] = c["shadow"]  # 0.40: soft shadows (off, soft, strong)
    if c.get("icon_style") in ICON_STYLE_IDS:
        out["icon_style"] = c["icon_style"]  # 0.44: how devices and people look
    if c.get("map_style") in MAP_STYLE_IDS:
        out["map_style"] = c["map_style"]  # 0.45: the form of the map
    elif c.get("map_style") in LEGACY_STYLE_IDS:
        out["map_style"] = "standard"  # 0.48
    return out or None


def clean_map(m: object) -> dict:
    if not isinstance(m, dict):
        raise CardDataError("map: object expected")
    prot = m.get("protection")
    if prot is not None and (not isinstance(prot, str) or not _ENTITY.match(prot)):
        raise CardDataError("protection: entity id expected")
    out = {"v": 1, "ts": _s(m.get("ts") or "", 40), "protection": prot, "floors": [_floor(f) for f in _list(m.get("floors"), MAX_FLOORS)]}
    cols = _colors(m.get("colors"))
    if cols:
        out["colors"] = cols
    if m.get("lang") in ("de", "en"):
        out["lang"] = m["lang"]  # 0.48: the language of the app
    w = m.get("weather")  # 0.36.4: weather and outdoor light entities, as the app checks them
    if isinstance(w, dict):
        ok = {k: v for k, v in w.items() if k in _WEATHER and isinstance(v, str) and _ENTITY.match(v) and v.split(".")[0] in _WEATHER[k]}
        if ok:
            out["weather"] = ok
    return out


def clean_live(v: object) -> dict:
    if not isinstance(v, dict):
        raise CardDataError("live: object expected")
    people = []
    for p in _list(v.get("people"), MAX_PEOPLE):
        if not isinstance(p, dict):
            raise CardDataError("person: object expected")
        row: dict = {"name": _s(p.get("name"), 40), "place": "room" if p.get("place") == "room" else "house", "dev": _word(p.get("dev")) or "phone"}
        for key in ("floor", "area"):
            if isinstance(p.get(key), str):
                row[key] = p[key][:60]
        if p.get("x") is not None and p.get("y") is not None:
            row["x"], row["y"] = _f(p["x"]), _f(p["y"])
        people.append(row)
    ble = []
    for b in _list(v.get("ble"), MAX_BLE):
        if not isinstance(b, dict):
            raise CardDataError("device: object expected")
        g = b.get("group") if b.get("group") in GROUPS else "unknown"
        ble.append({"floor": _s(b.get("floor") or ""), "x": _f(b.get("x")), "y": _f(b.get("y")), "icon": _word(b.get("icon")) or "bt", "group": g, "name": _s(b.get("name") or "", 40)})
    visitors = []  # 0.37: visitors at the entrance they used
    for x in _list(v.get("visitors"), 6):
        if isinstance(x, dict):
            door = x.get("door") if isinstance(x.get("door"), str) and _ENTITY.match(x.get("door") or "") else ""
            visitors.append({"name": _s(x.get("name") or "", 40), "door": door})
    return {"ts": _s(v.get("ts") or "", 40), "people": people, "ble": ble, "visitors": visitors}


def accept(msg: dict) -> dict:
    """Check a card_publish message. Returns {map?, live?}; raises CardDataError."""
    if len(json.dumps(msg, separators=(",", ":"), default=str)) > MAX_BYTES:
        raise CardDataError("message too large")
    out: dict = {}
    if msg.get("map") is not None:
        out["map"] = clean_map(msg["map"])
    if msg.get("live") is not None:
        out["live"] = clean_live(msg["live"])
    if not out:
        raise CardDataError("map or live expected")
    return out
