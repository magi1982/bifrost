"""House map 2.0 (0.11) – rooms drawn as rectangles in metres, stairs, doors/windows and placed devices.

One map per floor. Everything is in metres from the floor's top-left corner (0.1 m precision):

* rooms – an HA area made of one or more rectangles (an L-shaped hall is two touching rectangles);
* stairs – rectangles that connect this floor with the one above or below;
* marks – doors and windows as points on a wall, optionally bound to a sensor;
* devices – Bluetooth scanners (Shellys …), sensors and Bluetooth devices placed exactly; used later for
  positions (fingerprints / triangulation) and drawn on the live map.

The old 36×24 cell layout (0.9) is converted once into rectangles (one cell = 0.5 m).
"""

from __future__ import annotations

import math
import re

MIN_SIZE, MAX_SIZE = 2.0, 80.0  # floor width/height in metres
DEFAULT_W, DEFAULT_H = 18.0, 12.0
CELL_M = 0.5  # one cell of the 0.9 grid
MAX_RECTS = 240
MAX_MARKS = 120
MAX_DEVICES = 240
MARK_KINDS = ("door", "window")
MAX_HULL = 40
MAX_ZONES = 30
MAX_LAYERS = 4  # floor plan pictures per floor
OUTSIDE_NAME = re.compile(r"^[\w äöüÄÖÜéèàçÉÈÀß.,'()&/+-]{1,40}$")
DEVICE_KINDS = ("scanner", "sensor", "ble", "thing")  # 0.35: thing = media player, thermostat, blind, switch
OPENINGS = ("swing", "slide", "double", "gate", "tilt", "tilt_turn")  # 0.27: how a door opens; 0.35: windows too
DOOR_ONLY, WINDOW_ONLY = ("gate",), ("tilt", "tilt_turn")
GLOW_R, GLOW_P = (0.5, 8.0), (10, 200)  # 0.35: glow radius (m) and strength (%) of a lamp
STAIR_DIRS = ("up", "down")
MAX_STAIR_PTS = 6
STAIR_W = (0.5, 4.0)
HINGES, SWINGS = ("left", "right"), ("in", "out")
TURNS = (0, 90, 180, 270)
MAX_OPEN = 200  # open wall pieces per floor
MAX_FLOOR_OPEN = 20  # 0.51: floor openings per floor (stair hole, gallery, open space)
FLOOR_OPEN_KINDS = ("stair", "open")
ALIGN_MAX = 80.0
NO_ALIGN = {"turn": 0, "dx": 0.0, "dy": 0.0}
ELEVATION = (-20.0, 60.0)  # 0.32: floor above the reference in metres
HEIGHT = (1.8, 8.0)  # 0.32: clear height of a floor in metres
MOUNTS = ("ceiling", "wall")  # 0.32: how a motion sensor is mounted
RANGE = (1.0, 20.0)
# 0.28: lamps, LED strips, furniture and lights that are not shown on the map
LAMP_KINDS = ("ceiling", "pendant", "floor", "spot", "bedside", "globe")  # 0.29: bedside lamp; 0.52: globe floor lamp
STRIP_LEVELS = ("ceiling", "wall", "floor")
FURN_KINDS = (
    "kitchen", "island", "table", "sofa", "bed", "wardrobe", "desk", "bath", "shower", "wc", "sink", "mirror", "tv", "nightstand", "pool", "jacuzzi", "car",
    "sideboard", "shelf", "cupboard",  # 0.35: low and tall cupboards
    "sofa_corner", "pergola",  # 0.36: corner sofa (L), pergola with louvred roof and side blinds
    "screen",  # 0.36.4: a projection screen with its projector at the ceiling
    "monitor", "wall_display", "fireplace", "aquarium",  # 0.53: things that glow
)  # fmt: skip
PERGOLA_SIDES = ("top", "right", "bottom", "left")
_FURN_VAL = re.compile(r"^(?:sensor|binary_sensor|cover|number|input_number|switch|climate|water_heater)\.[a-z0-9_]{1,120}$")
# 0.29: furniture with a device; 0.31: pool and jacuzzi with their pump, a parking space with the car
_PUMP = ("switch", "binary_sensor", "input_boolean", "fan", "select", "sensor")  # 0.36.4: also Vistapool (select, status or power sensor)  # 0.36.4: filter / pump of pool or jacuzzi
_SCREEN = ("media_player", "switch", "binary_sensor", "input_boolean")  # 0.36.4: what switches the projector on
_GLOW = ("media_player", "switch", "binary_sensor", "input_boolean", "sensor", "light", "climate")  # 0.53: what shows that a screen, a fire or a tank is on
FURN_LINK = {
    "mirror": ("light",),
    "tv": ("media_player",),
    "nightstand": ("light",),
    "pool": _PUMP,
    "jacuzzi": _PUMP,
    "car": ("device_tracker", "binary_sensor"),
    "screen": _SCREEN,
    "monitor": _GLOW,
    "wall_display": _GLOW,
    "fireplace": _GLOW,
    "aquarium": _GLOW,
}
MAX_STRIPS = 60
MAX_STRIP_PTS = 20
MAX_FURN = 120
MAX_HIDE = 200
_LIGHT = re.compile(r"^light\.[a-z0-9_]{1,120}$")
_ID = re.compile(r"^(?:[a-z_]+\.[a-z0-9_]+|dev:[A-Za-z0-9_-]{1,64}|ble:[0-9A-F:]{2,40})$")


