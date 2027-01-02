"""Bifrost Bridge: gives the Bifrost app the Bluetooth values of every gateway (read only).

Home Assistant's own `bluetooth/subscribe_advertisements` forwards an advert only when its content changed and
only from the best gateway. The bridge reads each gateway's list itself and sends the changes over WebSocket.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.components import bluetooth, frontend, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.const import __version__ as HA_VERSION  # noqa: N812
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.typing import ConfigType

from . import card, diff, ents
from .const import APP_LINK_UID, CONF_CARD_NAMES, CONF_INTERVAL, DOMAIN, ISSUE_API_CHANGED, VERSION
from .entity import expire_tick, shared
from .entity import publish as publish_entities
from .ents import row as entity_row
from .source import ApiChangedError, read

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]  # 0.27.1: Bifrost's own entities through the bridge
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

LOG = logging.getLogger(__name__)
CARD_URL = "/bifrost_bridge/bifrost-floor-card.js"
CARD_FILE = Path(__file__).parent / "frontend" / "bifrost-floor-card.js"


class Bridge:
    """State of the loaded entry: interval, last error and the open subscriptions."""

    def __init__(self, interval: float) -> None:
        self.interval = interval if interval in diff.INTERVALS else diff.DEFAULT_INTERVAL
        self.error: str | None = None
        self.unsubs: set[Callable[[], None]] = set()  # 0.27.4: each one ends its subscription with an error, so the app reconnects

    def snapshot(self, hass: HomeAssistant) -> list[diff.Scanner]:
        try:
            rows = read(bluetooth.async_current_scanners(hass), time.monotonic())
        except ApiChangedError as err:
            if self.error != "ha_api_changed":
                LOG.warning("Bifrost Bridge: Home Assistant's Bluetooth API changed (%s)", err)
                # 0.54: a repair message tells the owner what to do; it goes away when the values come back
                ir.async_create_issue(
                    hass,
                    DOMAIN,
                    ISSUE_API_CHANGED,
                    is_fixable=False,
                    severity=ir.IssueSeverity.ERROR,
                    translation_key=ISSUE_API_CHANGED,
                    translation_placeholders={"ha_version": HA_VERSION, "version": VERSION},
                )
            self.error = "ha_api_changed"
            return []
        if self.error:
            ir.async_delete_issue(hass, DOMAIN, ISSUE_API_CHANGED)
        self.error = None
        return rows


BifrostBridgeConfigEntry = ConfigEntry[Bridge]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """0.54: the WebSocket commands exist once per Home Assistant start; without a loaded entry they answer "not_loaded"."""
    for command in (ws_info, ws_subscribe, ws_card_publish, ws_card_subscribe, ws_entities):
        websocket_api.async_register_command(hass, command)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BifrostBridgeConfigEntry) -> bool:
    data = shared(hass)
    if not data["card_js"]:  # 0.27: the dashboard card, served once per HA start
        await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_FILE), True)])
        frontend.add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
        data["card_js"] = True
    entry.runtime_data = Bridge(float(entry.options.get(CONF_INTERVAL, diff.DEFAULT_INTERVAL)))
    entry.async_on_unload(entry.add_update_listener(_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _app_link(hass)  # 0.27.4: "Bifrost Bridge connected" starts off until the app subscribes

    @callback
    def _expire(_now: datetime | None = None) -> None:
        expire_tick(hass)

    entry.async_on_unload(async_track_time_interval(hass, _expire, timedelta(seconds=5)))
    return True


async def _reload(hass: HomeAssistant, entry: BifrostBridgeConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: BifrostBridgeConfigEntry) -> bool:
    bridge = entry.runtime_data
    for end in list(bridge.unsubs):
        end()  # 0.27.4: stops the timer and tells the app (error "unloaded"), so it never waits on a silent stream
    bridge.unsubs.clear()
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    st = shared(hass)["ents"]
    st["objs"].clear()
    st["adders"].clear()  # the rows stay: after a reload the platforms add them again
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: BifrostBridgeConfigEntry) -> None:
    """0.54: removing the bridge also removes its repair message. 1.2.1: and the map and the values in memory."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_API_CHANGED)
    data = shared(hass)
    data["card"].update(map=None, live=None)
    for send in list(data["card"]["subs"]):
        send({"map": None, "live": None})
    data["ents"]["rows"].clear()
    data["ents"]["seen"].clear()


def _bridge(hass: HomeAssistant) -> Bridge | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            bridge: Bridge = entry.runtime_data
            return bridge
    return None


@callback
def _app_link(hass: HomeAssistant, delta: int = 0) -> None:
    """0.27.4: the bridge's own diagnostic entity – on while the Bifrost app holds its Bluetooth subscription."""
    data = shared(hass)
    data["app_subs"] = max(0, data["app_subs"] + delta)
    on = data["app_subs"] > 0
    row = entity_row(
        {
            "uid": APP_LINK_UID,
            "entity_id": "binary_sensor.bifrost_bridge_connected",
            "state": "on" if on else "off",
            "attrs": {"subscriptions": data["app_subs"], "bridge_version": VERSION},
            "name": "Bifrost Bridge connected",
            "device_class": "connectivity",
        }
    )
    publish_entities(hass, [row], [])
    _card_app(hass)


