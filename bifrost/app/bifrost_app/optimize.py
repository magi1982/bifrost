"""Setup optimisations: where the category or the on/off of a signal differs from what works best.

Since 0.6 there are no roles to set: the role follows from the category, the name and what Bifrost
learned. Every finding is one suggestion for one entity; the user applies or hides each one.

0.26.2 (maintainer): two kinds of suggestions.

* **blocker** (red) – a setting or a sensor that makes a goal impossible (home / away / asleep, learning, alarm).
  Shown first, with the goal it blocks. It stays until it is fixed or the owner hides it ("on purpose").
* **improve** – makes Bifrost faster, surer or quieter.

Every item says what it is about (``facts``: area, state, numbers, time span) and what changes when the owner
accepts (``effect``). ``action`` says how the UI applies it: ``entity`` (status/category), ``floor_group``,
``pets_floor`` or ``none`` (the owner fixes it in HA or in the People tab).
"""

from __future__ import annotations

import re
from datetime import datetime

GUEST_WORDS = re.compile(r"\bgast|gäste|guest", re.I)
SLEEP_WORDS = re.compile(r"schlaf|sleep|nachtmodus|night.?mode|bettzeit|bedtime", re.I)
AWAY_WORDS = re.compile(r"ferien|urlaub|holiday|vacation|abwesen|away.?mode", re.I)
OPENING_CLASSES = {"door", "garage_door", "window", "opening"}
MOTION_CLASSES = {"motion", "occupancy", "presence"}
# rarely used is normal for these – a window closed for days in winter, a cellar door – never "switch off" for that
NEVER_OFF_FOR_LOW_USE = ("openings", "access", "security")
BLOCKER, IMPROVE = "blocker", "improve"


def _sug(e: dict, key: str, status: str | None = None, category: str | None = None, detail: str = "") -> dict:
    return {
        "entity_id": e["entity_id"],
        "name": e.get("name") or e["entity_id"],
        "key": key,
        "level": IMPROVE,
        "goal": [],
        "detail": detail,
        "current": {"status": e.get("status"), "category": e.get("category")},
        "suggest": {"status": status or e.get("status"), "category": category or e.get("category")},
        "action": {"type": "entity"},
        "facts": _facts(e),
    }


def _facts(e: dict, value: dict | None = None, problem: dict | None = None) -> dict:
    """What the card shows about the entity: area, device class, state, and the numbers Bifrost observed."""
    f: dict = {k: e.get(k) for k in ("area", "device_class", "state", "integration") if e.get(k) not in (None, "")}
    if e.get("user_set"):
        f["user_set"] = True
    v = value or {}
    for k in ("changes_per_day", "hold_s", "weight", "duplicate_of", "reason"):
        if v.get(k) is not None:
            f[k] = v[k]
    if problem:
        for k in ("problem", "detail", "days", "ons", "median_ons", "unavailable_share"):
            if problem.get(k) is not None:
                f["doctor_" + k] = problem[k]
    return f


