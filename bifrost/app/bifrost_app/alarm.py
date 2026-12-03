"""Alarm system in both directions (0.26).

Two directions, two kinds of entity, so Bifrost never confirms itself:

* **Bifrost → alarm system**: ``sensor.bifrost_alarm_recommendation`` with ``off`` / ``shell`` / ``armed``.
  Only Bifrost writes it. ``armed`` follows ``empty_confirmed``; ``shell`` means everybody is home and asleep.
* **Alarm system → Bifrost**: two entities the owner picks in Setup (e.g. ``input_select`` helpers that Loxone
  writes): the **actual state** (off / shell / armed) and **switched by** (person with NFC, code or button,
  automation, unknown). Bifrost only reads them.

Only a change made by a person is a proof: armed by a person = the house was empty; switched off by a person =
somebody came home. A change by an automation (or an unknown source) never proves anything – it may simply follow
Bifrost's own recommendation. Bifrost never writes the actual state and never disarms anything.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

OFF, SHELL, ARMED = "off", "shell", "armed"
BY_PERSON, BY_AUTOMATION, BY_UNKNOWN = "person", "automation", "unknown"
SHELL_SLEEP_MINUTES = 15  # "asleep" must hold this long before Bifrost recommends the shell
SHELL_QUIET_MINUTES = 15  # and no motion on the ground floor for this long
BY_WINDOW = timedelta(seconds=90)  # "switched by" may arrive shortly before or after the state change
HOME_PROOF = timedelta(minutes=30)  # switched off by a person: somebody is home for at least this long
SHELL_PROOF_MAX = timedelta(hours=12)  # 0.50: shell by a person: somebody is home until the next change, at most this long
ENTITY_DOMAINS = ("select", "input_select", "sensor", "text", "input_text", "alarm_control_panel", "binary_sensor", "input_boolean")
_ENTITY = re.compile(r"^[a-z_]+\.[a-z0-9_]{1,120}$")

_STATE_WORDS = {
    ARMED: ("armed_away", "armed_vacation", "armed", "scharf", "away", "weg", "on", "ein", "an", "true"),
    SHELL: ("armed_night", "armed_home", "armed_custom_bypass", "shell", "hülle", "huelle", "nur hülle", "nur huelle", "night", "nacht", "intern"),
    OFF: ("disarmed", "off", "aus", "unscharf", "false", "home", "daheim"),
}
_BY_WORDS = {
    BY_PERSON: ("person", "nfc", "code", "pin", "keypad", "taster", "button", "tag", "badge", "fingerprint", "finger", "user", "benutzer", "manuell", "manual"),
    BY_AUTOMATION: ("automation", "automatik", "auto", "bifrost", "timer", "zeitplan", "schedule", "script", "skript", "system"),
}


def normalize_state(value: object) -> str | None:
    """Map the alarm system's own words to off / shell / armed (None: unknown)."""
    s = str(value or "").strip().lower()
    if not s or s in ("unknown", "unavailable", "none"):
        return None
    for key in (SHELL, ARMED, OFF):  # shell first: "armed_night" must not read as "armed"
        if s in _STATE_WORDS[key]:
            return key
    for key in (SHELL, OFF, ARMED):
        if any(w in s for w in _STATE_WORDS[key] if len(w) > 3):
            return key
    return None


def normalize_by(value: object) -> str:
    """Map "switched by" texts to person / automation / unknown. A name of a person counts as person."""
    s = str(value or "").strip().lower()
    if not s or s in ("unknown", "unavailable", "none", "unbekannt", "-"):
        return BY_UNKNOWN
    for key in (BY_AUTOMATION, BY_PERSON):
        if any(re.search(rf"(^|[^a-z]){re.escape(w)}($|[^a-z])", s) for w in _BY_WORDS[key]):
            return key
    return BY_UNKNOWN


def validate_cfg(body: object) -> dict:
    """{state_entity, by_entity} – both optional (None removes). Raises ValueError."""
    if not isinstance(body, dict):
        raise ValueError("invalid body")
    out: dict = {}
    for key in ("state_entity", "by_entity"):
        v = body.get(key)
        if v in (None, ""):
            out[key] = None
            continue
        if not isinstance(v, str) or len(v) > 130 or not _ENTITY.match(v) or v.split(".", 1)[0] not in ENTITY_DOMAINS:
            raise ValueError(f"{key}: an entity of type {', '.join(ENTITY_DOMAINS)}")
        if v.startswith(("sensor.bifrost_", "binary_sensor.bifrost_")):
            raise ValueError(f"{key}: not one of Bifrost's own entities")
        out[key] = v
    if out["state_entity"] and out["state_entity"] == out["by_entity"]:
        raise ValueError("state and switched-by must be two different entities")
    return out


