"""0.32: one 3D house – every floor map in one frame (X, Y in metres, Z = height above the reference).

A floor map is turned around the centre of its room box and shifted by its `align` (the same rule as the
dashboard card), then lifted by its `elevation_m` (default: level × 2.8 m). Pure functions, no I/O.
"""

from __future__ import annotations

import math

FLOOR_STEP = 2.8  # m – default distance between two floors
DEFAULT_HEIGHT = 2.5  # m – clear height of a floor
MOTION_RANGE = {"ceiling": 4.0, "wall": 10.0}  # m – default reach of a motion sensor
MOTION_ANGLE = 100  # degrees – default opening of a wall sensor


def box(m: dict) -> tuple[float, float, float, float]:
    """Room box of a floor (all rooms, outside areas too) – the turning centre of the card."""
    rects = [q for r in m.get("rooms", []) for q in r.get("rects", [])]
    if not rects:
        return 0.0, 0.0, float(m.get("w", 0) or 0), float(m.get("h", 0) or 0)
    return min(q[0] for q in rects), min(q[1] for q in rects), max(q[0] + q[2] for q in rects), max(q[1] + q[3] for q in rects)


def elevation(m: dict, level: int | None) -> float:
    v = m.get("elevation_m")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return (level if isinstance(level, int) and not isinstance(level, bool) else 0) * FLOOR_STEP


def height(m: dict) -> float:
    v = m.get("height_m")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else DEFAULT_HEIGHT