def suggestions(  # noqa: C901
    entities: list[dict],
    door_roles: dict[str, dict] | None = None,
    doctor: list[dict] | None = None,
    dismissed: set[str] | None = None,
    values: dict[str, dict] | None = None,
    outside: set[str] | None = None,
    person_sleep: set[str] | None = None,
    floor_groups: set[str] | None = None,
) -> list[dict]:
    """All "improve" optimisations for the scanned entities (dicts as in the Setup view)."""
    values = values or {}
    problems = {p["entity_id"]: p for p in doctor or []}
    dismissed = dismissed or set()
    outside = outside or set()
    person_sleep = person_sleep or set()
    floor_groups = floor_groups or set()
    out: list[dict] = []
    for e in entities:
        eid, dc, domain = e["entity_id"], (e.get("device_class") or "").lower(), e.get("domain") or e["entity_id"].split(".", 1)[0]
        text = f"{e.get('name') or ''} {eid}"
        status, cat = e.get("status"), e.get("category")
        used = status == "included"
        found: list[dict] = []
        v = values.get(eid) or {}
        p = problems.get(eid)

        if e.get("disabled") and used:
            found.append(_sug(e, "disabled_in_ha", status="ignored"))
        elif domain == "binary_sensor" and dc in OPENING_CLASSES:
            if not used and status != "ignored":
                found.append(_sug(e, "opening_off", status="included", category="openings"))
            elif used and cat != "openings":
                found.append(_sug(e, "opening", category="openings"))
        elif domain == "binary_sensor" and dc in MOTION_CLASSES:
            if eid in outside:
                pass  # 0.26.2: outdoor motion is never "the strongest indoor signal"
            elif not used and status != "ignored":
                found.append(_sug(e, "motion_off", status="included", category="motion"))
            elif used and cat != "motion" and not e.get("user_set"):
                found.append(_sug(e, "motion", category="motion"))
        elif domain in ("input_boolean", "switch") and used and not e.get("user_set"):
            if eid in person_sleep:
                pass  # 0.26.2: a person's sleep switch is a hint for that person – never the house's sleep mode
            elif (GUEST_WORDS.search(text) or SLEEP_WORDS.search(text)) and cat != "mode_home":
                found.append(_sug(e, "mode_home", category="mode_home"))
            elif AWAY_WORDS.search(text) and cat != "mode_away":
                found.append(_sug(e, "mode_away", category="mode_away"))
        elif domain in ("vacuum", "lawn_mower") and used and cat != "noise":
            # 0.26.2: a robot stays a noise source – Bifrost learns which motion sensors it triggers (0.24)
            found.append(_sug(e, "robot", category="noise"))
        elif domain == "alarm_control_panel" and used and cat != "security":
            found.append(_sug(e, "alarm", category="security"))
        elif e.get("guess_category") == "access" and cat != "access" and status != "ignored":
            found.append(_sug(e, "identity", status="included", category="access"))
        elif domain == "calendar" and used and cat != "calendar":
            found.append(_sug(e, "calendar", category="calendar"))

        if used and not cat and not found:
            g = e.get("guess_category")
            if g:
                found.append(_sug(e, "no_category", category=g))
        rare_ok = cat in NEVER_OFF_FOR_LOW_USE
        if used and p and p.get("problem") in ("dead", "gaps") and not found and not (rare_ok and p.get("problem") == "dead"):
            found.append(_sug(e, "doctor_" + p["problem"], status="ignored", detail=p.get("detail", "")))
        if used and p and p.get("problem") == "stuck" and not found:  # 0.33: a hint only – Bifrost changes nothing
            found.append(_sug(e, "doctor_stuck", detail=p.get("detail", "")))
        if used and not found and v.get("verdict") in ("nothing", "slow"):
            if v.get("reason") == "long_hold" and cat == "motion":
                if eid not in floor_groups:
                    s = _sug(e, "floor_group")
                    s["action"] = {"type": "floor_group"}
                    found.append(s)
            elif not (rare_ok and v.get("reason") in ("hardly_changes", "no_information")):
                # Bifrost learned that this signal brings nothing – it only suggests, the owner decides
                found.append(_sug(e, "value_" + v["verdict"], status="ignored", detail=v.get("reason", "")))

        for f in found:
            f["facts"] = _facts(e, v, p)
            if f"{eid}|{f['key']}" in dismissed:
                continue
            if f["action"]["type"] == "entity" and f["suggest"] == f["current"]:
                continue
            out.append(f)
    order = {"opening_off": 0, "motion_off": 1, "floor_group": 2, "disabled_in_ha": 3, "identity": 4, "mode_home": 5}
    return sorted(out, key=lambda x: (order.get(x["key"], 9), x["name"].lower()))


def _blk(key: str, goal: list[str], name: str, facts: dict, entity_id: str | None = None, action: dict | None = None) -> dict:
    return {
        "entity_id": entity_id or f"bifrost.{key}",
        "name": name,
        "key": key,
        "level": BLOCKER,
        "goal": goal,
        "detail": "",
        "current": {},
        "suggest": {},
        "action": action or {"type": "none"},
        "facts": facts,
    }


