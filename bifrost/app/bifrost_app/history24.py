"""0.51: names for the 24 h history on the Status page.

A door of the house map says only "somebody went out". This module adds a name where Bifrost can guess one:

1. A phone of a person changed to away (out) or home (in) within ±5 min of the door: that person. The phone move
   and the door move become one move with the name and the door.
2. Else a household person without a device whose presence fits: out when they were not away, in when they were
   not home. One person fits → that name; more people fit → all their names; each is marked "estimate".
3. Else nobody ("Somebody" in the app).

Display only. The decision, Heimdall and the learning never read this.
"""

from __future__ import annotations

from datetime import datetime

MATCH_S = 300  # ±5 min between a door and a phone
MAX_MOVES = 200


def _ts(v: str) -> float:
    try:
        return datetime.fromisoformat(v).timestamp()
    except (TypeError, ValueError):
        return 0.0


def guess_names(moves: list[dict], no_device: list[str]) -> list[dict]:
    """Moves sorted by time → moves with `who_guess` (list of names) and `est` (True = estimate) on door moves.

    A phone move that matches a door move is merged into it (the door move keeps its time, gets the name)."""
    mv = sorted((dict(m) for m in moves), key=lambda m: m.get("ts") or "")
    phones = [i for i, m in enumerate(mv) if m.get("who") and not m.get("door")]
    used: set[int] = set()
    drop: set[int] = set()
    # presence of people without a device, as far as the guesses go: None = not known yet
    where: dict[str, str | None] = dict.fromkeys(no_device)
    for m in mv:
        if not m.get("door") or m.get("who"):
            continue
        t = _ts(m.get("ts"))
        best, best_dt = None, MATCH_S + 1
        for j in phones:
            p = mv[j]
            if j in used or p.get("kind") != m.get("kind"):
                continue
            dt = abs(_ts(p.get("ts")) - t)
            if dt <= MATCH_S and dt < best_dt:
                best, best_dt = j, dt
        if best is not None:
            used.add(best)
            drop.add(best)
            m["who"] = mv[best]["who"]
            m["who_guess"], m["est"] = [], False
            continue
        want = "away" if m.get("kind") == "out" else "home"
        fit = [n for n in no_device if where.get(n) != want]
        m["who_guess"], m["est"] = (fit, True) if fit else ([], False)
        if len(fit) == 1:
            where[fit[0]] = want
    return [m for i, m in enumerate(mv) if i not in drop][-MAX_MOVES:]


def lanes(people: list[dict]) -> list[dict]:
    """Household people for the lanes: name, has a device, state now (home / away / None)."""
    out = []
    for r in people:
        if r.get("kind") != "household" or not r.get("name"):
            continue
        dev = r.get("state") != "no_device"
        now = r.get("state") if dev else r.get("estimate")
        out.append({"name": str(r["name"])[:60], "device": dev, "now": now if now in ("home", "away") else None})
    return out[:12]
