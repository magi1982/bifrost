"""0.27.1: Bifrost's own entities through the bridge (instead of MQTT).

The Bifrost app sends rows ``{uid, entity_id, state, attrs, name, device_class, unit, icon, state_class, expire}``
and a list of uids to remove. Pure validation here – no Home Assistant imports, so it is easy to test.

* ``uid`` is the fixed key (the entity's unique_id). Renaming in Bifrost or in Home Assistant keeps the entity.
* ``entity_id`` is only the wish for a new entity; Home Assistant keeps the one the owner chose.
* ``expire`` (s): without a new value for this long the entity is unavailable – a stale "empty confirmed" can never
  stay "on" (fail closed).
"""

from __future__ import annotations

import json
import re

ENTITY_ID = re.compile(r"^(sensor|binary_sensor)\.bifrost_[a-z0-9_]{1,80}$")
UID = re.compile(r"^[a-z0-9_]{1,120}$")
WORD = re.compile(r"^[a-z0-9_]{1,40}$")
MAX_ROWS = 300
MAX_ATTR_BYTES = 8000


class EntityDataError(ValueError):
    pass


def _str(v: object, n: int) -> str | None:
    if v is None:
        return None
    if not isinstance(v, str | int | float | bool):
        raise EntityDataError("value must be text")
    return str(v)[:n]


def row(r: object) -> dict:
    if not isinstance(r, dict):
        raise EntityDataError("row must be an object")
    uid, eid = r.get("uid"), r.get("entity_id")
    if not isinstance(uid, str) or not UID.match(uid):
        raise EntityDataError("uid")
    if not isinstance(eid, str) or not ENTITY_ID.match(eid):
        raise EntityDataError("entity_id")
    attrs = r.get("attrs") or {}
    if not isinstance(attrs, dict):
        raise EntityDataError("attrs")
    try:
        if len(json.dumps(attrs, default=str)) > MAX_ATTR_BYTES:
            raise EntityDataError("attrs too large")
    except (TypeError, ValueError) as err:
        raise EntityDataError("attrs") from err
    out = {
        "uid": uid,
        "entity_id": eid,
        "domain": eid.split(".", 1)[0],
        "state": _str(r.get("state"), 255),
        "attrs": {str(k)[:60]: v for k, v in attrs.items() if k not in ("friendly_name", "icon", "device_class", "unit_of_measurement", "state_class")},
        "name": _str(r.get("name"), 120) or eid.split(".", 1)[1],
        "icon": _str(r.get("icon"), 60),
        "unit": _str(r.get("unit"), 20),
    }
    for key in ("device_class", "state_class"):
        v = r.get(key)
        out[key] = v if isinstance(v, str) and WORD.match(v) else None
    exp = r.get("expire")
    out["expire"] = int(exp) if isinstance(exp, int | float) and 10 <= exp <= 3600 else None
    return out


def accept(msg: dict) -> tuple[list[dict], list[str]]:
    """(rows, uids to remove) from one ``bifrost_bridge/entities`` message. Raises EntityDataError."""
    rows = msg.get("entities") or []
    remove = msg.get("remove") or []
    if not isinstance(rows, list) or not isinstance(remove, list) or len(rows) > MAX_ROWS or len(remove) > MAX_ROWS:
        raise EntityDataError("entities / remove must be short lists")
    out = [row(r) for r in rows]
    gone = [u for u in remove if isinstance(u, str) and UID.match(u)]
    return out, gone