def app_connected(hass: HomeAssistant) -> bool:
    """The card's hint: the app holds its Bluetooth subscription or has sent a map."""
    data = shared(hass)
    return bool(data["app_subs"] > 0 or data["card"]["map"] is not None)


@callback
def _card_app(hass: HomeAssistant) -> None:
    """Tell open cards when the app comes or goes, so "Needs the Bifrost app" shows or goes away."""
    data = shared(hass)
    now = app_connected(hass)
    if data.get("card_app") == now:
        return
    data["card_app"] = now
    for send in list(data["card"]["subs"]):
        send({"app": now})


def _not_loaded(connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.send_error(msg["id"], "not_loaded", "Bifrost Bridge is installed but not set up")


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/info"})
@callback
def ws_info(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    bridge = _bridge(hass)
    if bridge is None:
        _not_loaded(connection, msg)
        return
    rows = bridge.snapshot(hass)
    connection.send_result(msg["id"], diff.info(VERSION, HA_VERSION, len(rows), bridge.interval, bridge.error))


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/subscribe"})
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    bridge = _bridge(hass)
    if bridge is None:
        _not_loaded(connection, msg)
        return
    differ = diff.Differ()

    @callback
    def tick(_now: datetime | None = None) -> None:
        rows = bridge.snapshot(hass)
        change = differ.step(rows, time.monotonic(), time.time())
        if change is None:
            return
        if bridge.error:
            change["error"] = bridge.error
        for part in diff.split(change):
            connection.send_message(websocket_api.event_message(msg["id"], part))

    timer = async_track_time_interval(hass, tick, timedelta(seconds=bridge.interval))

    done: list[bool] = []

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
@websocket_api.websocket_command(
    {
        vol.Required("type"): "bifrost_bridge/entities",
        vol.Optional("entities"): vol.All(list, vol.Length(max=ents.MAX_ROWS)),
        vol.Optional("remove"): vol.All(list, vol.Length(max=ents.MAX_ROWS)),
    }
)
@callback
def ws_entities(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The Bifrost app sends its entities (new values, new entities, entities to remove)."""
    if not hass.config_entries.async_entries(DOMAIN):
        _not_loaded(connection, msg)  # 1.2.1: the bridge was removed – keep nothing
        return
    try:
        rows, remove = ents.accept(msg)
    except ents.EntityDataError as err:
        connection.send_error(msg["id"], "invalid_format", str(err)[:80])
        return
    publish_entities(hass, rows, remove)
    connection.send_result(msg["id"], {"accepted": len(rows), "removed": len(remove)})


# --- 0.27: dashboard card ---------------------------------------------------------------------
@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "bifrost_bridge/card_publish",
        vol.Optional("map"): vol.All(dict, vol.Length(max=card.MAX_KEYS)),
        vol.Optional("live"): vol.All(dict, vol.Length(max=card.MAX_KEYS)),
    }
)
@callback
def ws_card_publish(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The Bifrost app sends the map and/or the live dots; every open card gets them at once."""
    if not hass.config_entries.async_entries(DOMAIN):
        _not_loaded(connection, msg)  # 1.2.1: the bridge was removed – keep nothing
        return
    try:
        data = card.accept(msg)
    except card.CardDataError as err:
        connection.send_error(msg["id"], "invalid_format", str(err)[:80])
        return
    st = shared(hass)["card"]
    st.update(data)
    for send in list(st["subs"]):
        send(data)
    _card_app(hass)
    connection.send_result(msg["id"])


def _names_for_all(hass: HomeAssistant) -> bool:
    entries = hass.config_entries.async_entries(DOMAIN)
    return bool(entries) and all(e.options.get(CONF_CARD_NAMES, True) is True for e in entries)


@websocket_api.websocket_command({vol.Required("type"): "bifrost_bridge/card_subscribe"})
@callback
def ws_card_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Any logged-in user: the map and the live dots, read only. First a snapshot, then each change.

    1.2.1: names of people, visitors and Bluetooth devices for all users, or only for administrators when the option is off."""
    st = shared(hass)["card"]

    @callback
    def send(data: dict[str, Any]) -> None:
        if data.get("live") and not connection.user.is_admin and not _names_for_all(hass):
            data = {**data, "live": card.without_names(data["live"])}
        connection.send_message(websocket_api.event_message(msg["id"], data))

    @callback
    def unsub() -> None:
        st["subs"].discard(send)

    st["subs"].add(send)
    connection.subscriptions[msg["id"]] = unsub
    connection.send_result(msg["id"])
    send({"map": st["map"], "live": st["live"], "app": app_connected(hass)})
