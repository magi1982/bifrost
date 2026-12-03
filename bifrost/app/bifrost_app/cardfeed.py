"""0.27: what the app sends to the Bifrost Bridge for the dashboard card `custom:bifrost-floor-card` (pure logic).

Two parts, both small and free of history:

* **map** – the floors with rooms, stairs, doors/windows, placed devices, open walls and the floor position. It is
  sent when it changes (or every few minutes). Floor plan pictures stay in the app.
* **live** – the dots: people (exact position from an IRK phone, else their room) and located Bluetooth devices.
  Sent every few seconds, only when something changed.

Lights, motion, windows and the like come from Home Assistant's own states in the card, not from here.
"""

from __future__ import annotations

from datetime import datetime

from .bleicons import group_of
from .housemap import floor_open_of, mark_len

MAP_VERSION = 1
MAX_FLOORS = 8
MAX_PEOPLE = 30
MAX_BLE = 300
MAX_VISITORS = 6  # 0.37
LIVE_EVERY_S = 2.0
MAP_EVERY_S = 300.0
MIN_BRIDGE = "0.27.0"  # older bridges drop strips, furniture and hide – the card still works


def _r(v: object) -> float | None:
    return round(float(v), 2) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v else None  # noqa: PLR0124


def _room(r: dict) -> dict:
    out = {"area": r["area"], "rects": r["rects"], **({"outside": True} if r.get("outside") else {}), **{k: r[k] for k in ("temp", "hum", "values") if r.get(k)}}
    if isinstance(r.get("status"), list):
        out["status"] = r["status"]  # 0.45: the status line of the room
    return out


def map_payload(floors: list[dict], protection: str | None, now: datetime, colors: dict | None = None, weather: dict | None = None, lang: str | None = None) -> dict:
    """floors: [{name, level, map}] (maps already cleaned). Only the fields the card draws."""
    out = []
    holes = floor_open_of([f for f in floors[:MAX_FLOORS] if isinstance(f.get("name"), str)])  # 0.51: stair holes, galleries
    for f in floors[:MAX_FLOORS]:
        m = f.get("map") or {}
        rooms = m.get("rooms") or []
        out.append(
            {
                "name": str(f.get("name") or "")[:60],
                "level": f.get("level") if isinstance(f.get("level"), int) and not isinstance(f.get("level"), bool) else None,
                "w": m.get("w"),
                "h": m.get("h"),
                "rooms": [_room(r) for r in rooms],
                "stairs": m.get("stairs") or [],
                "marks": [{**mk, "len": mark_len(mk)} for mk in m.get("marks") or []],  # every mark with its width
                "devices": [d for d in m.get("devices") or [] if d.get("kind") in ("scanner", "sensor", "ble", "thing")],
                "stair_info": m.get("stair_info") or [],  # 0.35: up / down, walking line of the stairs
                "strips": m.get("strips") or [],  # 0.28: LED strips, furniture, lights not on the map
                "furniture": m.get("furniture") or [],
                "hide": m.get("hide") or [],
                "open": m.get("open") or [],
                "walls": m.get("walls") or [],  # 0.36.1: single wall pieces inside rooms
                "align": m.get("align") or {"turn": 0, "dx": 0.0, "dy": 0.0},
                **({"floor_open": [{"rect": o["rect"], "kind": o["kind"]} for o in holes.get(f.get("name"), [])]} if holes.get(f.get("name")) else {}),
                **({"outside_only": True} if rooms and all(r.get("outside") for r in rooms) else {}),
                **{k: m[k] for k in ("height_m", "elevation_m") if isinstance(m.get(k), (int, float))},  # 0.35: real wall height
            }
        )
    out_map = {"v": MAP_VERSION, "ts": now.isoformat(timespec="seconds"), "protection": protection, "floors": out}
    own_icon = colors.get("icon_style") not in (None, "auto") if colors else False  # 0.44
    own_icon = own_icon or (colors.get("map_style") not in (None, "standard") if colors else False)  # 0.45
    if colors and (colors.get("light") or colors.get("dark") or colors.get("preset") not in (None, "neon") or colors.get("shadow") not in (None, "off") or own_icon):
        out_map["colors"] = {k: colors[k] for k in ("preset", "light", "dark", "shadow", "icon_style", "map_style") if k in colors}  # 0.35 own colours, 0.40 preset + shadow, 0.44 icon style
    if lang in ("de", "en"):
        out_map["lang"] = lang  # 0.48: the card speaks the language of the app (YAML language: wins)
    if weather:
        out_map["weather"] = weather  # 0.36.4: weather and outdoor light entities for "time of day" and rain
    return out_map


