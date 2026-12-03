"""0.51 (Part H): "Why here?" – explains the place of one located person in plain data. Display only.

Input is a row of ``BleHub.positions`` (its ``pos`` carries the grid result with ``why``). Nothing here changes
locating. The "What helps" tip is one code with its words; the UI turns it into a German or English line.
"""

from __future__ import annotations

TIE = 0.6  # the second floor has at least 60 % of the first one → the two floors are almost equal
ROOM_TIE = 0.75  # the same for two rooms on the shown floor
LOW, HIGH = -100.0, -40.0  # dBm range of the bars (0 … 100 %)


def bar(rssi: float | None) -> int:
    """Signal strength as a bar width in percent (stronger = longer)."""
    if rssi is None:
        return 0
    return max(0, min(100, round((rssi - LOW) / (HIGH - LOW) * 100)))


def _name(h: dict) -> str | None:
    """The gateway's name – None when only the address is known (the address belongs in "Details")."""
    n = h.get("name")
    return n if n and n != h.get("id") else None


def helps(pos: dict, floors: list[str], gw_floors: set[str]) -> dict:
    """One tip: what makes this place more certain. Codes: gateway · calib · calib_room · anchor · ok."""
    fp = pos.get("floor_p") or {}
    best_room = pos.get("floor_room") or {}
    ranked = sorted(fp.items(), key=lambda kv: -kv[1])
    tie = len(ranked) > 1 and ranked[0][1] > 0 and ranked[1][1] >= TIE * ranked[0][1]
    bare = [f for f in floors if f not in gw_floors]
    near = [f for f, v in ranked if v >= 0.1]
    bare_near = [f for f in bare if f in near or (tie and f in (ranked[0][0], ranked[1][0]))]
    if bare_near:
        return {"code": "gateway", "floor": bare_near[0]}
    if tie:
        (f1, _), (f2, _) = ranked[0], ranked[1]
        return {"code": "calib", "floor": f1, "floor2": f2, "room": best_room.get(f1) or f1, "room2": best_room.get(f2) or f2}
    pair = pos.get("pair")
    if pos.get("unsure") and pair and len(pair) == 2:
        return {"code": "calib_room", "floor": pos.get("floor"), "room": pair[0], "room2": pair[1]}
    if bare:
        return {"code": "gateway", "floor": bare[0]}
    if not (pos.get("why") or {}).get("anchor"):
        return {"code": "anchor"}
    return {"code": "ok"}


def explain(row: dict, floors: list[str], gw_floors: set[str]) -> dict | None:
    """The data of the "Why here?" popup for one row. None when the grid did not place the device."""
    pos = row.get("pos") or {}
    why = pos.get("why")
    if not isinstance(why, dict):
        return None
    heard = []
    for h in why.get("heard", []):
        heard.append(
            {
                "name": _name(h),
                "id": h.get("id"),  # only for "Details"
                "rssi": h.get("rssi"),
                "exp": h.get("exp"),
                "bar": bar(h.get("rssi")),
                "bar_exp": bar(h.get("exp")),
                "diff": None if h.get("rssi") is None or h.get("exp") is None else round(h["rssi"] - h["exp"]),
            }
        )
    names = why.get("missed", [])
    ids = why.get("missed_ids") or names
    missed = [{"name": n if n and n != i else None, "id": i} for n, i in zip(names, ids, strict=False)]
    cands = [{"floor": f, "room": r, "p": round(v * 100)} for f, r, v in pos.get("cands") or []]
    return {
        "person": row.get("person"),
        "floor": pos.get("floor"),
        "room": row.get("room") or pos.get("zone"),
        "cands": cands[:3],
        "floors": [{"floor": f, "p": round(v * 100)} for f, v in sorted((pos.get("floor_p") or {}).items(), key=lambda kv: -kv[1])],
        "vote": [{"floor": f, "p": round(v * 100)} for f, v in sorted((why.get("vote") or {}).items(), key=lambda kv: -kv[1])],
        "heard": heard,
        "missed": missed,
        "anchor": why.get("anchor"),
        "txoff": why.get("txoff", 0.0),
        "age": row.get("ago"),
        "err": pos.get("err"),
        "helps": helps(pos, floors, gw_floors),
    }