def _num(v: object, lo: float, hi: float, what: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:  # noqa: PLR0124 (NaN check)
        raise ValueError(f"{what}: number expected")
    if not lo <= v <= hi:
        raise ValueError(f"{what}: out of range")
    return round(float(v), 2)  # centimetres: the drawing grid is 0.25 m


def _rect(r: object, w: float, h: float) -> list[float]:
    if not (isinstance(r, list) and len(r) == 4):
        raise ValueError("rectangle: [x, y, w, h]")
    x, y = _num(r[0], 0, w, "x"), _num(r[1], 0, h, "y")
    rw, rh = _num(r[2], 0.1, w, "width"), _num(r[3], 0.1, h, "height")
    if x + rw > w + 0.05 or y + rh > h + 0.05:
        raise ValueError("rectangle outside the floor")
    return [x, y, rw, rh]


def validate_map(body: object, floor_areas: dict[str, list[str]]) -> tuple[str, dict]:  # noqa: C901
    """Check a map sent by the UI. Raises ValueError with a short reason.

    Inside rooms must be HA areas of this floor. Outside areas (terrace, pool …) may be any HA area or a free name.
    """
    if not isinstance(body, dict):
        raise ValueError("invalid body")
    floor = body.get("floor")
    if not isinstance(floor, str) or floor not in floor_areas:
        raise ValueError("unknown floor")
    w, h = _num(body.get("w", DEFAULT_W), MIN_SIZE, MAX_SIZE, "floor width"), _num(body.get("h", DEFAULT_H), MIN_SIZE, MAX_SIZE, "floor height")
    rooms_in, stairs_in = body.get("rooms") or [], body.get("stairs") or []
    marks_in, devs_in = body.get("marks") or [], body.get("devices") or []
    hull_in, layers_in, zones_in = body.get("hull") or [], body.get("layers") or [], body.get("zones") or []
    strips_in, furn_in, hide_in = body.get("strips") or [], body.get("furniture") or [], body.get("hide") or []
    if not all(isinstance(x, list) for x in (rooms_in, stairs_in, marks_in, devs_in, hull_in, layers_in, zones_in, strips_in, furn_in, hide_in)):
        raise ValueError("rooms, stairs, marks, devices, hull, layers, strips, furniture and hide must be lists")
    all_areas = {a for v in floor_areas.values() for a in v}
    rooms: list[dict] = []
    seen: set[str] = set()
    n = 0
    for r in rooms_in:
        outside = isinstance(r, dict) and r.get("outside") is True
        name = r.get("area") if isinstance(r, dict) else None
        ok = isinstance(name, str) and (name in floor_areas[floor] or (outside and (name in all_areas or OUTSIDE_NAME.match(name))))
        if not ok or name in seen:
            raise ValueError("unknown or duplicate area")
        rects = r.get("rects")
        if not isinstance(rects, list) or not rects:
            raise ValueError("room without rectangles")
        n += len(rects)
        if n > MAX_RECTS:
            raise ValueError(f"at most {MAX_RECTS} rectangles")
        seen.add(r["area"])
        room = {"area": r["area"], "rects": [_rect(x, w, h) for x in rects]}
        if outside:
            room["outside"] = True
        elif r.get("transition") is True:  # 0.33: garage, porch, conservatory – the way into the house, not living space
            room["transition"] = True
        _room_values(r, room)
        rooms.append(room)
    if n + len(stairs_in) > MAX_RECTS:
        raise ValueError(f"at most {MAX_RECTS} rectangles")
    stairs = [_rect(x, w, h) for x in stairs_in]
    if len(hull_in) > MAX_HULL:
        raise ValueError(f"at most {MAX_HULL} hull rectangles")
    hull = [_rect(x, w, h) for x in hull_in]
    if len(zones_in) > MAX_ZONES:
        raise ValueError(f"at most {MAX_ZONES} zones")
    zones, znames = [], set()
    for z in zones_in:
        if not isinstance(z, dict) or not isinstance(z.get("name"), str) or not OUTSIDE_NAME.match(z["name"]) or z["name"] in znames:
            raise ValueError("zone: unique name (letters, digits, max. 40)")
        rects = z.get("rects")
        if not isinstance(rects, list) or not 1 <= len(rects) <= 8:
            raise ValueError("zone: 1–8 rectangles")
        znames.add(z["name"])
        zones.append({"name": z["name"], "rects": [_rect(x, w, h) for x in rects]})
    if len(layers_in) > MAX_LAYERS:
        raise ValueError(f"at most {MAX_LAYERS} floor plan pictures")
    layers, nums = [], set()
    for lay in layers_in:
        if not isinstance(lay, dict) or not isinstance(lay.get("n"), int) or isinstance(lay.get("n"), bool) or not 0 <= lay["n"] < MAX_LAYERS or lay["n"] in nums:
            raise ValueError("layer: n 0..3, once")
        nums.add(lay["n"])
        layers.append(
            {
                "n": lay["n"],
                "x": _num(lay.get("x", 0), -MAX_SIZE, MAX_SIZE, "x"),
                "y": _num(lay.get("y", 0), -MAX_SIZE, MAX_SIZE, "y"),
                "w": _num(lay.get("w", w), 0.5, 4 * MAX_SIZE, "width"),
                "rot": _num(lay.get("rot", 0), -180, 180, "rotation"),
                "op": _num(lay.get("op", 0.5), 0, 1, "opacity"),
            }
        )
    if len(marks_in) > MAX_MARKS:
        raise ValueError(f"at most {MAX_MARKS} doors and windows")
    marks = []
    for m in marks_in:
        if not isinstance(m, dict) or m.get("kind") not in MARK_KINDS:
            raise ValueError("mark: door or window")
        item = {"kind": m["kind"], "x": _num(m.get("x"), 0, w, "x"), "y": _num(m.get("y"), 0, h, "y")}
        if m.get("contact") is not None:
            if m.get("contact") not in ("door", "garage_door", "window", "opening"):
                raise ValueError("contact: door, garage_door, window or opening")
            item["contact"] = m["contact"]
        if m.get("r") not in (None, 0):
            if m.get("r") not in (45, 90, 135):
                raise ValueError("door/window direction: 0, 45, 90 or 135")
            item["r"] = m["r"]
        for key, allowed in (("opening", OPENINGS), ("hinge", HINGES), ("swing", SWINGS)):
            if m.get(key) is not None:
                if m[key] not in allowed:
                    raise ValueError(f"{key}: {', '.join(allowed)}")
                item[key] = m[key]
        if item.get("opening") in (WINDOW_ONLY if m["kind"] == "door" else DOOR_ONLY):
            raise ValueError("opening: tilt is for windows, gate for doors")
        if m.get("tall") is not None:  # 0.35.1: a floor-length window (French window)
            if m["tall"] is not True or m["kind"] != "window":
                raise ValueError("tall: true, only for a window")
            item["tall"] = True
        if m.get("side") is not None:  # 0.35: which side of the wall is outside (a = left of the line, b = right)
            if m["side"] not in ("a", "b"):
                raise ValueError("side: a or b")
            item["side"] = m["side"]
        if m.get("role") is not None:  # 0.35: the owner's role of this door (overrides the learned one)
            if m["role"] not in ("entrance", "inside_only"):
                raise ValueError("role: entrance or inside_only")
            item["role"] = m["role"]
        if m.get("len") is not None:
            item["len"] = _num(m.get("len"), *MARK_LEN, "width")
        if m.get("cover") is not None:  # 0.27.2: the blind/cover that belongs to this window or door
            if not isinstance(m["cover"], str) or not _COVER.match(m["cover"]):
                raise ValueError("cover: a cover entity id")
            item["cover"] = m["cover"]
        eid = m.get("entity_id")
        if eid is not None:
            if not isinstance(eid, str) or len(eid) > 120 or not _ID.match(eid):
                raise ValueError("invalid entity id")
            item["entity_id"] = eid
        marks.append(item)
    if len(devs_in) > MAX_DEVICES:
        raise ValueError(f"at most {MAX_DEVICES} devices")
    devices, ids = [], set()
    for d in devs_in:
        if not isinstance(d, dict) or d.get("kind") not in DEVICE_KINDS:
            raise ValueError("device: scanner, sensor or ble")
        did = d.get("id")
        if not isinstance(did, str) or len(did) > 120 or not _ID.match(did) or did in ids:
            raise ValueError("invalid or duplicate device id")
        ids.add(did)
        dev = {"id": did, "kind": d["kind"], "x": _num(d.get("x"), 0, w, "x"), "y": _num(d.get("y"), 0, h, "y")}
        if d.get("lamp") is not None:  # 0.28: what kind of lamp a light is
            if not _LIGHT.match(did) or d["lamp"] not in LAMP_KINDS:
                raise ValueError(f"lamp: a light with {', '.join(LAMP_KINDS)}")
            dev["lamp"] = d["lamp"]
        if _LIGHT.match(did):
            _glow(d, dev)
        if d["kind"] == "thing" and not _THING.match(did):
            raise ValueError("thing: a media player, climate, cover, switch or fan")
        if d.get("mount") is not None:  # 0.32: coverage of a motion sensor – ceiling circle or wall cone
            if d["kind"] != "sensor" or d["mount"] not in MOUNTS:
                raise ValueError("mount: ceiling or wall, only for a sensor")
            dev["mount"] = d["mount"]
            if d.get("range") is not None:
                dev["range"] = _num(d.get("range"), *RANGE, "range")
            if d["mount"] == "wall":
                dev["dir"] = int(_num(d.get("dir", 0), 0, 359, "direction"))
                dev["angle"] = int(_num(d.get("angle", 100), 30, 180, "angle"))
        devices.append(dev)
    strips, sids = _strips(strips_in, w, h, ids)
    stair_info = _stair_info(body.get("stair_info"), len(stairs), w, h, set(floor_areas))
    out = {"w": w, "h": h, "rooms": rooms, "stairs": stairs, "marks": marks, "devices": devices, "hull": hull, "layers": layers, "zones": zones}
    out["strips"] = strips
    if any(stair_info):
        out["stair_info"] = stair_info
    out["furniture"] = _furniture(furn_in, w, h)
    out["hide"] = _hide(hide_in, ids | sids)
    out["align"] = validate_align(body.get("align"))
    out["open"] = clean_open(out, validate_open(body.get("open"), w, h))
    iw = _inner_walls(body.get("walls"), w, h)
    if iw:
        out["walls"] = iw
    for key, lim in (("elevation_m", ELEVATION), ("height_m", HEIGHT)):  # 0.32: one 3D house
        if body.get(key) is not None:
            out[key] = _num(body.get(key), *lim, key.split("_")[0])
    if body.get("floor_open") is not None:  # 0.51: stored (also an empty list) = the owner's choice; missing = automatic
        out["floor_open"] = validate_floor_open(body.get("floor_open"), w, h)
    return floor, out


def validate_floor_open(items: object, w: float, h: float) -> list[dict]:
    """0.51: floor openings – a stair hole or an open space (gallery) without a floor: [{rect: [x, y, w, h], kind}]."""
    if not isinstance(items, list) or len(items) > MAX_FLOOR_OPEN:
        raise ValueError(f"floor openings: at most {MAX_FLOOR_OPEN}")
    out = []
    for it in items:
        if not isinstance(it, dict):
            raise ValueError("floor opening: object expected")
        kind = it.get("kind", "open")
        if kind not in FLOOR_OPEN_KINDS:
            raise ValueError("floor opening: stair or open")
        q = _rect(it.get("rect"), w, h)
        if q[2] < 0.3 or q[3] < 0.3:
            raise ValueError("floor opening: at least 0.3 m")
        out.append({"rect": q, "kind": kind})
    return out


# --- 0.51: floor openings from the stairs -----------------------------------------------------------
def _bb(m: dict) -> tuple[float, float, float, float]:
    """The box of all rooms of a floor (same rule as the app and the card: hmBB)."""
    rs = [q for r in m.get("rooms") or [] for q in r.get("rects") or []]
    if not rs:
        return 0.0, 0.0, float(m.get("w") or 1), float(m.get("h") or 1)
    return min(q[0] for q in rs), min(q[1] for q in rs), max(q[0] + q[2] for q in rs), max(q[1] + q[3] for q in rs)


def _scales(al: dict) -> tuple[float, float]:
    s = al.get("scale") or 1
    return float(al.get("scale_x") or s), float(al.get("scale_y") or s)


def to_frame(m: dict, x: float, y: float) -> tuple[float, float]:
    """A point of a floor in the house frame (hmTrn in the app)."""
    al = m.get("align") or NO_ALIGN
    x0, y0, x1, y1 = _bb(m)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sx, sy = _scales(al)
    px, py = (x - cx) * sx, (y - cy) * sy
    for _ in range((int(al.get("turn") or 0) // 90) % 4):
        px, py = -py, px
    return px + cx + float(al.get("dx") or 0), py + cy + float(al.get("dy") or 0)


def from_frame(m: dict, fx: float, fy: float) -> tuple[float, float]:
    """A point of the house frame in the coordinates of a floor (hmUntrn in the app)."""
    al = m.get("align") or NO_ALIGN
    x0, y0, x1, y1 = _bb(m)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    sx, sy = _scales(al)
    px, py = fx - cx - float(al.get("dx") or 0), fy - cy - float(al.get("dy") or 0)
    for _ in range((int(al.get("turn") or 0) // 90) % 4):
        px, py = py, -px
    return px / sx + cx, py / sy + cy


def _overlap(a: list[float], b: list[float]) -> float:
    """Share of the smaller rectangle that the other one covers."""
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    small = min(a[2] * a[3], b[2] * b[3]) or 1.0
    return ix * iy / small


def auto_floor_open(floors: list[dict]) -> dict[str, list[dict]]:  # noqa: C901
    """0.51: the stair hole of each floor, found from the stairs.

    floors: [{name, level, map}]. A stair that goes up (dir up, or `to` = a higher floor) cuts a hole into the floor
    above at the same place of the house frame. A stair drawn on the upper floor that goes down is itself the hole.
    """
    by_name = {f["name"]: f for f in floors if isinstance(f.get("map"), dict) and isinstance(f.get("name"), str)}
    levels = sorted((f["level"], f["name"]) for f in by_name.values() if isinstance(f.get("level"), int) and not isinstance(f.get("level"), bool))
    out: dict[str, list[dict]] = {n: [] for n in by_name}

    def above(name: str) -> str | None:
        lv = by_name[name].get("level")
        if not isinstance(lv, int):
            return None
        higher = [n for lvl, n in levels if lvl > lv]
        return higher[0] if higher else None

    def add(name: str, rect: list[float]) -> None:
        m = by_name[name]["map"]
        w, h = float(m.get("w") or DEFAULT_W), float(m.get("h") or DEFAULT_H)
        x0, y0 = max(0.0, rect[0]), max(0.0, rect[1])
        x1, y1 = min(w, rect[0] + rect[2]), min(h, rect[1] + rect[3])
        if x1 - x0 < 0.3 or y1 - y0 < 0.3:
            return
        q = [round(x0, 2), round(y0, 2), round(x1 - x0, 2), round(y1 - y0, 2)]
        if len(out[name]) >= MAX_FLOOR_OPEN or any(_overlap(q, o["rect"]) > 0.5 for o in out[name]):
            return
        out[name].append({"rect": q, "kind": "stair", "auto": True})

    for name, f in by_name.items():
        m = f["map"]
        info = m.get("stair_info") or []
        for i, q in enumerate(m.get("stairs") or []):
            it = info[i] if i < len(info) and isinstance(info[i], dict) else {}
            to = it.get("to") if it.get("to") in by_name and it.get("to") != name else None
            lv = f.get("level")
            if to:
                lv_to = by_name[to].get("level")
                if isinstance(lv_to, int) and isinstance(lv, int) and lv_to < lv:
                    add(name, list(q))  # a stair down to a lower floor: the hole is on this floor
                    continue
                target = to
            elif it.get("dir") == "down":
                add(name, list(q))  # drawn on the upper floor: the stair itself is the hole
                continue
            else:
                target = above(name)
            if not target:
                continue
            tm = by_name[target]["map"]
            pts = [from_frame(tm, *to_frame(m, px, py)) for px, py in ((q[0], q[1]), (q[0] + q[2], q[1] + q[3]))]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            add(target, [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)])
    return out


def floor_open_of(floors: list[dict]) -> dict[str, list[dict]]:
    """0.51: the floor openings to draw and to use – the stored list of a floor, else the automatic stair holes."""
    auto = auto_floor_open(floors)
    out = {}
    for f in floors:
        m = f.get("map") or {}
        out[f["name"]] = [dict(o) for o in m["floor_open"]] if isinstance(m.get("floor_open"), list) else auto.get(f["name"], [])
    return out


def in_floor_open(opens: list[dict], x: float, y: float) -> bool:
    """0.51: a point in a floor opening (no floor there – on the stairs)."""
    return any(o["rect"][0] <= x <= o["rect"][0] + o["rect"][2] and o["rect"][1] <= y <= o["rect"][1] + o["rect"][3] for o in opens)


_COVER = re.compile(r"^cover\.[a-z0-9_]{1,120}$")
_WATER_HEAT = re.compile(r"^(?:switch|binary_sensor|climate|water_heater|input_boolean|select|sensor)\.[a-z0-9_]{1,120}$")  # 0.36.4: heating of pool or jacuzzi
_WATER_COVER = re.compile(r"^(?:cover|binary_sensor|switch|input_boolean)\.[a-z0-9_]{1,120}$")  # 0.36.4: the cover over the water
_THING = re.compile(r"^(?:media_player|climate|cover|switch|fan|water_heater|humidifier)\.[a-z0-9_]{1,120}$")


_SENSOR = re.compile(r"^(?:sensor|binary_sensor|number|input_number|climate|weather)\.[a-z0-9_]{1,120}$")
MAX_ROOM_VALUES = 6


def _room_values(r: dict, room: dict) -> None:
    """0.35.1: the owner picks the temperature and humidity of a room (a device that only gets warm is no room
    temperature) and up to 6 more values to show under the room name."""
    for key in ("temp", "hum"):
        v = r.get(key)
        if v is not None:
            if not isinstance(v, str) or not (v == "none" or _SENSOR.match(v)):  # 0.36.6: "none" = show nothing
                raise ValueError(f"{key}: a sensor entity id or none")
            room[key] = v
    vals = r.get("values")
    if vals is not None:
        if not isinstance(vals, list) or len(vals) > MAX_ROOM_VALUES or not all(isinstance(v, str) and _SENSOR.match(v) for v in vals):
            raise ValueError(f"values: at most {MAX_ROOM_VALUES} sensor entity ids")
        if vals:
            room["values"] = list(dict.fromkeys(vals))
    st = r.get("status")  # 0.45: the status line of the room (none = the default line)
    if st is not None:
        if not isinstance(st, list) or len(st) > MAX_STATUS or not all(isinstance(k, str) and k in STATUS_KEYS for k in st):
            raise ValueError(f"status: at most {MAX_STATUS} of {', '.join(STATUS_KEYS)}")
        room["status"] = list(dict.fromkeys(st))


MAX_WALLS = 120


def _inner_walls(items: object, w: float, h: float) -> list[list[float]]:
    """0.36.1: single wall pieces drawn inside rooms (a T-shaped bathroom, a partition) – [x1, y1, x2, y2], 0.2–30 m."""
    if items is None:
        return []
    if not isinstance(items, list) or len(items) > MAX_WALLS:
        raise ValueError(f"walls: at most {MAX_WALLS} wall pieces")
    out = []
    for g in items:
        if not (isinstance(g, list) and len(g) == 4):
            raise ValueError("wall: [x1, y1, x2, y2]")
        p = [_num(g[0], 0, w, "x"), _num(g[1], 0, h, "y"), _num(g[2], 0, w, "x"), _num(g[3], 0, h, "y")]
        if not 0.2 <= math.dist(p[:2], p[2:]) <= 30:
            raise ValueError("wall: 0.2–30 m long")
        out.append(p)
    return out


def _glow(d: dict, out: dict) -> None:
    """0.35: size (radius in metres) and strength (percent) of a lamp's glow; missing = default by lamp kind."""
    if d.get("glow_r") is not None:
        out["glow_r"] = _num(d["glow_r"], *GLOW_R, "glow size")
    if d.get("glow_p") is not None:
        out["glow_p"] = int(_num(d["glow_p"], *GLOW_P, "glow strength"))


def _stair_info(items: object, n: int, w: float, h: float, floors: set[str]) -> list[dict]:
    """0.35: per stair (same order as `stairs`): up or down, to which floor, connects to the floor below,
    and its walking line (2–6 points: straight runs joined by landings)."""
    if items is None:
        return [{} for _ in range(n)]
    if not isinstance(items, list) or len(items) > n:
        raise ValueError("stair_info: one entry per stair")
    out = []
    for it in items:
        if it is None or it == {}:
            out.append({})
            continue
        if not isinstance(it, dict):
            raise ValueError("stair_info: object expected")
        row: dict = {}
        if it.get("dir") is not None:
            if it["dir"] not in STAIR_DIRS:
                raise ValueError("stairs: up or down")
            row["dir"] = it["dir"]
        if it.get("to") is not None:
            if not isinstance(it["to"], str) or it["to"] not in floors:
                raise ValueError("stairs: unknown floor")
            row["to"] = it["to"]
        if it.get("link") is not None:
            if not isinstance(it["link"], bool):
                raise ValueError("stairs: link true or false")
            if it["link"]:
                row["link"] = True
        if it.get("path") is not None:
            pts = it["path"]
            if not isinstance(pts, list) or not 2 <= len(pts) <= MAX_STAIR_PTS or not all(isinstance(p, list) and len(p) == 2 for p in pts):
                raise ValueError(f"stairs: 2–{MAX_STAIR_PTS} points [x, y]")
            row["path"] = [[_num(p[0], 0, w, "x"), _num(p[1], 0, h, "y")] for p in pts]
        if it.get("w") is not None:
            row["w"] = _num(it["w"], *STAIR_W, "stair width")
        out.append(row)
    return out + [{} for _ in range(n - len(out))]


# kind words are cut out anywhere (German compounds: "Fensterkontakt", "Rollladenaktor")
_KIND_WORDS = re.compile(
    r"fensterkontakt|kontakt|contact|fenster|window|rollladen|rolladen|rollo|storen|jalousien|jalousie|raffstore|lamellen|"
    r"blinds|blind|shutter|cover|sensor|öffnung|opening|tür|tuer|door"
)
MARK_LEN = (0.4, 6.0)  # width of a door or window in metres


def _strips(items: list, w: float, h: float, device_ids: set[str]) -> tuple[list[dict], set[str]]:
    """0.28: LED strips – a light drawn as a line of 2…20 points at the ceiling, on the wall or on the floor."""
    if len(items) > MAX_STRIPS:
        raise ValueError(f"at most {MAX_STRIPS} LED strips")
    out, ids = [], set()
    for s in items:
        sid = s.get("id") if isinstance(s, dict) else None
        if not isinstance(sid, str) or not _LIGHT.match(sid) or sid in ids or sid in device_ids:
            raise ValueError("LED strip: a light that is not on the map yet")
        pts = s.get("pts")
        if not isinstance(pts, list) or not 2 <= len(pts) <= MAX_STRIP_PTS:
            raise ValueError(f"LED strip: 2–{MAX_STRIP_PTS} points")
        clean_pts = []
        for p in pts:
            if not (isinstance(p, list) and len(p) == 2):
                raise ValueError("LED strip: points [x, y]")
            clean_pts.append([_num(p[0], 0, w, "x"), _num(p[1], 0, h, "y")])
        level = s.get("level", "ceiling")
        if level not in STRIP_LEVELS:
            raise ValueError(f"LED strip height: {', '.join(STRIP_LEVELS)}")
        style = s.get("style", "line")
        if style not in ("line", "spots"):
            raise ValueError("LED strip style: line or spots")
        ids.add(sid)
        row = {"id": sid, "pts": clean_pts, "level": level, **({"style": "spots"} if style == "spots" else {})}
        if style == "spots" and s.get("lamp") is not None:  # 0.36.1: several lamps of one light (two ceiling lamps …)
            if s["lamp"] not in LAMP_KINDS:
                raise ValueError(f"lamp: {', '.join(LAMP_KINDS)}")
            row["lamp"] = s["lamp"]
        _glow(s, row)
        out.append(row)
    return out, ids


def _furniture(items: list, w: float, h: float) -> list[dict]:
    """0.28: furniture (kitchen row, island, table …) – drawing only, never part of any logic."""
    if len(items) > MAX_FURN:
        raise ValueError(f"at most {MAX_FURN} pieces of furniture")
    out = []
    for f in items:
        if not isinstance(f, dict) or f.get("kind") not in FURN_KINDS:
            raise ValueError("furniture: unknown kind")
        item = {"kind": f["kind"], "r": _rect(f.get("r"), w, h)}
        link = f.get("link")
        if link is not None:  # 0.29: the light of a mirror cabinet, the TV on a TV board
            dom = FURN_LINK.get(f["kind"])
            if not dom or not isinstance(link, str) or not re.match(rf"^({'|'.join(dom)})\.[a-z0-9_]{{1,120}}$", link):
                raise ValueError("furniture: the linked device does not fit")
            item["link"] = link
        _furn_extra(f, item)
        out.append(item)
    return out


def _furn_extra(f: dict, item: dict) -> None:
    """0.36: corner sofa (which corner, mirrored, seat depth), pergola (roof cover, a blind per side, height) and the
    extra values of a pool or jacuzzi (cover, redox, pH, water temperature …)."""
    kind = f["kind"]
    if f.get("back") is not None:  # 0.36.8: the side at the wall after a turn (0 top, 1 right, 2 bottom, 3 left)
        if f["back"] not in (0, 1, 2, 3) or isinstance(f["back"], bool):
            raise ValueError("furniture: back 0–3")
        item["back"] = f["back"]
    if kind in ("kitchen", "island"):  # 0.37: with or without a hob and a sink
        for key in ("hob", "sink"):
            if f.get(key) is not None:
                if not isinstance(f[key], bool):
                    raise ValueError(f"kitchen: {key} true or false")
                item[key] = f[key]
    if kind == "sofa_corner":
        if f.get("turn") is not None:
            if f["turn"] not in (0, 1, 2, 3) or isinstance(f["turn"], bool):
                raise ValueError("corner sofa: turn 0–3")
            if f["turn"]:
                item["turn"] = f["turn"]
        if f.get("mirror") is True:
            item["mirror"] = True
        if f.get("depth") is not None:
            item["depth"] = _num(f["depth"], 0.5, 1.5, "seat depth")
    if kind == "pergola":
        if f.get("roof") is not None:
            if not isinstance(f["roof"], str) or not _COVER.match(f["roof"]):
                raise ValueError("pergola roof: a cover entity id")
            item["roof"] = f["roof"]
        sides = f.get("sides")
        if sides is not None:
            if not isinstance(sides, dict) or not all(k in PERGOLA_SIDES and isinstance(v, str) and _COVER.match(v) for k, v in sides.items()):
                raise ValueError("pergola sides: top, right, bottom, left with a cover entity id")
            if sides:
                item["sides"] = {k: sides[k] for k in PERGOLA_SIDES if k in sides}
        if f.get("height") is not None:
            item["height"] = _num(f["height"], 2.0, 4.0, "pergola height")
    if kind == "screen" and f.get("throw") is not None:  # 0.36.4: distance from the screen to the projector at the ceiling
        item["throw"] = _num(f["throw"], 1.0, 10.0, "projector distance")
    if kind in ("pool", "jacuzzi"):  # 0.36.4: heating (a glowing heater) and the cover (open or closed)
        for key, rx in (("heat", _WATER_HEAT), ("cover", _WATER_COVER)):
            v = f.get(key)
            if v is None or v == "":
                continue
            if not isinstance(v, str) or not rx.match(v):
                raise ValueError(f"{kind} {key}: entity id does not fit")
            item[key] = v
    if kind in ("pool", "jacuzzi") and f.get("values") is not None:
        vals = f["values"]
        if not isinstance(vals, list) or len(vals) > 6 or not all(isinstance(v, str) and _FURN_VAL.match(v) for v in vals):
            raise ValueError("pool values: at most 6 entity ids")
        if vals:
            item["values"] = list(dict.fromkeys(vals))


def _hide(items: list, placed_ids: set[str]) -> list[str]:
    """0.28: lights the owner does not want on the map (not drawn, never "light on" in the card)."""
    if len(items) > MAX_HIDE:
        raise ValueError(f"at most {MAX_HIDE} hidden lights")
    out = []
    for eid in items:
        if not isinstance(eid, str) or len(eid) > 120 or not _ID.match(eid) or eid.startswith(("dev:", "ble:")):
            raise ValueError("hide: entity ids")  # 0.29: anything can be hidden, not only lights
        if eid not in out and eid not in placed_ids:
            out.append(eid)
    return out


COLOR_KEYS = ("walls", "floors", "doors", "windows", "outside", "furniture", "stairs", "glow", "motion", "people", "pergola")  # 0.36.6: pergola
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


# 0.40: map presets – one choice sets every map colour (light and dark) and the look:
# tint = each room floor in its own colour and everything in the room in a deeper tone of it (Light),
# glow = neon glow in dark mode, solid = opaque walls, simple = a calm map (no technical layers, no values,
# no weather, white pins, low thick walls in 3D). "neon" is today's look with no colours of its own.
_PRESET_COMMON_L = {"windows": "#4fb6e3", "glow": "#ffbf66", "motion": "#3aa300", "people": "#00a88a"}  # 0.42: state colours
_PRESET_COMMON_D = {"windows": "#5cc8f0", "glow": "#ffbf66", "motion": "#a6ff3b", "people": "#1de9b6"}
PRESETS = {
    "neon": {"tint": False, "glow": True, "solid": False, "simple": False, "shadow": "off", "light": {}, "dark": {}},
    "white": {
        "tint": True,
        "glow": False,
        "solid": True,
        "simple": True,
        "shadow": "soft",
        "light": {"walls": "#ffffff", "floors": "#ffffff", "outside": "#bccdbf", "furniture": "#d9dee5", "doors": "#aeb5c0", "stairs": "#aeb5c0", "pergola": "#aeb5c0", **_PRESET_COMMON_L},
        "dark": {"walls": "#e8ecf2", "floors": "#1b1f26", "outside": "#2a3a32", "furniture": "#3a4049", "doors": "#7d8594", "stairs": "#7d8594", "pergola": "#7d8594", **_PRESET_COMMON_D},
    },
    "grey": {
        "tint": False,
        "glow": False,
        "solid": True,
        "simple": True,
        "shadow": "soft",
        "light": {"walls": "#fbfbfc", "floors": "#eef0f2", "outside": "#c4cbc6", "furniture": "#d9dce1", "doors": "#b4b9c1", "stairs": "#c9cdd3", "pergola": "#b4b9c1", **_PRESET_COMMON_L},
        "dark": {"walls": "#5a5f68", "floors": "#26292e", "outside": "#2f3632", "furniture": "#3b3f46", "doors": "#6c727c", "stairs": "#4a4f57", "pergola": "#6c727c", **_PRESET_COMMON_D},
    },
}
SHADOWS = ("off", "soft", "strong")  # 0.40: soft shadows like a model house – walls, furniture and the house on the ground
# 0.44: how devices and people look on the map; "auto" follows the preset (ICON_AUTO)
ICON_STYLES = ("auto", "chip", "bubble", "drop", "clay", "cube")
ICON_AUTO = {"neon": "chip", "white": "drop", "grey": "clay"}
# 0.45: the form of the map (the look of the house), separate from the colours; 0.46 adds the 3D styles
# Diorama (strong room colours) and Clay model (matt white). The old card style "modell" stays: the 3D model in the
# colours of the preset.
# 0.48: exactly three styles – Standard (the model in the colours of the preset), Clay model and Diorama. Each one has
# a 3D view and a 2D view. Old names (signal, glass, …) still load and mean "standard".
MAP_STYLES = ("standard", "clay", "diorama")
LEGACY_MAP_STYLES = ("signal", "glass", "aurora", "glas", "modell", "stockwerke", "rueckblick")
MAP_STYLES_3D = ("diorama", "clay")
DEFAULT_MAP_STYLE = "standard"
MAP_VIEWS = ("3d", "2d")  # 0.48: card YAML view:
CARD_OPENINGS = ("cut", "shown")  # 0.48: doors and windows cut out of the wall or shown in it
# 0.46: 3D view options (card YAML stand:/walls:, app: per device). Walls: flat 0.2 m, half = 0.42 x wall,
# 0.48: three_quarter = 0.75 x wall, high = wall.
WALL_MODES = ("flat", "half", "three_quarter", "high")
DEFAULT_WALLS = "half"
# 0.46: pin rule – furniture heights in metres (cupboard = the wall height); pool, pergola, jacuzzi and car are no furniture
FURN_H = {
    "sideboard": 0.8,
    "shelf": 1.9,
    "kitchen": 0.92,
    "island": 0.92,
    "table": 0.75,
    "sofa": 0.8,
    "sofa_corner": 0.8,
    "bed": 0.5,
    "wardrobe": 2,
    "desk": 0.75,
    "bath": 0.55,
    "shower": 0.25,
    "wc": 0.4,
    "sink": 0.85,
    "tv": 0.5,
    "nightstand": 0.5,
    "mirror": 0.6,
}
PIN_HEAD = 1.55  # every device head at this height (m)
PIN_PERSON = 1.75  # people a bit higher
PIN_MIN = 0.45  # the stand is at least this long above the top it stands on
PIN_GAP = 0.25  # a pin keeps this distance from every wall
# 0.45: the status line of a room – the owner picks up to 3 values per room in the map builder
STATUS_KEYS = ("people", "temp", "hum", "light", "motion", "open", "media", "air", "power", "blinds")
STATUS_DEFAULT = ("people", "light", "open")  # "light" shows motion when no light is on (default line only)
MAX_STATUS = 3
DEFAULT_PRESET = "white"  # a new house starts calm; a house with colours from before 0.40 stays "neon"


def map_style_of(name: object) -> str | None:
    """0.48: a style name – one of MAP_STYLES; an old name means "standard"; anything else is None."""
    if name in MAP_STYLES:
        return str(name)
    if name in LEGACY_MAP_STYLES:
        return DEFAULT_MAP_STYLE
    return None


def view_options(body: object) -> dict:
    """0.46: the 3D view options of a card or the app: stand (bool, default on) and walls (flat/half/¾/high).
    0.48: also openings (cut/shown, default cut)."""
    if body is None:
        body = {}
    if not isinstance(body, dict):
        raise ValueError("view: object expected")
    stand = body.get("stand", True)
    if not isinstance(stand, bool):
        raise ValueError("view: stand must be true or false")
    walls = body.get("walls", DEFAULT_WALLS)
    if walls not in WALL_MODES:
        raise ValueError(f"view: walls {', '.join(WALL_MODES)}")
    openings = body.get("openings", "cut")
    if openings not in CARD_OPENINGS:
        raise ValueError(f"view: openings {', '.join(CARD_OPENINGS)}")
    return {"stand": stand, "walls": walls, "openings": openings}


def wall_top(mode: str, front: bool, wall_h: float = 2.5) -> float:
    """0.46: the top of a wall in metres. At "high" a wall toward the viewer stays half, so the rooms stay in view."""
    if mode == "flat":
        return 0.2
    if mode == "high" and not front:
        return wall_h
    if mode == "three_quarter" and not front:
        return wall_h * 0.75  # 0.48
    return wall_h * 0.42


def furn_top(furniture: list, x: float, y: float, wall_h: float = 2.5) -> float:
    """0.46: the height (m) of the highest piece of furniture under a point; 0 = the floor."""
    z = 0.0
    for u in furniture or []:
        kind = u.get("kind")
        hm = wall_h if kind == "cupboard" else FURN_H.get(kind)
        r = u.get("r") or [0, 0, 0, 0]
        if hm and r[0] <= x <= r[0] + r[2] and r[1] <= y <= r[1] + r[3]:
            z = max(z, float(hm))
    return z


def pin_nudge(walls: list, x: float, y: float) -> tuple:
    """0.46: a pin is never in a wall – a point closer than PIN_GAP moves away from the wall."""
    for g in walls or []:
        dx, dy = g[2] - g[0], g[3] - g[1]
        l2 = dx * dx + dy * dy or 1e-9
        u = max(0.0, min(1.0, ((x - g[0]) * dx + (y - g[1]) * dy) / l2))
        cx, cy = g[0] + u * dx, g[1] + u * dy
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
        if d >= PIN_GAP:
            continue
        if d > 1e-6:
            nx, ny = (x - cx) / d, (y - cy) / d
        else:
            ln = l2**0.5
            nx, ny = -dy / ln, dx / ln
        x, y = cx + nx * PIN_GAP, cy + ny * PIN_GAP
    return x, y


def pin_place(furniture: list, x: float, y: float, person: bool = False, stand: bool = True, walls: list | None = None, wall_h: float = 2.5) -> dict:
    """0.46: pin rule (same as the card). Foot on the furniture under the point, head at one common height,
    at least PIN_MIN above the foot. Stand off: the head floats, only a shadow dot marks the foot."""
    x, y = pin_nudge(walls or [], x, y)
    foot = furn_top(furniture, x, y, wall_h)
    head = max(PIN_PERSON if person else PIN_HEAD, foot + PIN_MIN)
    return {"x": x, "y": y, "foot": foot, "head": head, "stand": bool(stand), "shadow": True}


def validate_color_settings(body: object, current: dict | None = None) -> dict:
    """0.40: {"preset": "neon"|"white"|"grey", "own": {preset: {"light": {...}, "dark": {...}}}, "shadow": "off"|"soft"|"strong"|null}.
    The old form {"light": …, "dark": …} sets the own colours of the current preset; "shadow" sets the shadow of the
    current preset (null = back to the preset's shadow)."""
    if not isinstance(body, dict):
        raise ValueError("colours: object expected")
    cur = color_settings(current)
    preset = body.get("preset", cur["preset"])
    if preset not in PRESETS:
        raise ValueError(f"colours: preset {', '.join(PRESETS)}")
    own = {k: dict(v) for k, v in cur["own"].items()}
    if "own" in body:
        if not isinstance(body["own"], dict) or any(k not in PRESETS for k in body["own"]):
            raise ValueError(f"colours: own colours per preset {', '.join(PRESETS)}")
        own = {k: validate_colors(v) for k, v in body["own"].items()}
    elif "light" in body or "dark" in body:
        own[preset] = validate_colors({"light": body.get("light"), "dark": body.get("dark")})
    own = {k: v for k, v in own.items() if v.get("light") or v.get("dark")}
    shadow = dict(cur["shadow"])
    if "shadow" in body:
        sh = body["shadow"]
        if sh is None:
            shadow.pop(preset, None)
        elif sh in SHADOWS:
            shadow[preset] = sh
        else:
            raise ValueError(f"colours: shadow {', '.join(SHADOWS)}")
    shadow = {k: v for k, v in shadow.items() if v != PRESETS[k]["shadow"]}
    icon = cur.get("icon_style", "auto")
    if "icon_style" in body:
        icon = "auto" if body["icon_style"] is None else body["icon_style"]
        if icon not in ICON_STYLES:
            raise ValueError(f"colours: icon_style {', '.join(ICON_STYLES)}")
    style = map_style_of(cur.get("map_style")) or DEFAULT_MAP_STYLE
    if "map_style" in body:
        style = DEFAULT_MAP_STYLE if body["map_style"] is None else map_style_of(body["map_style"])
        if style is None:
            raise ValueError(f"colours: map_style {', '.join(MAP_STYLES)}")
    out = {"preset": preset, "own": own, "shadow": shadow}
    if icon != "auto":
        out["icon_style"] = icon
    if style != DEFAULT_MAP_STYLE:
        out["map_style"] = style  # 0.45
    return out


def color_settings(stored: object) -> dict:
    """The stored settings in the 0.40 form; colours saved before 0.40 belong to "neon"."""
    if not isinstance(stored, dict) or not stored:
        return {"preset": DEFAULT_PRESET, "own": {}, "shadow": {}}
    if "preset" in stored:
        own = stored.get("own") if isinstance(stored.get("own"), dict) else {}
        sh = stored.get("shadow") if isinstance(stored.get("shadow"), dict) else {}
        out = {
            "preset": stored["preset"] if stored["preset"] in PRESETS else DEFAULT_PRESET,
            "own": {k: v for k, v in own.items() if k in PRESETS},
            "shadow": {k: v for k, v in sh.items() if k in PRESETS and v in SHADOWS},
        }
        if stored.get("icon_style") in ICON_STYLES and stored["icon_style"] != "auto":
            out["icon_style"] = stored["icon_style"]  # 0.44
        ms = map_style_of(stored.get("map_style"))  # 0.48: old names mean "standard"
        if ms and ms != DEFAULT_MAP_STYLE:
            out["map_style"] = ms  # 0.45
        return out
    old = {s: dict(stored.get(s) or {}) for s in ("light", "dark")}
    return {"preset": "neon", "own": {"neon": old} if old["light"] or old["dark"] else {}, "shadow": {}}


def effective_colors(settings: dict) -> dict:
    """Preset colours plus the owner's own colours – what the app map, the 3D view and the card draw."""
    p = settings["preset"]
    own = settings["own"].get(p) or {}
    out = {"preset": p, **{k: PRESETS[p][k] for k in ("tint", "glow", "solid", "simple")}}
    out["shadow"] = (settings.get("shadow") or {}).get(p, PRESETS[p]["shadow"])
    out["icon_style"] = settings.get("icon_style") or "auto"  # 0.44: the choice (auto or one design)
    out["icon"] = ICON_AUTO[p] if out["icon_style"] == "auto" else out["icon_style"]  # the design that is drawn
    out["map_style"] = settings.get("map_style") or DEFAULT_MAP_STYLE  # 0.45: the form of the map
    for s in ("light", "dark"):
        out[s] = {**PRESETS[p][s], **(own.get(s) or {})}
    return out


WEATHER_KEYS = {  # 0.36.4: the owner's weather and outdoor light entities – key: allowed domains
    "weather": ("weather",),
    "lux": ("sensor",),
    "radiation": ("sensor",),
    "pv": ("sensor",),
    "rain": ("sensor", "binary_sensor"),
    "hail": ("sensor", "binary_sensor"),
    "wind": ("sensor",),
    "temp": ("sensor",),
}


def validate_weather(body: object) -> dict:
    """0.36.4: weather and outdoor light entities (each optional) – for "time of day" and the weather on the maps."""
    if not isinstance(body, dict):
        raise ValueError("weather: object expected")
    out = {}
    for k, v in body.items():
        if k not in WEATHER_KEYS:
            raise ValueError(f"weather: unknown key {k}")
        if v in (None, ""):
            continue
        if not isinstance(v, str) or not re.match(rf"^({'|'.join(WEATHER_KEYS[k])})\.[a-z0-9_]{{1,120}}$", v):
            raise ValueError(f"weather {k}: entity id does not fit")
        out[k] = v
    return out


def validate_colors(body: object) -> dict:
    """0.35: the owner's map colours – {"light": {key: "#rrggbb"}, "dark": {…}}; a missing key keeps the default."""
    if not isinstance(body, dict):
        raise ValueError("colours: object expected")
    out: dict[str, dict[str, str]] = {}
    for scheme in ("light", "dark"):
        part = body.get(scheme)
        part = {} if part is None else part
        if not isinstance(part, dict):
            raise ValueError("colours: light and dark are objects")
        row = {}
        for k, v in part.items():
            if k not in COLOR_KEYS or not isinstance(v, str) or not _HEX.match(v):
                raise ValueError(f"colours: {', '.join(COLOR_KEYS)} as #rrggbb")
            row[k] = v.lower()
        out[scheme] = row
    return out


def default_len(m: dict) -> float:
    """Width of a door or window when the owner set none: door 0.9 m, window 1.2 m, double door 1.6 m, garage door or gate 2.5 m."""
    if m.get("kind") == "window":
        return 1.2
    if m.get("contact") == "garage_door" or m.get("opening") == "gate":
        return 2.5
    return 1.6 if m.get("opening") == "double" else 0.9


def mark_len(m: dict) -> float:
    """The width a renderer uses: the stored width, else the default."""
    v = m.get("len")
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and MARK_LEN[0] <= v <= MARK_LEN[1] else default_len(m)


def validate_align(a: object) -> dict:
    """0.27: position of a floor in the house frame – turn (0/90/180/270) and shift in metres."""
    if a is None:
        return {"turn": 0, "dx": 0.0, "dy": 0.0}
    if not isinstance(a, dict) or isinstance(a.get("turn", 0), bool) or a.get("turn", 0) not in TURNS:
        raise ValueError("align: turn 0, 90, 180 or 270")
    out = {"turn": int(a.get("turn", 0)), "dx": _num(a.get("dx", 0), -ALIGN_MAX, ALIGN_MAX, "align dx"), "dy": _num(a.get("dy", 0), -ALIGN_MAX, ALIGN_MAX, "align dy")}
    if a.get("scale") is not None:  # 0.35.1: the size of this floor in the house frame (a plan drawn a little too big or small)
        _num(a.get("scale"), 0.5, 2.0, "align scale")
        sc = round(float(a["scale"]), 4)
        if sc != 1:
            out["scale"] = sc
    for key in ("scale_x", "scale_y"):  # 0.36.1: width and length on their own (measured)
        if a.get(key) is not None:
            _num(a.get(key), 0.5, 2.0, f"align {key}")  # checks type and range; the value keeps 4 decimals
            v = round(float(a[key]), 4)
            if v != 1:
                out[key] = v
    return out


def validate_open(pieces: object, w: float, h: float) -> list[list[float]]:
    """0.27: open wall pieces [x1, y1, x2, y2] – axis-parallel, 0.1–20 m long, inside the floor."""
    if pieces is None:
        return []
    if not isinstance(pieces, list) or len(pieces) > MAX_OPEN:
        raise ValueError(f"open walls: a list of at most {MAX_OPEN} pieces")
    out = []
    for p in pieces:
        if not (isinstance(p, list) and len(p) == 4):
            raise ValueError("open wall: [x1, y1, x2, y2]")
        x1, x2 = _num(p[0], 0, w, "x1"), _num(p[2], 0, w, "x2")
        y1, y2 = _num(p[1], 0, h, "y1"), _num(p[3], 0, h, "y2")
        if x1 != x2 and y1 != y2:
            raise ValueError("open wall: horizontal or vertical only")
        if not 0.1 <= abs(x2 - x1) + abs(y2 - y1) <= 20:
            raise ValueError("open wall: length 0.1–20 m")
        out.append([min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)])
    return out


def inner_walls(m: dict, tol: float = 0.02) -> list[tuple[str, str, list[float]]]:
    """Walls between two inside rooms: (area, neighbour area, [x1, y1, x2, y2]) – where their rectangles touch."""
    rooms = [r for r in m.get("rooms", []) if not r.get("outside") and r.get("rects")]
    out = []
    for i, ra in enumerate(rooms):
        for rb in rooms[i + 1 :]:
            for a in ra["rects"]:
                for b in rb["rects"]:
                    for xa, xb in ((a[0] + a[2], b[0]), (b[0] + b[2], a[0])):  # vertical: right edge of one = left edge of other
                        y0, y1 = max(a[1], b[1]), min(a[1] + a[3], b[1] + b[3])
                        if abs(xa - xb) <= tol and y1 - y0 > 0.05:
                            out.append((ra["area"], rb["area"], [round(xa, 2), round(y0, 2), round(xa, 2), round(y1, 2)]))
                    for ya, yb in ((a[1] + a[3], b[1]), (b[1] + b[3], a[1])):  # horizontal
                        x0, x1 = max(a[0], b[0]), min(a[0] + a[2], b[0] + b[2])
                        if abs(ya - yb) <= tol and x1 - x0 > 0.05:
                            out.append((ra["area"], rb["area"], [round(x0, 2), round(ya, 2), round(x1, 2), round(ya, 2)]))
    return out


def _on(piece: list[float], seg: list[float], tol: float = 0.03) -> bool:
    """True when the piece lies on the wall segment (same line, inside its extent)."""
    if seg[0] == seg[2]:  # vertical
        return piece[0] == piece[2] and abs(piece[0] - seg[0]) <= tol and piece[1] >= min(seg[1], seg[3]) - tol and piece[3] <= max(seg[1], seg[3]) + tol
    return piece[1] == piece[3] and abs(piece[1] - seg[1]) <= tol and piece[0] >= min(seg[0], seg[2]) - tol and piece[2] <= max(seg[0], seg[2]) + tol


def clean_open(m: dict, pieces: list[list[float]] | None = None) -> list[list[float]]:
    """Keep only open pieces that still lie on a wall between two inside rooms (the plan may have changed)."""
    walls = inner_walls(m)
    return [p for p in (m.get("open", []) if pieces is None else pieces) if any(_on(p, seg) for _a, _b, seg in walls)]


def open_pairs(m: dict) -> set[tuple[str, str]]:
    """0.27: area pairs joined by an open wall (one real room, e.g. an open kitchen) – sorted tuples."""
    pieces = m.get("open") or []
    if not pieces:
        return set()
    return {tuple(sorted((a, b))) for a, b, seg in inner_walls(m) if any(_on(p, seg) for p in pieces)}


def from_cells(cells: dict[str, str], cols: int = 36, rows: int = 24) -> dict:
    """Convert the 0.9 cell layout into rectangles (greedy: widest run, then grow downwards)."""
    left = {k: v for k, v in cells.items()}
    by_area: dict[str, list[list[float]]] = {}
    for y in range(rows):
        for x in range(cols):
            a = left.get(f"{x},{y}")
            if not a:
                continue
            x2 = x
            while left.get(f"{x2 + 1},{y}") == a:
                x2 += 1
            y2 = y
            while y2 + 1 < rows and all(left.get(f"{i},{y2 + 1}") == a for i in range(x, x2 + 1)):
                y2 += 1
            for j in range(y, y2 + 1):
                for i in range(x, x2 + 1):
                    left.pop(f"{i},{j}", None)
            by_area.setdefault(a, []).append([x * CELL_M, y * CELL_M, (x2 - x + 1) * CELL_M, (y2 - y + 1) * CELL_M])
    return {
        "w": cols * CELL_M,
        "h": rows * CELL_M,
        "rooms": [{"area": a, "rects": r} for a, r in by_area.items()],
        "stairs": [],
        "marks": [],
        "devices": [],
        "hull": [],
        "layers": [],
        "zones": [],
        "align": dict(NO_ALIGN),
        "open": [],
    }


def room_at(m: dict, x: float, y: float) -> str | None:
    """The area a point lies in (outside and a floor opening → None; 0.51: a sensor over a stair hole is on the stairs)."""
    if isinstance(m.get("floor_open"), list) and in_floor_open(m["floor_open"], x, y):
        return None
    for r in m.get("rooms", []):
        if r.get("outside"):
            continue
        for rx, ry, rw, rh in r["rects"]:
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                return r["area"]
    return None


def placed(m: dict) -> dict[str, dict]:
    """Placed devices by id, each with its room."""
    return {d["id"]: {**d, "area": room_at(m, d["x"], d["y"])} for d in m.get("devices", [])}


SCANNER_MAKERS = re.compile(r"shelly|espressif|esphome|athom|olimex", re.I)


def scanner_candidates(devices: list[dict], entity_platforms: dict[str, set[str]], areas: dict[str, str]) -> list[dict]:
    """HA devices that may be gateways (Shelly Gen2+, ESPHome proxies, devices with a Bluetooth connection).

    0.51: only a device that HA lists as a Bluetooth scanner is a gateway (BleHub.gateway_ids)."""
    out = []
    for d in devices:
        did = d.get("id")
        if not did or d.get("disabled_by") or d.get("entry_type") == "service":
            continue
        plats = entity_platforms.get(did, set())
        conns = {c[0] for c in d.get("connections") or [] if isinstance(c, (list, tuple)) and c}
        listen = bool(SCANNER_MAKERS.search(f"{d.get('manufacturer') or ''} {d.get('model') or ''}") or plats & {"shelly", "esphome"})
        if not (listen or "bluetooth" in conns):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", did):
            continue
        if d.get("via_device_id"):
            continue  # 0.25.2: a sub-device (e.g. a phase of a Pro 3EM) is not a receiver of its own
        name = d.get("name_by_user") or d.get("name") or did
        macs = [str(c[1]) for c in d.get("connections") or [] if isinstance(c, (list, tuple)) and len(c) == 2 and c[0] in ("mac", "bluetooth")]
        if not macs:
            continue  # 0.25.2: without its own MAC or Bluetooth address it cannot be matched to a receiver
        # 0.51: "listen" = a maker or integration that can listen to Bluetooth. A gateway needs more: HA must list the
        # device as a Bluetooth scanner (BleHub.gateway_ids). The rest are Bluetooth devices (a display like Awtrix).
        area = areas.get(d.get("area_id") or "")
        out.append({"id": f"dev:{did}", "name": name, "model": d.get("model") or "", "manufacturer": d.get("manufacturer") or "", "area": area, "macs": macs, "listen": listen})
    return sorted(out, key=lambda x: (x["area"] or "~", x["name"]))


def clean(m: dict, areas: list[str]) -> dict:
    """A stored map for display: rooms whose HA area was deleted or moved to another floor are dropped."""
    out = {
        "w": m.get("w", DEFAULT_W),
        "h": m.get("h", DEFAULT_H),
        "rooms": [r for r in m.get("rooms", []) if r.get("outside") or r.get("area") in areas],
        "stairs": m.get("stairs", []),
        "marks": m.get("marks", []),
        "devices": m.get("devices", []),
        "hull": m.get("hull", []),
        "layers": m.get("layers", []),
        "zones": m.get("zones", []),
        "align": m.get("align") or {"turn": 0, "dx": 0.0, "dy": 0.0},
        "open": m.get("open", []),
        "strips": m.get("strips", []),  # 0.28
        "furniture": m.get("furniture", []),
        "hide": m.get("hide", []),
    }
    for key in ("elevation_m", "height_m"):
        if isinstance(m.get(key), (int, float)):
            out[key] = m[key]
    if isinstance(m.get("walls"), list) and m["walls"]:  # 0.36.1
        out["walls"] = m["walls"]
    if isinstance(m.get("stair_info"), list):  # 0.35
        out["stair_info"] = m["stair_info"][: len(out["stairs"])]
    if isinstance(m.get("floor_open"), list):  # 0.51: the owner's floor openings (missing = automatic)
        out["floor_open"] = m["floor_open"]
    out["open"] = clean_open(out) if out["open"] else []
    return out


def layer_key(floor_key: str, n: int) -> str:
    """Store key of a floor plan picture: layer 0 keeps the 0.9 key, more layers get a suffix."""
    return floor_key if n == 0 else f"{floor_key[:37]}_l{n}"


# --- 0.27.2: a blind/cover belongs to its window --------------------------------------------------
def norm_name(name: object) -> str:
    """Name for comparing a window (or its contact) with a cover: lower case, without kind words and punctuation."""
    s = _KIND_WORDS.sub(" ", str(name or "").lower())
    s = s.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", "", s)


def mark_rooms(m: dict, mk: dict, d: float = 0.3) -> set[str]:
    """The inside rooms on both sides of a door or window."""
    out = set()
    for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
        a = room_at(m, mk["x"] + dx, mk["y"] + dy)
        if a:
            out.add(a)
    return out


def link_covers(m: dict, covers: list[dict], names: dict[str, str], area_of: dict[str, str]) -> list[dict]:
    """Link covers to windows/doors by the same name (normalised) in the same HA area. Changes m; returns the links.

    covers: [{id, name, area}]; names: entity id → name of the window contact; area_of: entity id → HA area."""
    taken = {mk.get("cover") for mk in m.get("marks", []) if mk.get("cover")}
    links = []
    for mk in m.get("marks", []):
        if mk.get("cover") or not mk.get("entity_id"):
            continue
        key = norm_name(names.get(mk["entity_id"]))
        if not key:
            continue
        areas = mark_rooms(m, mk) | ({area_of[mk["entity_id"]]} if area_of.get(mk["entity_id"]) else set())
        hit = [c for c in covers if c["id"] not in taken and norm_name(c.get("name")) == key and c.get("area") in areas]
        if len(hit) == 1:
            mk["cover"] = hit[0]["id"]
            taken.add(hit[0]["id"])
            links.append({"cover": hit[0]["id"], "mark": mk.get("entity_id")})
    return links


def attach_cover_devices(m: dict, cover_ids: set[str], max_dist: float = 1.0) -> tuple[list[str], list[str]]:
    """Before 0.27.2 a blind was a device placed on top of its window. Attach each to the nearest window in the same
    room (within max_dist); the rest stays a device. Changes m; returns (attached ids, kept ids)."""
    attached, kept = [], []
    for d in [d for d in m.get("devices", []) if d.get("id") in cover_ids]:
        room = room_at(m, d["x"], d["y"])
        best, bd = None, max_dist + 1e-9
        for mk in m.get("marks", []):
            if mk.get("kind") != "window" or mk.get("cover"):
                continue
            dist = ((mk["x"] - d["x"]) ** 2 + (mk["y"] - d["y"]) ** 2) ** 0.5
            if dist <= bd and (room is None or room in mark_rooms(m, mk)):
                best, bd = mk, dist
        if best is None:
            kept.append(d["id"])
            continue
        best["cover"] = d["id"]
        attached.append(d["id"])
    m["devices"] = [d for d in m.get("devices", []) if d.get("id") not in set(attached)]
    return attached, kept
