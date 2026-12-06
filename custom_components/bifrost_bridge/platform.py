"""0.27.1: entity classes per domain and the setup shared by sensor.py and binary_sensor.py."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import BifrostEntity, store


def _enum(kind: Any, value: Any) -> Any:
    """A device or state class word from the app, or None when Home Assistant does not know it."""
    try:
        return kind(value) if value else None
    except ValueError:
        return None


class BifrostBinarySensor(BifrostEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        s = (self._row.get("state") or "").lower()
        return True if s == "on" else False if s == "off" else None

    @property
    def device_class(self) -> BinarySensorDeviceClass | None:
        dc: BinarySensorDeviceClass | None = _enum(BinarySensorDeviceClass, self._row.get("device_class"))
        return dc


class BifrostSensor(BifrostEntity, SensorEntity):
    @property
    def native_value(self) -> str | None:
        s = self._row.get("state")
        return None if s in (None, "", "None", "unknown", "unavailable") else str(s)

    @property
    def native_unit_of_measurement(self) -> str | None:
        unit = self._row.get("unit")
        return str(unit) if unit else None

    @property
    def device_class(self) -> SensorDeviceClass | None:
        dc: SensorDeviceClass | None = _enum(SensorDeviceClass, self._row.get("device_class"))
        return dc

    @property
    def state_class(self) -> SensorStateClass | None:
        sc: SensorStateClass | None = _enum(SensorStateClass, self._row.get("state_class"))
        return sc


def make(hass: HomeAssistant, row: dict[str, Any]) -> BifrostEntity:
    return BifrostBinarySensor(hass, row) if row["domain"] == "binary_sensor" else BifrostSensor(hass, row)


async def setup(hass: HomeAssistant, domain: str, async_add_entities: AddEntitiesCallback) -> None:
    st = store(hass)
    st["adders"][domain] = async_add_entities
    known = [make(hass, r) for r in st["rows"].values() if r["domain"] == domain and r["uid"] not in st["objs"]]
    for o in known:
        st["objs"][o._row["uid"]] = o
    if known:
        async_add_entities(known)
