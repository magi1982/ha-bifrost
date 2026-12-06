"""0.54: diagnostics download – versions, counts and the last error; no Bluetooth addresses and no names."""

from __future__ import annotations

from typing import Any

from homeassistant.components import bluetooth
from homeassistant.const import __version__ as HA_VERSION  # noqa: N812
from homeassistant.core import HomeAssistant

from . import BifrostBridgeConfigEntry
from .const import VERSION
from .entity import shared


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: BifrostBridgeConfigEntry) -> dict[str, Any]:
    bridge = entry.runtime_data
    scanners = bridge.snapshot(hass)
    data = shared(hass)
    rows = data["ents"]["rows"]
    card = data["card"]
    return {
        "bridge_version": VERSION,
        "ha_version": HA_VERSION,
        "interval_s": bridge.interval,
        "error": bridge.error,
        "app_subscriptions": data["app_subs"],
        "gateways": len(scanners),
        "gateway_devices": sorted(len(s.readings) for s in scanners),
        "ha_scanner_count": bluetooth.async_scanner_count(hass, connectable=False),
        "entities": {d: sum(1 for r in rows.values() if r["domain"] == d) for d in ("binary_sensor", "sensor")},
        "card": {"map": card["map"] is not None, "live": card["live"] is not None, "open_cards": len(card["subs"])},
    }
