"""Record a real day as an anonymised golden day – locally, nothing leaves the machine.

    python3 tools/record_golden.py /path/to/bifrost.db 2026-11-29 out.json [hours]

Takes the events of one day from a copy of the Bifrost database and writes a golden day for
``tests/golden``: entity ids are replaced by "<domain>.<category>_<n>", names by "Signal <n>", attributes by
their device class only. The truth comes from hindsight (certainly home → "occupied", certainly empty →
"away"); unclear minutes are left out. Check the file before you share it.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bifrost" / "app"))

from bifrost_app import hindsight  # noqa: E402
from bifrost_app.store import Store  # noqa: E402

KEEP = ("motion", "openings", "manual", "media", "devices", "mode_home", "mode_away", "mode_learn", "security", "proof", "access", "network")


def record(db: str, day: str, hours: int = 24) -> dict:
    start = datetime.fromisoformat(day).replace(tzinfo=UTC)
    end = start + timedelta(hours=hours)
    store = Store(db)
    events = [e for e in reversed(store.events_since(start - timedelta(days=2), limit=500000))]
    meta = {e["entity_id"]: {"category": e.get("category") or ""} for e in events}
    house = store.get_obj("model", "house") or {}
    hind = hindsight.label(events, meta, house.get("sides", {}), set(), [])
    names: dict[str, str] = {}
    ents: dict[str, dict] = {}
    include: dict[str, str] = {}

    def anon(eid: str, cat: str) -> str:
        if eid not in names:
            dom = eid.split(".", 1)[0]
            names[eid] = f"{dom}.{cat or 'signal'}_{len(names) + 1}"
            ents[names[eid]] = {"name": f"Signal {len(names)}", "attrs": {}}
            include[names[eid]] = cat
        return names[eid]

    initial: dict[str, str] = {}
    changes: list[list] = []
    for e in events:
        cat = e.get("category") or ""
        if cat not in KEEP or e["entity_id"].startswith("bifrost."):
            continue
        t = datetime.fromisoformat(str(e["ts"]))
        a = anon(e["entity_id"], cat)
        st = "home" if e.get("kind") == "home" else "not_home" if e.get("kind") == "away" else str(e.get("state") or "")
        if a.startswith("binary_sensor."):
            st = "on" if e.get("kind") == "on" else "off" if e.get("kind") == "off" else st
        if t < start:
            initial[a] = st
        elif t < end:
            changes.append([int((t - start).total_seconds() // 60), a, st])
    truth = []
    for s in hind["segments"]:
        lab = {"home": "occupied", "empty": "away"}.get(s["label"])
        a, b = max(s["start"], start), min(s["end"], end)
        if lab and b > a:
            truth.append([int((a - start).total_seconds() // 60), int((b - start).total_seconds() // 60), lab])
    return {
        "name": f"Recorded day ({hours} h, anonymised)",
        "start": start.isoformat(),
        "minutes": hours * 60,
        "entities": ents,
        "include": include,
        "initial": initial,
        "changes": changes,
        "truth": truth,
        "expect": {"max_wrong_empty_min": 0},
    }


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    out = record(sys.argv[1], sys.argv[2], int(sys.argv[4]) if len(sys.argv) > 4 else 24)
    Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(out['changes'])} changes, {len(out['entities'])} signals, {len(out['truth'])} truth spans → {sys.argv[3]}")
