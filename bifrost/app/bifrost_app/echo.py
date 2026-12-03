"""Echo guard (0.22) – Bifrost must never learn from its own result.

Another system may act on Bifrost's entities: Loxone sets "operating mode away" and arms the alarm when
``binary_sensor.bifrost_empty_confirmed`` turns on. If that mode or that alarm state came back as a signal,
Bifrost would confirm itself. So Bifrost records every change of its own binary entities and checks every
mode and security signal: a signal whose changes follow Bifrost's own changes (≥ ECHO_MIN times within
WINDOW, ≥ ECHO_SHARE of its changes) "follows Bifrost" and is neither learned from nor used for the decision.
The owner can say it is set by a person (a whitelist); an alarm armed away right after Bifrost's signal is
no certain "empty" in hindsight unless a person unlocked/armed it (an access event just before).
"""

from __future__ import annotations

import json
from bisect import bisect_right
from datetime import UTC, datetime, timedelta

WINDOW = timedelta(minutes=5)
ECHO_MIN = 3
ECHO_SHARE = 0.7
KEEP = 2000
WATCHED = ("mode_home", "mode_away", "mode_learn", "security", "proof")
CONFIRMED = "binary_sensor.bifrost_empty_confirmed"
PERSON_BEFORE = timedelta(minutes=2)


def _t(v) -> datetime:  # noqa: ANN001
    return v if isinstance(v, datetime) else datetime.fromisoformat(str(v))


def load(store) -> list[list]:  # noqa: ANN001
    """Bifrost's own changes: [[iso ts, entity_id, state], …] oldest first."""
    try:
        v = json.loads(store.get_value("own_changes") or "[]")
    except ValueError:
        return []
    return [x for x in v if isinstance(x, list) and len(x) == 3] if isinstance(v, list) else []


def record(store, entity_id: str, state: str, ts: datetime | None = None) -> None:  # noqa: ANN001
    ts = ts or datetime.now(UTC)
    v = load(store)
    v.append([ts.astimezone(UTC).isoformat(timespec="seconds"), entity_id, str(state)[:16]])
    store.set_value("own_changes", json.dumps(v[-KEEP:]))


def whitelist(store) -> set[str]:  # noqa: ANN001
    try:
        v = json.loads(store.get_value("echo_ok") or "[]")
    except ValueError:
        return set()
    return {str(x) for x in v} if isinstance(v, list) else set()


def set_person_made(store, entity_id: str, on: bool) -> set[str]:  # noqa: ANN001
    """The owner says: this signal is set by a person, not by Bifrost (on) – or takes that back."""
    w = whitelist(store)
    (w.add if on else w.discard)(entity_id)
    store.set_value("echo_ok", json.dumps(sorted(w)))
    return w


def detect(events: list[dict], own: list[list], meta: dict[str, dict], ok: set[str] | None = None) -> dict[str, dict]:
    """Per watched signal: how many of its changes came within WINDOW after a change of Bifrost's own entities."""
    times = sorted(_t(x[0]) for x in own)
    out: dict[str, dict] = {}
    for e in events:
        eid = e["entity_id"]
        if (meta.get(eid) or {}).get("category") not in WATCHED or e.get("kind") not in ("on", "off", "change", "auto"):
            continue
        t = _t(e["ts"])
        r = out.setdefault(eid, {"changes": 0, "echo": 0})
        r["changes"] += 1
        i = bisect_right(times, t)
        if i and t - times[i - 1] <= WINDOW:
            r["echo"] += 1
    for eid, r in out.items():
        r["share"] = round(r["echo"] / r["changes"], 2) if r["changes"] else 0.0
        r["follows"] = r["echo"] >= ECHO_MIN and r["share"] >= ECHO_SHARE and eid not in (ok or set())
        r["person_made"] = eid in (ok or set())
    return out


def confirmed_on(own: list[list]) -> list[datetime]:
    """Moments Bifrost's "empty confirmed" turned on."""
    return sorted(_t(x[0]) for x in own if x[1] == CONFIRMED and x[2] == "on")


def armed_by_bifrost(t: datetime, confirmed: list[datetime], events: list[dict]) -> bool:
    """An alarm armed at t right after Bifrost's "empty confirmed" – unless a person armed it (access just before)."""
    i = bisect_right(confirmed, t)
    if not i or t - confirmed[i - 1] > WINDOW:
        return False
    return not any(e.get("kind") == "access" and timedelta(0) <= t - _t(e["ts"]) <= PERSON_BEFORE for e in events)


def by_person(t: datetime, events: list[dict]) -> bool:
    """0.50: an access event (code, NFC, key) just before t – a person did it, not an automation."""
    return any(e.get("kind") == "access" and timedelta(0) <= t - _t(e["ts"]) <= PERSON_BEFORE for e in events)
