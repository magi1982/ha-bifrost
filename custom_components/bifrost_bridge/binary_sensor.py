"""0.27.1: binary sensors the Bifrost app publishes through the bridge."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .platform import setup

PARALLEL_UPDATES = 0  # push only: the app sends the values, nothing is polled


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    await setup(hass, "binary_sensor", async_add_entities)
