"""0.27.1: the entities the Bifrost app publishes through the bridge (sensor and binary_sensor)."""

from __future__ import annotations

import time

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, VERSION

TRANSLATED = {"sensor.bifrost_home_status": "home_status"}


def store(hass: HomeAssistant) -> dict:
    return hass.data.setdefault(DOMAIN, {}).setdefault("ents", {"rows": {}, "seen": {}, "adders": {}, "objs": {}})


class BifrostEntity(Entity):
    """One entity of the Bifrost app. Its unique_id is fixed; the owner may rename it in Home Assistant."""

    _attr_should_poll = False
    _attr_has_entity_name = False

    def __init__(self, hass: HomeAssistant, row: dict) -> None:
        self.hass = hass
        self._row = row
        self._attr_unique_id = f"bifrost_{row['uid']}"
        self.entity_id = row["entity_id"]  # only a wish for a new entity – an existing registry entry wins
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, "bifrost_app")}, name="Bifrost", manufacturer="Bifrost", model="Home Assistant app", sw_version=VERSION)

    @property
    def name(self) -> str | None:
        return self._row.get("name")

    @property
    def translation_key(self) -> str | None:
        """0.32.1: the states of the home status in the language of Home Assistant (German or English)."""
        return TRANSLATED.get(self._row.get("entity_id") or "")

    @property
    def icon(self) -> str | None:
        return self._row.get("icon")

    @property
    def available(self) -> bool:
        exp = self._row.get("expire")
        if not exp:
            return True
        seen = store(self.hass)["seen"].get(self._row["uid"], 0)
        return time.monotonic() - seen <= exp  # fail closed: a stale value is unavailable

    @property
    def extra_state_attributes(self) -> dict:
        return self._row.get("attrs") or {}

    @callback
    def update_row(self, row: dict) -> None:
        self._row = row
        if self.hass is not None and self.entity_id:
            self.async_write_ha_state()


@callback
def publish(hass: HomeAssistant, rows: list[dict], remove: list[str]) -> None:
    """Create new entities, update known ones, remove gone ones (also from the registry)."""
    st = store(hass)
    now = time.monotonic()
    new: dict[str, list] = {}
    for r in rows:
        st["rows"][r["uid"]] = r
        st["seen"][r["uid"]] = now
        obj = st["objs"].get(r["uid"])
        if obj is not None:
            obj.update_row(r)
            continue
        new.setdefault(r["domain"], []).append(r)
    for domain, rs in new.items():
        add = st["adders"].get(domain)
        if add is None:
            continue  # the platform is not loaded yet – it adds every known row when it starts
        from .platform import make  # noqa: PLC0415 – avoids a cycle at import time

        objs = [make(hass, r) for r in rs]
        for o in objs:
            st["objs"][o._row["uid"]] = o
        add(objs)
    if remove:
        reg = er.async_get(hass)
        for uid in remove:
            st["rows"].pop(uid, None)
            st["seen"].pop(uid, None)
            st["objs"].pop(uid, None)
            for domain in ("binary_sensor", "sensor"):
                eid = reg.async_get_entity_id(domain, DOMAIN, f"bifrost_{uid}")
                if eid:
                    reg.async_remove(eid)  # 0.27.1 (maintainer): switched off in Bifrost = gone from Home Assistant


@callback
def expire_tick(hass: HomeAssistant) -> None:
    """Every few seconds: write the state of entities whose value expired, so they turn unavailable at once."""
    st = store(hass)
    now = time.monotonic()
    for uid, obj in list(st["objs"].items()):
        exp = (obj._row or {}).get("expire")
        if exp and now - st["seen"].get(uid, 0) > exp and obj.entity_id:
            obj.async_write_ha_state()