def blockers(ctx: dict, now: datetime) -> list[dict]:  # noqa: C901
    """Red suggestions: things that stop Bifrost from reaching a goal. ``ctx`` is built by the service."""
    out: list[dict] = []
    dismissed = ctx.get("dismissed") or set()
    # learning stopped
    for step, st in (ctx.get("learn_steps") or {}).items():
        if not st.get("ok", True):
            out.append(_blk("learn_failed", ["learning", "patterns"], step, {"step": step, "since": st.get("since"), "error": st.get("error")}, entity_id=f"bifrost.learn.{step}"))
    # pets set, but every motion sensor counts as "pets reach it"
    pets = ctx.get("pets") or {}
    floors = pets.get("floors") or {}
    if pets.get("kind", "none") != "none" and floors and not any(f.get("pet_free") for f in floors.values()):
        for floor, f in sorted(floors.items()):
            out.append(
                _blk(
                    "pets_everywhere",
                    ["away", "asleep"],
                    floor,
                    {"floor": floor, "sensors": f.get("sensors", 0), "pet_free": f.get("pet_free", 0)},
                    entity_id=f"bifrost.pets.{floor}",
                    action={"type": "pets_floor", "floor": floor},
                )
            )
    # a person's only source is almost never home
    for p in ctx.get("people") or []:
        share = p.get("home_share")
        if share is not None and p.get("days", 0) >= 2 and share < 0.05 and p.get("kind") == "household":
            out.append(
                _blk(
                    "source_never_home",
                    ["home"],
                    p["name"],
                    {"source": p.get("source"), "home_min": p.get("home_min"), "days": p.get("days"), "share_pct": round(100 * share, 1)},
                    entity_id=f"bifrost.person.{p['id']}",
                )
            )
    # a mode switched at the same minute every day – a timer, not a person
    for t in ctx.get("timers") or []:
        out.append(_blk("timer_mode", ["asleep", "home"], t.get("name") or t["entity_id"], {"time": t.get("time"), "days": t.get("days"), "category": t.get("category")}, entity_id=t["entity_id"]))
    # per-person sleep switch counted for the whole house
    for s in ctx.get("person_sleep_blockers") or []:
        out.append(
            _blk(
                "person_sleep_house",
                ["asleep"],
                s.get("name") or s["entity_id"],
                {"category": s.get("category")},
                entity_id=s["entity_id"],
                action={"type": "entity", "status": "included", "category": "mode_learn"},
            )
        )
    # a sleep or guest Blocker on for more than 24 h
    for b in ctx.get("long_blockers") or []:
        out.append(_blk("blocker_long", ["away"], b.get("name") or b["entity_id"], {"hours": b.get("hours"), "state": b.get("state")}, entity_id=b["entity_id"]))
    # motion stuck on
    for s in ctx.get("stuck") or []:
        out.append(
            _blk(
                "motion_stuck",
                ["away"],
                s.get("name") or s["entity_id"],
                {"hours": s.get("hours"), "area": s.get("area")},
                entity_id=s["entity_id"],
                action={"type": "entity", "status": "ignored", "category": s.get("category")},
            )
        )
    ent = ctx.get("entrances") or {}
    if ent.get("days", 0) >= 7 and ent.get("doors", 0) and not ent.get("with_direction"):
        out.append(_blk("no_entrance", ["away", "alarm"], "", {"doors": ent.get("doors"), "days": ent.get("days")}))
    if pets.get("kind", "none") != "none" and ctx.get("activity_without_pets") == 0:
        out.append(_blk("no_pet_free_activity", ["home", "away"], "", {"pets": pets.get("kind")}))
    if ctx.get("bridge_entities") is False:
        # 0.27.1 (maintainer): entities only through the Bifrost Bridge – MQTT is the fallback for one release only
        out.append(_blk("bridge_missing", ["home", "alarm"], "Bifrost Bridge", {"mode": ctx.get("outlet_mode")}))
    health = ctx.get("health")
    if health is not None and health < 90:
        out.append(_blk("health_low", ["alarm"], "", {"health": health, "missing": ctx.get("missing", [])[:5]}))
    return [b for b in out if f"{b['entity_id']}|{b['key']}" not in dismissed]


def timer_modes(seen: dict[str, list], meta: dict[str, dict], names: dict[str, str], min_days: int = 3, window: int = 5) -> list[dict]:
    """Modes that switch on at the same minute (±window) on at least ``min_days`` days (OriginLearner data)."""
    out = []
    for eid, rows in (seen or {}).items():
        cat = (meta.get(eid) or {}).get("category") or ""
        if not cat.startswith("mode"):
            continue
        by_min: dict[int, set] = {}
        for day, minute in rows:
            by_min.setdefault(int(minute), set()).add(day)
        best_m, best_days = None, set()
        for m in by_min:
            days = set()
            for m2, d2 in by_min.items():
                if min(abs(m2 - m), 1440 - abs(m2 - m)) <= window:
                    days |= d2
            if len(days) > len(best_days):
                best_m, best_days = m, days
        if best_m is not None and len(best_days) >= min_days:
            out.append({"entity_id": eid, "name": names.get(eid, eid), "time": f"{best_m // 60:02d}:{best_m % 60:02d}", "days": len(best_days), "category": cat})
    return out
