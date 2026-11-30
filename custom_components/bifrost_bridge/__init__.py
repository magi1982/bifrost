"""Bifrost Bridge: gives the Bifrost app the Bluetooth values of every gateway (read only).

Home Assistant's own `bluetooth/subscribe_advertisements` forwards an advert only when its content changed and
only from the best gateway. The bridge reads each gateway's list itself and sends the changes over WebSocket.
"""

from __future__ import annotations

import logging
import time
from datetime import timedelta
from pathlib import Path

import voluptuous as vol
from homeassistant.components import bluetooth, frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import __version__ as HA_VERSION  # noqa: N812
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval

from . import card, diff, ents
from .const import CONF_INTERVAL, DOMAIN, VERSION
from .entity import expire_tick
from .entity import publish as publish_entities
from .ents import row as entity_row
from .source import ApiChangedError, read

PLATFORMS = ["binary_sensor", "sensor"]  # 0.27.1: Bifrost's own entities through the bridge

LOG = logging.getLogger(__name__)
CARD_URL = "/bifrost_bridge/bifrost-floor-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "bifrost-floor-card.js"


class Bridge:
    """State of the loaded entry: interval, last error and the open subscriptions."""

    def __init__(self, interval: float) -> None:
        self.interval = interval if interval in diff.INTERVALS else diff.DEFAULT_INTERVAL
        self.error: str | None = None
        self.unsubs: set = set()  # 0.27.4: each one ends its subscription with an error, so the app reconnects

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
        websocket_api.async_register_command(hass, ws_card_publish)
        websocket_api.async_register_command(hass, ws_card_subscribe)
        websocket_api.async_register_command(hass, ws_entities)
        hass.data[DOMAIN]["ws"] = True
    if not hass.data[DOMAIN].get("card_js"):  # 0.27: the dashboard card, served once per HA start
        await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_FILE), True)])
        frontend.add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
        hass.data[DOMAIN]["card_js"] = True
    hass.data[DOMAIN].setdefault("card", {"map": None, "live": None, "subs": set()})
    hass.data[DOMAIN]["bridge"] = Bridge(float(entry.options.get(CONF_INTERVAL, diff.DEFAULT_INTERVAL)))
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _app_link(hass)  # 0.27.4: "Bifrost Bridge connected" starts off until the app subscribes

    @callback
    def _expire(_now=None) -> None:  # noqa: ANN001
        expire_tick(hass)

    entry.async_on_unload(async_track_time_interval(hass, _expire, timedelta(seconds=5)))
    return True


async def _reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    bridge: Bridge | None = hass.data.get(DOMAIN, {}).pop("bridge", None)
    if bridge:
        for end in list(bridge.unsubs):
            end()  # 0.27.4: stops the timer and tells the app (error "unloaded"), so it never waits on a silent stream
        bridge.unsubs.clear()
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    st = hass.data.get(DOMAIN, {}).get("ents")
    if st:
        st["objs"].clear()
        st["adders"].clear()  # the rows stay: after a reload the platforms add them again
    return ok


def _bridge(hass: HomeAssistant) -> Bridge | None:
    return hass.data.get(DOMAIN, {}).get("bridge")


APP_LINK_UID = "bridge_connected"


@callback
def _app_link(hass: HomeAssistant, delta: int = 0) -> None:
    """0.27.4: the bridge's own diagnostic entity – on while the Bifrost app holds its Bluetooth subscription."""
    data = hass.data.setdefault(DOMAIN, {})
    data["app_subs"] = max(0, data.get("app_subs", 0) + delta)
    on = data["app_subs"] > 0
    row = entity_row(
        {
            "uid": APP_LINK_UID,
            "entity_id": "binary_sensor.bifrost_bridge_connected",
            "state": "on" if on else "off",
            "attrs": {"subscriptions": data["app_subs"], "bridge_version": VERSION},
            "name": "Bifrost Bridge connected",
            "icon": "mdi:bridge",
            "device_class": "connectivity",
        }
    )
    publish_entities(hass, [row], [])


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
        bridge.unsubs.discard(end)
        _app_link(hass, -1)

    @callback
    def end() -> None:
        """Unload: stop and tell the app, which then reconnects to the new entry."""
        if done:
            return
        connection.subscriptions.pop(msg["id"], None)
        unsub()
        connection.send_message(websocket_api.error_message(msg["id"], "unloaded", "Bifrost Bridge was reloaded"))

    bridge.unsubs.add(end)
    connection.subscriptions[msg["id"]] = unsub
    _app_link(hass, 1)
    connection.send_result(msg["id"])
    tick()  # the snapshot at once


# --- 0.27.1: Bifrost's own entities -------------------------------------------------------------
@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/entities", vol.Optional("entities"): list, vol.Optional("remove"): list})
@callback
def ws_entities(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """The Bifrost app sends its entities (new values, new entities, entities to remove)."""
    try:
        rows, remove = ents.accept(msg)
    except ents.EntityDataError as err:
        connection.send_error(msg["id"], "invalid_format", str(err)[:80])
        return
    publish_entities(hass, rows, remove)
    connection.send_result(msg["id"], {"accepted": len(rows), "removed": len(remove)})


# --- 0.27: dashboard card ---------------------------------------------------------------------
def _card(hass: HomeAssistant) -> dict:
    return hass.data.setdefault(DOMAIN, {}).setdefault("card", {"map": None, "live": None, "subs": set()})


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/card_publish", vol.Optional("map"): dict, vol.Optional("live"): dict})
@callback
def ws_card_publish(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """The Bifrost app sends the map and/or the live dots; every open card gets them at once."""
    try:
        data = card.accept(msg)
    except card.CardDataError as err:
        connection.send_error(msg["id"], "invalid_format", str(err)[:80])
        return
    st = _card(hass)
    st.update(data)
    for send in list(st["subs"]):
        send(data)
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/card_subscribe"})
@callback
def ws_card_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict) -> None:
    """Any logged-in user: the map and the live dots, read only. First a snapshot, then each change."""
    st = _card(hass)

    @callback
    def send(data: dict) -> None:
        connection.send_message(websocket_api.event_message(msg["id"], data))

    @callback
    def unsub() -> None:
        st["subs"].discard(send)

    st["subs"].add(send)
    connection.subscriptions[msg["id"]] = unsub
    connection.send_result(msg["id"])
    send({"map": st["map"], "live": st["live"]})
