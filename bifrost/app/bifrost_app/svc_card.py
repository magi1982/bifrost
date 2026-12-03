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


class CardMixin:
    """Mixed into BifrostService; uses its attributes (store, brain, client, floors …)."""

    def _card_floors(self) -> list[dict]:
        maps = self._maps()
        with self._lock:
            levels = {v.get("floor"): v.get("level") for v in dict(self.floors).values()}
        show = getattr(self, "gw_display", None)  # 0.51: a display with Bluetooth is no gateway on the card either
        floors = [{"name": f, "level": levels.get(f), "map": show(m) if show else m} for f, m in maps.items()]
        return sorted(floors, key=lambda f: (f["level"] is None, f["level"] if isinstance(f["level"], int) else 0, f["name"]))

    def card_map(self, now: datetime | None = None) -> dict:
        cfg = self._alarm_cfg() if hasattr(self, "_alarm_cfg") else {}
        cols = self.map_colors() if hasattr(self, "map_colors") else None
        wcfg = self.weather_cfg() if hasattr(self, "weather_cfg") else None
        return cardfeed.map_payload(self._card_floors(), (cfg or {}).get("state_entity"), now or datetime.now(UTC), cols, wcfg, getattr(self, "language", None))

    def card_live(self, now: datetime | None = None) -> dict:
        now = now or datetime.now(UTC)
        with self._lock:
            floor_of = {a: v.get("floor") for a, v in dict(self.floors).items()}
        people = self.brain.people.all()
        room_src = {p.id: [e for e in p.sources if is_room_source(e, self.brain.meta.get(e))] for p in people}
        av = _house.avatars(people, room_src, self._states, set(floor_of), now)
        return cardfeed.live_payload(av, [r for r in (self._ble_rows or []) if not r.get("hidden")], floor_of, now, self.visitors_now())

    def visitors_now(self) -> list[dict]:
        """0.37 (maintainer): named visitors at home and unknown people, at the entrance used last."""
        led = (getattr(self, "extra", None) or {}).get("ledger") or {}
        door = (getattr(self, "_last_entry", None) or {}).get("door") or ""
        out = [{"name": r.get("name") or "", "door": door} for r in led.get("people", []) if r.get("kind") == "visitor" and r.get("state") == "home"]
        if int(led.get("unknown_min") or 0) > 0:
            out.append({"name": "", "door": door})
        return out[:6]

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
        """0.27.4: publishes while the bridge link is up; after each (re)connect the map and the live dots at once."""
        last_map, last_map_t, last_live, last_walls, gen_seen, last_err = None, 0.0, None, -1e9, -1, None
        while not self._stop.is_set():
            mono = time.monotonic()
            try:
                if mono - last_walls >= 60:
                    last_walls = mono
                    self.sync_open_walls()
                    if hasattr(self, "retry_language"):
                        self.retry_language()  # 0.51: HA did not answer at the first start – ask again
                link = getattr(self, "link", None) or {}
                ok = link.get("state") == "connected" and _bridge._ver(link.get("version")) >= _bridge._ver(cardfeed.MIN_BRIDGE)
                if ok and link.get("gen") != gen_seen:
                    gen_seen, last_map, last_live = link.get("gen"), None, None  # new connection: send everything again
                    if hasattr(self.client, "card_close"):
                        self.client.card_close()
                if ok:
                    now = datetime.now(UTC)
                    m = self.card_map(now)
                    key = json.dumps([m["floors"], m.get("colors"), m.get("weather"), m.get("lang")], sort_keys=True) + str(m["protection"])  # 0.36.1: colours; 0.51: language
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
                    last_err = None
            except Exception as err:  # noqa: BLE001 – the card must never stop Bifrost
                text = f"{type(err).__name__}: {err}"[:160]
                if text != last_err:  # 0.27.4: visible, once per new error
                    LOG.warning("Card channel: %s – trying again", text)
                    last_err = text
                last_map, last_live = None, None
                if hasattr(self.client, "card_close"):
                    self.client.card_close()
                self._stop.wait(10)
            self._stop.wait(cardfeed.LIVE_EVERY_S)

    def start_card(self) -> None:
        if hasattr(self.client, "card_publish"):
            threading.Thread(target=self._card_loop, name="bifrost-card", daemon=True).start()