def _turn(x: float, y: float, turn: int) -> tuple[float, float]:
    for _ in range((turn // 90) % 4):
        x, y = -y, x
    return x, y


def _unturn(x: float, y: float, turn: int) -> tuple[float, float]:
    for _ in range((turn // 90) % 4):
        x, y = y, -x
    return x, y


def to_house(m: dict, x: float, y: float, level: int | None = None, z: float = 0.0) -> tuple[float, float, float]:
    """A point of a floor map → house frame."""
    al = m.get("align") or {}
    b = box(m)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    sx, sy = _scales(al)  # 0.35.1 / 0.36.1: the floor's size (width, length) in the house frame
    tx, ty = _turn((x - cx) * sx, (y - cy) * sy, int(al.get("turn", 0) or 0))
    return tx + cx + float(al.get("dx", 0) or 0), ty + cy + float(al.get("dy", 0) or 0), elevation(m, level) + z


def _scales(al: dict) -> tuple[float, float]:
    sc = float(al.get("scale", 1) or 1)
    return float(al.get("scale_x") or sc), float(al.get("scale_y") or sc)


def from_house(m: dict, hx: float, hy: float) -> tuple[float, float]:
    """House frame (X, Y) → a point of this floor map."""
    al = m.get("align") or {}
    b = box(m)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    x, y = _unturn(hx - cx - float(al.get("dx", 0) or 0), hy - cy - float(al.get("dy", 0) or 0), int(al.get("turn", 0) or 0))
    sx, sy = _scales(al)
    x, y = x / sx, y / sy
    return x + cx, y + cy


def to_floor(maps: dict[str, dict], levels: dict[str, int | None], hx: float, hy: float, hz: float) -> tuple[str, float, float] | None:
    """House frame → (floor, x, y): the floor whose height band holds Z (else the nearest floor below)."""
    if not maps:
        return None
    bands = sorted(((elevation(m, levels.get(f)), f) for f, m in maps.items()), key=lambda t: t[0])
    pick = bands[0][1]
    for z0, f in bands:
        if hz >= z0 - 0.05:
            pick = f
    x, y = from_house(maps[pick], hx, hy)
    return pick, x, y


def below(maps: dict[str, dict], levels: dict[str, int | None], floor: str) -> str | None:
    """The next floor below (by elevation)."""
    z = elevation(maps[floor], levels.get(floor))
    lower = [(elevation(m, levels.get(f)), f) for f, m in maps.items() if f != floor and elevation(m, levels.get(f)) < z - 0.5]
    return max(lower)[1] if lower else None


def linked_stairs(m: dict) -> list:
    """0.35: the stairs that connect this floor with the floor below – the ones the owner marked; without any mark
    every stair (as before 0.35)."""
    st, info = m.get("stairs", []), m.get("stair_info") or []
    marked = [q for i, q in enumerate(st) if i < len(info) and isinstance(info[i], dict) and info[i].get("link")]
    return marked or list(st)


def has_linked(m: dict) -> bool:
    return any(isinstance(i, dict) and i.get("link") for i in m.get("stair_info") or [])


def _centres(rects: list) -> list[tuple[float, float]]:
    return [(q[0] + q[2] / 2, q[1] + q[3] / 2) for q in rects]


def _inside_box(m: dict) -> tuple[float, float, float, float] | None:
    rects = [q for r in m.get("rooms", []) if not r.get("outside") for q in r.get("rects", [])]
    if not rects:
        return None
    return min(q[0] for q in rects), min(q[1] for q in rects), max(q[0] + q[2] for q in rects), max(q[1] + q[3] for q in rects)


def stairs_offset(maps: dict[str, dict], levels: dict[str, int | None], floor: str) -> float | None:
    """How far (m) the stairs of a floor lie from the stairs of the floor below in the house frame (None: no stairs).
    0.35: only for stairs the owner marked "connects to the floor below" – two separate stairs are fine."""
    lo = below(maps, levels, floor)
    if not lo or not has_linked(maps[floor]):
        return None
    a = [to_house(maps[floor], x, y)[:2] for x, y in _centres(linked_stairs(maps[floor]))]
    b = [to_house(maps[lo], x, y)[:2] for x, y in _centres(maps[lo].get("stairs", []))]
    if not a or not b:
        return None
    return round(min(math.dist(p, q) for p in a for q in b), 2)


def suggest_align(maps: dict[str, dict], levels: dict[str, int | None], floor: str) -> dict | None:
    """Proposal for `align` of a floor: the turn (0/90/180/270) and shift that put its house outline on the outline
    below – or (0.35: only when the owner marked a stair "connects to the floor below") its stairs on the stairs
    below. Returns the deviation in metres. Nothing is stored – the owner confirms."""
    lo = below(maps, levels, floor)
    if not lo or floor not in maps:
        return None
    m, ref = maps[floor], maps[lo]
    st_a = _centres(linked_stairs(m)) if has_linked(m) else []
    st_b = [to_house(ref, x, y)[:2] for x, y in _centres(ref.get("stairs", []))]
    ib_a, ib_b = _inside_box(m), _inside_box(ref)
    if (not st_a or not st_b) and (not ib_a or not ib_b):
        return None
    best = None
    for turn in (0, 90, 180, 270):
        al0 = m.get("align") or {}
        trial = {**m, "align": {"turn": turn, "dx": 0.0, "dy": 0.0, **{k: al0[k] for k in ("scale", "scale_x", "scale_y") if al0.get(k)}}}
        if st_a and st_b:
            pa = [to_house(trial, x, y)[:2] for x, y in st_a]
            # the stair pair that fits best decides the shift; the other stairs only score
            cands = [(q[0] - p[0], q[1] - p[1]) for p in pa for q in st_b]
            by = "stairs"
        else:
            # 0.35: outer walls on outer walls – the centres, or one corner on the same corner below
            ca = [to_house(trial, x, y)[:2] for x, y in ((ib_a[0], ib_a[1]), (ib_a[2], ib_a[3]))]
            cb = [to_house(ref, x, y)[:2] for x, y in ((ib_b[0], ib_b[1]), (ib_b[2], ib_b[3]))]
            ax, ay = sorted(p[0] for p in ca), sorted(p[1] for p in ca)
            bx, by_ = sorted(p[0] for p in cb), sorted(p[1] for p in cb)
            cands = [((bx[0] + bx[1] - ax[0] - ax[1]) / 2, (by_[0] + by_[1] - ay[0] - ay[1]) / 2)]
            cands += [(bx[i] - ax[i], by_[j] - ay[j]) for i in (0, 1) for j in (0, 1)]
            by = "outline"
        for dx, dy in cands:
            if by == "stairs":
                dev = sum(min(math.dist((p[0] + dx, p[1] + dy), q) for q in st_b) for p in pa) / len(pa)
            else:  # the two outer walls that fit best (one per direction)
                dev = min(abs(ax[0] + dx - bx[0]), abs(ax[1] + dx - bx[1])) / 2 + min(abs(ay[0] + dy - by_[0]), abs(ay[1] + dy - by_[1])) / 2
            score = dev + _outline_miss(trial, ref, dx, dy, ib_a, ib_b)
            if best is None or score < best[0] - 1e-9:
                best = (score, {"turn": turn, "dx": round(dx, 2), "dy": round(dy, 2), "dev_m": round(dev, 2), "by": by, "below": lo})
    return best[1] if best else None


def _outline_miss(trial: dict, ref: dict, dx: float, dy: float, ia: tuple | None, ib: tuple | None) -> float:
    """Part of the house outline that does not overlap the floor below (0 … 1) – a small tie breaker for the turn."""
    if not ia or not ib:
        return 0.0
    ca = [to_house(trial, x, y)[:2] for x, y in ((ia[0], ia[1]), (ia[2], ia[3]))]
    cb = [to_house(ref, x, y)[:2] for x, y in ((ib[0], ib[1]), (ib[2], ib[3]))]
    ax0, ax1 = sorted(p[0] + dx for p in ca)
    ay0, ay1 = sorted(p[1] + dy for p in ca)
    bx0, bx1 = sorted(p[0] for p in cb)
    by0, by1 = sorted(p[1] for p in cb)
    inter = max(0.0, min(ax1, bx1) - max(ax0, bx0)) * max(0.0, min(ay1, by1) - max(ay0, by0))
    area = max(1e-6, min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0)))
    return 1.0 - min(1.0, inter / area)


# --- motion sensor coverage -----------------------------------------------------------------------
def room_of(m: dict, x: float, y: float) -> str | None:
    """Room or outside area of a point (inside rooms win)."""
    out = None
    for r in m.get("rooms", []):
        for q in r.get("rects", []):
            if q[0] <= x <= q[0] + q[2] and q[1] <= y <= q[1] + q[3]:
                if not r.get("outside"):
                    return r["area"]
                out = out or r["area"]
    return out


def neighbours(m: dict) -> dict[str, set[str]]:
    """Rooms joined by a door or an open wall piece (a motion sensor sees through them)."""
    pts = [(mk["x"], mk["y"]) for mk in m.get("marks", []) if mk.get("kind") == "door"]
    pts += [((p[0] + p[2]) / 2, (p[1] + p[3]) / 2) for p in m.get("open", [])]
    out: dict[str, set[str]] = {}
    for x, y in pts:
        near = set()
        for r in m.get("rooms", []):
            for q in r.get("rects", []):
                if q[0] - 0.3 <= x <= q[0] + q[2] + 0.3 and q[1] - 0.3 <= y <= q[1] + q[3] + 0.3:
                    near.add(r["area"])
        for a in near:
            out.setdefault(a, set()).update(near - {a})
    return out


def covers(m: dict, dev: dict, x: float, y: float, nb: dict[str, set[str]] | None = None) -> float:
    """Weight (0 … 1) that a motion sensor sees the point: inside its reach and cone, in its room or a room joined
    by a door or an open wall. An unplaced mount counts as a ceiling sensor with less weight."""
    mount = dev.get("mount") or "ceiling"
    reach = float(dev.get("range") or MOTION_RANGE[mount])
    dx, dy = x - dev["x"], y - dev["y"]
    d = math.hypot(dx, dy)
    if d > reach:
        return 0.0
    if mount == "wall" and d > 0.3:
        ang = math.degrees(math.atan2(dy, dx)) % 360
        diff = abs((ang - float(dev.get("dir", 0)) + 180) % 360 - 180)
        if diff > float(dev.get("angle", MOTION_ANGLE)) / 2:
            return 0.0
    own = room_of(m, dev["x"], dev["y"])
    here = room_of(m, x, y)
    if own is None or here == own:
        w = 1.0
    elif here in (nb if nb is not None else neighbours(m)).get(own, set()):
        w = 0.5  # through a door or an open wall
    else:
        return 0.0
    return w if dev.get("mount") else w * 0.6
