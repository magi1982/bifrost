"""0.29: fresh air and windows left open (pure logic).

* Air: rooms without a ventilation system (e.g. a basement) – a CO₂ / eCO₂ sensor (ESP32, …) above 1000 ppm says
  "air the room", above 1400 ppm "air it now". Back below 900 ppm the hint ends (no flicker around one value).
* Windows left open: when the house turns "away" or "asleep" while windows are open, they were left open – once per
  change, with the list of windows. Bifrost reports only; it switches nothing.
"""

from __future__ import annotations

import re
from datetime import datetime

AIR_ON, AIR_URGENT, AIR_OFF = 1000.0, 1400.0, 900.0
CO2 = re.compile(r"(^|[_\s.])(e?co2|eco₂|co₂|carbon_dioxide|kohlendioxid)([_\s.]|$)", re.I)


def is_co2(entity_id: str, name: str | None, device_class: str | None, unit: str | None) -> bool:
    """A CO₂ or eCO₂ sensor in ppm (device class, or "co2"/"eco2" in its id or name)."""
    return (device_class or "") == "carbon_dioxide" or ((unit or "").lower() == "ppm" and bool(CO2.search(f"{entity_id} {name or ''}")))


class AirWatch:
    def __init__(self) -> None:
        self.need: dict[str, dict] = {}  # area → {"ppm", "level", "since", "entity_id"}
        self.left_open: list[str] = []
        self._prev_state: str | None = None

    def air(self, values: list[tuple[str, str | None, float]], now: datetime) -> dict[str, dict]:
        """values: (entity_id, area, ppm). The highest value per area counts."""
        best: dict[str, tuple[str, float]] = {}
        for eid, area, ppm in values:
            key = area or eid
            if key not in best or ppm > best[key][1]:
                best[key] = (eid, ppm)
        for key, (eid, ppm) in best.items():
            cur = self.need.get(key)
            if ppm >= AIR_ON or (cur and ppm > AIR_OFF):
                level = "urgent" if ppm >= AIR_URGENT else "air"
                self.need[key] = {"ppm": round(ppm), "level": level, "since": (cur or {}).get("since") or now.isoformat(timespec="minutes"), "entity_id": eid}
            elif cur:
                del self.need[key]
        for key in [k for k in self.need if k not in best]:
            del self.need[key]
        return self.need

    def windows(self, state: str, open_windows: list[str]) -> list[str] | None:
        """Called every evaluation. Returns the windows left open at the moment the house turned away/asleep."""
        prev, self._prev_state = self._prev_state, state
        if state in ("away", "asleep") and prev is not None and prev != state and prev not in ("away", "asleep") and open_windows:
            self.left_open = sorted(open_windows)
            return self.left_open
        if not open_windows:
            self.left_open = []
        else:
            self.left_open = [w for w in self.left_open if w in open_windows]
        return None
