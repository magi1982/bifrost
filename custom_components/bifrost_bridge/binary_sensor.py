"""0.27.1: binary sensors the Bifrost app publishes through the bridge."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .platform import setup


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:  # noqa: ANN001
    await setup(hass, "binary_sensor", async_add_entities)
