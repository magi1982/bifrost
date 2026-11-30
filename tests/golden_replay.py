"""Replay a recorded day through the whole pipeline (0.26 "golden days").

A golden day is a JSON file (example data or an anonymised recording from ``tools/record_golden.py``):

    {"name": "...", "start": "2026-11-02T05:00:00+00:00", "minutes": 1440,
     "entities": {"device_tracker.t1": {"name": "Tracker 1", "attrs": {...}, "device_id": "d1", "platform": "..."}, ...},
     "initial": {"device_tracker.t1": "home", ...},
     "changes": [[minute, "entity_id", "state", {"attrs": ...}?], ...],
     "truth": [[from_minute, to_minute, "home" | "asleep" | "away"], ...],
     "expect": {"min_right_pct": 90, "max_wrong_empty_min": 0}}

The replay runs the real ``BifrostService`` with a fake Home Assistant and a fake clock: every change goes through
the live stream path, and ``evaluate()`` runs once a minute. The result is compared with the truth minute by minute.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from bifrost_app import brain as _brain
from bifrost_app import service as _service
from bifrost_app.service import BifrostService
from bifrost_app.store import Store

GOLDEN = Path(__file__).parent / "golden"


class _Clock:
    now = datetime(2026, 1, 1, tzinfo=UTC)


class _Meta(type):
    def __instancecheck__(cls, obj: object) -> bool:
        return isinstance(obj, datetime)


class _FakeDatetime(datetime, metaclass=_Meta):
    @classmethod
    def now(cls, tz=None):  # noqa: ANN001, ANN206
        return _Clock.now if tz else _Clock.now.replace(tzinfo=None)


class _HA:
    def __init__(self, day: dict) -> None:
        self.day = day
        self.published: dict = {}
        self.states: dict[str, dict] = {}

    def set(self, eid: str, state: str, t: datetime, attrs: dict | None = None) -> None:
        e = self.day["entities"].get(eid, {})
        prev = self.states.get(eid)
        changed = prev is None or prev["state"] != state
        self.states[eid] = {
            "entity_id": eid,
            "state": state,
            "last_changed": t.isoformat() if changed else prev["last_changed"],
            "last_updated": t.isoformat(),
            "attributes": {"friendly_name": e.get("name", eid), **(e.get("attrs") or {}), **(attrs or {})},
        }

    def get_states(self) -> list[dict]:
        return list(self.states.values())

    def registries(self) -> dict:
        ents = [{"entity_id": k, "platform": v.get("platform", "zha"), "device_id": v.get("device_id"), "area_id": (v.get("area") or "").lower() or None} for k, v in self.day["entities"].items()]
        areas = sorted({v["area"] for v in self.day["entities"].values() if v.get("area")})
        return {"entities": ents, "devices": [], "areas": [{"area_id": a.lower(), "name": a} for a in areas], "floors": []}

    def set_state(self, eid: str, state: str, attrs: dict) -> None:
        self.published[eid] = (state, attrs)

    def get_calendar(self, *a) -> list:  # noqa: ANN002
        return []

    def get_config(self) -> dict:
        return {"language": "en"}


def load(name: str) -> dict:
    return json.loads((GOLDEN / name).read_text())


def replay(day: dict, db: str, monkeypatch) -> dict:  # noqa: ANN001
    """Run the day; returns {"said": [state per minute], "score": {...}}."""
    monkeypatch.setattr(_service, "datetime", _FakeDatetime)
    monkeypatch.setattr(_brain, "datetime", _FakeDatetime)
    start = datetime.fromisoformat(day["start"])
    _Clock.now = start
    ha = _HA(day)
    for eid, st in day["initial"].items():
        ha.set(eid, st, start - timedelta(hours=1))
    svc = BifrostService(ha, Store(db), {"shadow_mode": True, "publish_entities": False, **day.get("options", {})})
    for eid, cat in (day.get("include") or {}).items():
        svc.store.set_override(eid, "included", cat, None)
    svc.scan()
    svc.brain.started_at = start - timedelta(hours=1)
    changes: dict[int, list] = {}
    for ch in day["changes"]:
        changes.setdefault(int(ch[0]), []).append(ch)
    said: list[str] = []
    for m in range(int(day["minutes"])):
        t = start + timedelta(minutes=m)
        _Clock.now = t
        for ch in changes.get(m, []):
            attrs = ch[3] if len(ch) > 3 else None
            ha.set(ch[1], ch[2], t, attrs)
            svc.on_state_changed(ch[1], ch[2], t, "device", attrs)
        said.append(svc.evaluate().state)
    return {"said": said, "score": score(said, day["truth"])}


def score(said: list[str], truth: list) -> dict:
    """Minute by minute: right / wrong_empty / wrong_home / wrong_sleep / unclear."""
    want: dict[int, str] = {}
    for a, b, lab in truth:
        for m in range(int(a), int(b)):
            want[m] = lab
    out = {"right": 0, "wrong_empty": 0, "wrong_home": 0, "wrong_sleep": 0, "unclear": 0, "known": 0}
    for m, s in enumerate(said):
        w = want.get(m)
        if w is None:
            continue
        out["known"] += 1
        if s in ("unknown", "leaving"):
            out["unclear"] += 1
        elif w == "away":
            out["right" if s == "away" else "wrong_home"] += 1
        elif s == "away":
            out["wrong_empty"] += 1
        elif w == "occupied":  # recorded days: hindsight knows "somebody is in", not whether awake
            out["right" if s in ("home", "asleep", "arriving") else "wrong_sleep"] += 1
        elif w == "asleep":
            out["right" if s == "asleep" else "wrong_sleep"] += 1
        else:
            out["right" if s in ("home", "arriving") else "wrong_sleep"] += 1
    out["right_pct"] = round(100 * out["right"] / out["known"]) if out["known"] else None
    return out
