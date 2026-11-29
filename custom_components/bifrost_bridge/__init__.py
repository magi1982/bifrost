"""Bifrost Bridge: gives the Bifrost app the Bluetooth values of every gateway (read only).

Home Assistant's own `bluetooth/subscribe_advertisements` forwards an advert only when its content changed and
only from the best gateway. The bridge reads each gateway's list itself and sends the changes over WebSocket.
"""

from __future__ import annotations

import logging
import time
from datetime import timedelta

import voluptuous as vol
from homeassistant.components import bluetooth, websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import __version__ as HA_VERSION  # noqa: N812
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval

from . import diff
from .const import CONF_INTERVAL, DOMAIN, VERSION
from .source import ApiChangedError, read

LOG = logging.getLogger(__name__)


class Bridge:
    """State of the loaded entry: interval, last error and the open subscriptions."""

    def __init__(self, interval: float) -> None:
        self.interval = interval if interval in diff.INTERVALS else diff.DEFAULT_INTERVAL
        self.error: str | None = None
        self.unsubs: set = set()

    def snapshot(self, hass: HomeAssistant) -> list[diff.Scanner]:
        try:
            rows = read(bluetooth.async_current_scanners(hass), time.monotonic())
        except ApiChangedError as err:
            if self.error != "ha_api_changed":
                LOG.warning("Bifrost Bridge: Home Assistant's Bluetooth API changed (%s)", err)
            self.error = "ha_api_changed"
            return []
        self.error = None
        return rows


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})
    if not hass.data[DOMAIN].get("ws"):
        websocket_api.async_register_command(hass, ws_info)
        websocket_api.async_register_command(hass, ws_subscribe)
        hass.data[DOMAIN]["ws"] = True
    hass.data[DOMAIN]["bridge"] = Bridge(float(entry.options.get(CONF_INTERVAL, diff.DEFAULT_INTERVAL)))
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    bridge: Bridge | None = hass.data.get(DOMAIN, {}).pop("bridge", None)
    if bridge:
        for unsub in list(bridge.unsubs):
            unsub()  # stops the timer of every open subscription
        bridge.unsubs.clear()
    return True


def _bridge(hass: HomeAssistant) -> Bridge | None:
    return hass.data.get(DOMAIN, {}).get("bridge")


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/info"})
@callback
def ws_info(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    bridge = _bridge(hass)
    if bridge is None:
        connection.send_error(msg["id"], "not_loaded", "Bifrost Bridge is installed but not set up")
        return
    rows = bridge.snapshot(hass)
    connection.send_result(msg["id"], diff.info(VERSION, HA_VERSION, len(rows), bridge.interval, bridge.error))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/subscribe"})
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    bridge = _bridge(hass)
    if bridge is None:
        connection.send_error(msg["id"], "not_loaded", "Bifrost Bridge is installed but not set up")
        return
    differ = diff.Differ()

    @callback
    def tick(_now=None) -> None:  # noqa: ANN001
        rows = bridge.snapshot(hass)
        change = differ.step(rows, time.monotonic(), time.time())
        if change is None:
            return
        if bridge.error:
            change["error"] = bridge.error
        for part in diff.split(change):
            connection.send_message(websocket_api.event_message(msg["id"], part))

    timer = async_track_time_interval(hass, tick, timedelta(seconds=bridge.interval))

    done = []

    @callback
    def unsub() -> None:
        if done:
            return  # unload and a closed connection may both call it
        done.append(True)
        timer()
        bridge.unsubs.discard(unsub)

    bridge.unsubs.add(unsub)
    connection.subscriptions[msg["id"]] = unsub
    connection.send_result(msg["id"])
    tick()  # the snapshot at once