SHELL_HOLD = timedelta(minutes=20)  # 0.27.1: a short wake-up at night (bathroom) keeps the shell


def recommend(
    state: str,
    empty_confirmed: bool,
    asleep_since: datetime | None,
    last_ground_motion: datetime | None,
    now: datetime,
    prev: str | None = None,
    awake_since: datetime | None = None,
    morning: bool = False,
) -> str:
    """What Bifrost recommends for the alarm system right now.

    0.27.1 (maintainer): "shell" only while Bifrost says "asleep" – never in the evening before. Once given, a short
    wake-up at night keeps it: only ``SHELL_HOLD`` of continuous activity, somebody leaving or arriving, or the
    morning (end of the learned sleep window) ends it."""
    if empty_confirmed:
        return ARMED
    if state == "asleep" and asleep_since and now - asleep_since >= timedelta(minutes=SHELL_SLEEP_MINUTES):
        if last_ground_motion is None or now - last_ground_motion >= timedelta(minutes=SHELL_QUIET_MINUTES):
            return SHELL
    if prev == SHELL and not morning and state in ("asleep", "home", "unknown"):
        if state == "asleep" or awake_since is None or now - awake_since < SHELL_HOLD:
            return SHELL
    return OFF


def _t(v: object) -> datetime:
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def switched_by_at(events: list[dict], by_entity: str | None, t: datetime) -> str:
    """Who switched at time t: the "switched by" value set closest to t within BY_WINDOW."""
    if not by_entity:
        return BY_UNKNOWN
    best, best_d = BY_UNKNOWN, None
    for e in events:
        if e["entity_id"] != by_entity:
            continue
        d = abs((_t(e["ts"]) - t).total_seconds())
        if d <= BY_WINDOW.total_seconds() and (best_d is None or d < best_d):
            best, best_d = normalize_by(e.get("state")), d
    return best


def proof_spans(events: list[dict], cfg: dict | None) -> list[tuple[datetime, datetime | None, str, str]]:
    """(start, end, entity, means) for hindsight – only changes made by a person.

    armed by a person → "away" until the next change; switched off by a person → "home" for HOME_PROOF;
    0.50: shell by a person → "home" until the next change (at most SHELL_PROOF_MAX).
    Only hindsight reads these labels – never the live decision.
    """
    eid = (cfg or {}).get("state_entity")
    if not eid:
        return []
    by_eid = (cfg or {}).get("by_entity")
    mine = sorted((e for e in events if e["entity_id"] == eid), key=lambda e: str(e["ts"]))
    out: list[tuple[datetime, datetime | None, str, str]] = []
    for i, e in enumerate(mine):
        st = normalize_state(e.get("state"))
        t = _t(e["ts"])
        if st is None or switched_by_at(events, by_eid, t) != BY_PERSON:
            continue
        nxt = _t(mine[i + 1]["ts"]) if i + 1 < len(mine) else None
        if st == ARMED:
            out.append((t, nxt, eid, "away"))
        elif st == OFF:
            end = t + HOME_PROOF
            out.append((t, min(end, nxt) if nxt else end, eid, "home"))
        elif st == SHELL:
            end = t + SHELL_PROOF_MAX
            out.append((t, min(end, nxt) if nxt else end, eid, "home"))
    return out


def live_view(cfg: dict | None, states: dict[str, dict], events: list[dict]) -> dict:
    """Actual state for the UI and the live decision: {state, by, since, raw}."""
    eid = (cfg or {}).get("state_entity")
    if not eid:
        return {"configured": False}
    st = states.get(eid) or {}
    raw = st.get("state")
    since = st.get("last_changed")
    out = {"configured": True, "entity": eid, "raw": str(raw)[:64] if raw is not None else None, "state": normalize_state(raw), "since": since, "by": BY_UNKNOWN}
    by_eid = (cfg or {}).get("by_entity")
    if by_eid:
        out["by_entity"] = by_eid
        by_raw = (states.get(by_eid) or {}).get("state")
        out["by_raw"] = str(by_raw)[:64] if by_raw is not None else None
        try:
            t = _t(since) if since else None
        except ValueError:
            t = None
        out["by"] = switched_by_at(events, by_eid, t) if t and events else normalize_by(by_raw)
    return out