def live_payload(avatars: list[dict], ble_rows: list[dict], floor_of_area: dict[str, str], now: datetime, visitors: list[dict] | None = None) -> dict:
    """People and Bluetooth dots. A person with an IRK phone gets the exact position of the phone."""
    phone = {}
    for r in ble_rows:
        if r.get("person") and r.get("pos") and r["person"] not in phone:
            phone[r["person"]] = r
    people = []
    for a in avatars[:MAX_PEOPLE]:
        row = phone.get(a.get("name"))
        p = {"name": str(a.get("name") or "")[:40], "place": a.get("place") or "house", "dev": "phone"}
        if row:
            pos = row["pos"]
            p.update(floor=pos.get("floor"), x=_r(pos.get("x")), y=_r(pos.get("y")), dev=_dev(row.get("icon")), place="room")
            p.update(_unsure(pos))  # 0.50: ring for the uncertainty, "?" between two rooms
            if row.get("room"):
                p["area"] = row["room"]
        elif a.get("area"):
            p.update(area=a["area"], floor=floor_of_area.get(a["area"]))
        people.append(p)
    known = {a.get("name") for a in avatars}
    for name, row in phone.items():  # a phone of a person Bifrost does not list (yet)
        if name not in known and len(people) < MAX_PEOPLE:
            pos = row["pos"]
            people.append({"name": str(name)[:40], "place": "room", "dev": _dev(row.get("icon")), "floor": pos.get("floor"), "x": _r(pos.get("x")), "y": _r(pos.get("y")), **_unsure(pos)})
    ble = []
    for r in ble_rows:
        if r.get("hidden") or r.get("person") or not r.get("pos") or len(ble) >= MAX_BLE:
            continue
        if not (r.get("moving") or r.get("room_src") == "placed"):  # 0.35: fixed devices only where the owner placed them
            continue
        pos = r["pos"]
        x, y = _r(pos.get("x")), _r(pos.get("y"))
        if x is None or y is None:
            continue
        icon = str(r.get("icon") or "bt")[:20]
        ble.append({"floor": pos.get("floor"), "x": x, "y": y, "icon": icon, "group": group_of(icon), "name": str(r.get("full") or r.get("label") or "")[:40]})
    # 0.37 (maintainer): visitors at the entrance they used – a named visitor at home, or unknown people
    vis = [{"name": str(v.get("name") or "")[:40], "door": str(v.get("door") or "")[:120]} for v in (visitors or [])[:MAX_VISITORS]]
    return {"ts": now.isoformat(timespec="seconds"), "people": people, "ble": ble, "visitors": vis}


def _unsure(pos: dict) -> dict:
    """0.50: the error radius in metres (0.3–8) and "?" when two rooms are almost equal."""
    out: dict = {}
    err = pos.get("err")
    if isinstance(err, (int, float)) and err == err:
        out["err"] = round(min(8.0, max(0.3, float(err))), 1)
    if pos.get("unsure"):
        out["unsure"] = True
    return out


def _dev(icon: object) -> str:
    return {"watch": "watch", "band": "watch", "tablet": "tablet", "laptop": "laptop"}.get(str(icon or ""), "phone")


def same_live(a: dict | None, b: dict) -> bool:
    """True when nothing but the time stamp changed (then the app sends nothing)."""
    return bool(a) and a.get("people") == b.get("people") and a.get("ble") == b.get("ble") and a.get("visitors") == b.get("visitors")
