"""0.27.1: the entities the Bifrost app publishes through the bridge (sensor and binary_sensor)."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.typing import UndefinedType

from .const import APP_LINK_UID, DOMAIN, VERSION

TRANSLATED = {"sensor.bifrost_home_status": "home_status"}
DEVICE_NAME = "Bifrost"


def shared(hass: HomeAssistant) -> dict[str, Any]:
    """Data that lives as long as Home Assistant runs, not only one config entry.

    The rows survive a reload of the bridge (the platforms add them again at once); the card keeps the last map;
    the card file is registered once per start. Everything of one loaded entry is in ``entry.runtime_data``.
    """
    data: dict[str, Any] = hass.data.setdefault(DOMAIN, {})
    data.setdefault("ents", {"rows": {}, "seen": {}, "adders": {}, "objs": {}})
    data.setdefault("card", {"map": None, "live": None, "subs": set()})
    data.setdefault("app_subs", 0)
    data.setdefault("card_js", False)
    return data


def store(hass: HomeAssistant) -> dict[str, Any]:
    ents: dict[str, Any] = shared(hass)["ents"]
    return ents


def short_name(name: str | None) -> str | None:
    """0.54: the device is called "Bifrost", so "Bifrost Home status" becomes "Home status" (shown as "Bifrost Home status")."""
    if not name:
        return name
    rest = name[len(DEVICE_NAME) :].strip() if name.lower().startswith(DEVICE_NAME.lower() + " ") else name
    return rest or name


class BifrostEntity(Entity):
    """One entity of the Bifrost app. Its unique_id is fixed; the owner may rename it in Home Assistant."""

    _attr_should_poll = False
    _attr_has_entity_name = True
    # 1.2.1: these two change with every message; the history of Home Assistant does not need them
    _unrecorded_attributes = frozenset({"updated_at", "valid_until"})

    def __init__(self, hass: HomeAssistant, row: dict[str, Any]) -> None:
        self.hass = hass
        self._row = row
        self._attr_unique_id = f"bifrost_{row['uid']}"
        self.entity_id = row["entity_id"]  # only a wish for a new entity – an existing registry entry wins
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, "bifrost_app")}, name=DEVICE_NAME, manufacturer="Bifrost", model="Home Assistant app", sw_version=VERSION)
        if row["uid"] == APP_LINK_UID:  # 0.54: the bridge's own entity – translated name and icon, diagnostic
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def _own(self) -> bool:
        return bool(self._row.get("uid") == APP_LINK_UID)

    @property
    def name(self) -> str | UndefinedType | None:
        if self._own:
            return super().name  # from the translations
        return short_name(self._row.get("name"))

    @property
    def translation_key(self) -> str | None:
        """0.32.1: the states of the home status in the language of Home Assistant (German or English)."""
        if self._own:
            return APP_LINK_UID
        return TRANSLATED.get(self._row.get("entity_id") or "")

    @property
    def icon(self) -> str | None:
        icon = self._row.get("icon")
        return str(icon) if icon else None

    @property
    def available(self) -> bool:
        exp = self._row.get("expire")
        if not exp:
            return True
        seen = store(self.hass)["seen"].get(self._row["uid"], 0)
        return bool(time.monotonic() - seen <= exp)  # fail closed: a stale value is unavailable

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs: dict[str, Any] = self._row.get("attrs") or {}
        return attrs

    @callback
    def update_row(self, row: dict[str, Any]) -> None:
        self._row = row
        if self.hass is not None and self.entity_id:
            self.async_write_ha_state()


@callback
def publish(hass: HomeAssistant, rows: list[dict[str, Any]], remove: list[str]) -> None:
    """Create new entities, update known ones, remove gone ones (also from the registry)."""
    st = store(hass)
    now = time.monotonic()
    new: dict[str, list[dict[str, Any]]] = {}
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
        # a disabled entity stays in objs without hass: skip it, or the loop stops for every entity after it
        if exp and now - st["seen"].get(uid, 0) > exp and obj.entity_id and obj.hass is not None:
            obj.async_write_ha_state()
