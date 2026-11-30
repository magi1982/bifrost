"""0.27: the app → bridge channel for the dashboard card, and open walls for the live logic (service side)."""

from __future__ import annotations

import json
import logging
import threading
import time
from datetime import UTC, datetime

from . import bridge as _bridge
from . import cardfeed
from . import house as _house
from .housemap import open_pairs
from .people import is_room_source

LOG = logging.getLogger(__name__.rsplit(".", 1)[0] + ".service")
CHECK_S = 300  # look for the bridge again every 5 min while it is missing or too old


class CardMixin:
    """Mixed into BifrostService; uses its attributes (store, brain, client, floors …)."""

    def _card_floors(self) -> list[dict]:
        maps = self._maps()
        with self._lock:
            levels = {v.get("floor"): v.get("level") for v in dict(self.floors).values()}
        floors = [{"name": f, "level": levels.get(f), "map": m} for f, m in maps.items()]
        return sorted(floors, key=lambda f: (f["level"] is None, f["level"] if isinstance(f["level"], int) else 0, f["name"]))

    def card_map(self, now: datetime | None = None) -> dict:
        cfg = self._alarm_cfg() if hasattr(self, "_alarm_cfg") else {}
        return cardfeed.map_payload(self._card_floors(), (cfg or {}).get("state_entity"), now or datetime.now(UTC))

    def card_live(self, now: datetime | None = None) -> dict:
        now = now or datetime.now(UTC)
        with self._lock:
            floor_of = {a: v.get("floor") for a, v in dict(self.floors).items()}
        people = self.brain.people.all()
        room_src = {p.id: [e for e in p.sources if is_room_source(e, self.brain.meta.get(e))] for p in people}
        av = _house.avatars(people, room_src, self._states, set(floor_of), now)
        return cardfeed.live_payload(av, [r for r in (self._ble_rows or []) if not r.get("hidden")], floor_of, now)

    def sync_open_walls(self) -> None:
        """Open walls → area pairs for the people count (blocks.Detector)."""
        pairs: set = set()
        for m in self._maps().values():
            pairs |= open_pairs(m)
        with self._lock:
            area_of = {eid: e.info.area for eid, e in self.snap.entities.items() if e.info.area}
        self.brain.detector.area_of = area_of
        self.brain.detector.open_pairs = pairs

    def _card_loop(self) -> None:
        last_map, last_map_t, last_live, last_check, ok, last_walls = None, 0.0, None, -1e9, False, -1e9
        while not self._stop.is_set():
            mono = time.monotonic()
            try:
                if mono - last_walls >= 60:
                    last_walls = mono
                    self.sync_open_walls()
                if not ok and mono - last_check >= CHECK_S:
                    last_check = mono
                    try:
                        info = self.client.bridge_info()
                        ok = _bridge._ver(info.get("version")) >= _bridge._ver(cardfeed.MIN_BRIDGE)
                    except Exception:  # noqa: BLE001 – not installed or not set up: try again later
                        ok = False
                if ok:
                    now = datetime.now(UTC)
                    m = self.card_map(now)
                    key = json.dumps(m["floors"], sort_keys=True) + str(m["protection"])
                    payload = {}
                    if key != last_map or mono - last_map_t >= cardfeed.MAP_EVERY_S:
                        payload["map"] = m
                    live = self.card_live(now)
                    if "map" in payload or not cardfeed.same_live(last_live, live):
                        payload["live"] = live
                    if payload:
                        self.client.card_publish(payload)
                        if "map" in payload:
                            last_map, last_map_t = key, mono
                        last_live = live
            except Exception as err:  # noqa: BLE001 – the card must never stop Bifrost
                LOG.debug("Card channel: %s", err)
                ok, last_map, last_live = False, None, None
                if hasattr(self.client, "card_close"):
                    self.client.card_close()
            self._stop.wait(cardfeed.LIVE_EVERY_S)

    def start_card(self) -> None:
        if hasattr(self.client, "card_publish"):
            threading.Thread(target=self._card_loop, name="bifrost-card", daemon=True).start()
