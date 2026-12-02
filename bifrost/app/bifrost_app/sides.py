"""0.33: inside · outside · transition per sensor – the house map is the truth (pure logic).

Order of the sources (the first that says something wins):
1. the map of the sensor's OWN floor: in a room marked outside → outside, marked transition → transition, in an inside
   room or inside the drawn hull → inside, else outside (never the hull of another floor);
2. the owner's choice per area (Setup);
3. an HA label at the area: inside / outside / transition;
4. the HA floor for outside (name like Outside/Aussen/Garten, or the icon mdi:tree);
5. a room of the area drawn on a map (outside or transition room);
6. the area name (garden, terrace, driveway, pool → outside; garage, porch, conservatory → transition) – a proposal;
7. a sensor without a place inherits "inside" when every placed sensor of its area is inside.
Learned behaviour never overrides this; a contradiction becomes a question.
"""

from __future__ import annotations

import re

from . import house3d as h3

SIDES = ("inside", "outside", "transition")
OUT_FLOOR = re.compile(r"aussen|außen|outside|outdoor|garten|garden|umgebung|grundst", re.I)
OUT_NAME = re.compile(r"garten|garden|terrass|einfahrt|driveway|pool|balkon|balcon|sitzplatz|patio|hof\b|yard|vorplatz|zufahrt|carport", re.I)
TRANS_NAME = re.compile(r"garage|windfang|porch|vestibule|wintergarten|conservatory|veranda|vorbau|schopf|remise", re.I)


def _in(rects: list, x: float, y: float) -> bool:
    return any(q[0] <= x <= q[0] + q[2] and q[1] <= y <= q[1] + q[3] for q in rects)


def on_map(m: dict, x: float, y: float) -> str:
    """Side of a point on its own floor's map."""
    for r in m.get("rooms", []):
        if _in(r.get("rects", []), x, y):
            if r.get("outside"):
                return "outside"
            if r.get("transition"):
                return "transition"
    if any(not r.get("outside") and _in(r.get("rects", []), x, y) for r in m.get("rooms", [])):
        return "inside"
    if _in(m.get("hull") or [], x, y):
        return "inside"
    return "outside"


def area_side(area: str | None, info: dict | None, maps: dict[str, dict], override: dict[str, str]) -> tuple[str, str] | None:
    if not area:
        return None
    if override.get(area) in SIDES:
        return override[area], "owner"
    info = info or {}
    for lab in info.get("labels") or []:
        if str(lab).lower() in SIDES:
            return str(lab).lower(), "label"
    if OUT_FLOOR.search(info.get("floor") or "") or (info.get("floor_icon") or "") == "mdi:tree":
        return "outside", "floor"
    for m in maps.values():
        for r in m.get("rooms", []):
            if r.get("area") == area:
                if r.get("outside"):
                    return "outside", "map"
                if r.get("transition"):
                    return "transition", "map"
    if TRANS_NAME.search(area):
        return "transition", "name"
    if OUT_NAME.search(area):
        return "outside", "name"
    return None


def geo_sides(sensors: dict[str, str | None], maps: dict[str, dict], areas: dict[str, dict], override: dict[str, str]) -> dict[str, dict]:
    """sensors: entity → its area. Returns {entity: {"side", "source"}} for every sensor the map or the area decides."""
    placed: dict[str, tuple[str, float, float]] = {}
    for f, m in maps.items():
        for d in m.get("devices", []):
            if d.get("id") in sensors:
                placed[d["id"]] = (f, d["x"], d["y"])
    out: dict[str, dict] = {}
    for eid, (f, x, y) in placed.items():
        area = sensors.get(eid)
        if area and override.get(area) in SIDES:
            out[eid] = {"side": override[area], "source": "owner"}
            continue
        out[eid] = {"side": on_map(maps[f], x, y), "source": "hull", "room": h3.room_of(maps[f], x, y)}
    by_area: dict[str, list[str]] = {}
    for eid, area in sensors.items():
        if area:
            by_area.setdefault(area, []).append(eid)
    for eid, area in sensors.items():
        if eid in out:
            continue
        a = area_side(area, areas.get(area or ""), maps, override)
        if a:
            out[eid] = {"side": a[0], "source": a[1]}
            continue
        mates = [out[o]["side"] for o in by_area.get(area or "", []) if o in out and out[o]["source"] == "hull"]
        if mates and all(s == "inside" for s in mates):
            out[eid] = {"side": "inside", "source": "area"}
    return out


def merge(learned: dict[str, dict], geo: dict[str, dict]) -> tuple[dict[str, dict], list[dict]]:
    """Map/area sides win; learned sides only fill gaps. Returns (sides, contradictions worth a question)."""
    out = {eid: {**v, "source": v.get("source") or "learned"} for eid, v in learned.items()}
    conflicts = []
    for eid, g in geo.items():
        old = learned.get(eid) or {}
        strong = (old.get("votes_inside", 0) + old.get("votes_outside", 0)) >= 6 and old.get("side") in ("inside", "outside")
        if strong and old["side"] != g["side"] and not (g["side"] == "transition" and old["side"] == "outside"):
            conflicts.append({"sensor": eid, "map": g["side"], "source": g["source"], "learned": old["side"], "why": old.get("why")})
        out[eid] = {**old, "side": g["side"], "source": g["source"], "why": f"from the {g['source']}", "learned": old.get("side")}
    return out, conflicts
