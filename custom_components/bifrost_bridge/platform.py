"""0.27.1: entity classes per domain and the setup shared by sensor.py and binary_sensor.py."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant

from .entity import BifrostEntity, store


class BifrostBinarySensor(BifrostEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        s = (self._row.get("state") or "").lower()
        return True if s == "on" else False if s == "off" else None

    @property
    def device_class(self):  # noqa: ANN201
        return self._row.get("device_class")


class BifrostSensor(BifrostEntity, SensorEntity):
    @property
    def native_value(self):  # noqa: ANN201
        s = self._row.get("state")
        return None if s in (None, "", "None", "unknown", "unavailable") else s

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self._row.get("unit")

    @property
    def device_class(self):  # noqa: ANN201
        return self._row.get("device_class")

    @property
    def state_class(self):  # noqa: ANN201
        return self._row.get("state_class")


def make(hass: HomeAssistant, row: dict) -> BifrostEntity:
    return BifrostBinarySensor(hass, row) if row["domain"] == "binary_sensor" else BifrostSensor(hass, row)


async def setup(hass: HomeAssistant, domain: str, async_add_entities) -> None:  # noqa: ANN001
    st = store(hass)
    st["adders"][domain] = async_add_entities
    known = [make(hass, r) for r in st["rows"].values() if r["domain"] == domain and r["uid"] not in st["objs"]]
    for o in known:
        st["objs"][o._row["uid"]] = o
    if known:
        async_add_entities(known)
