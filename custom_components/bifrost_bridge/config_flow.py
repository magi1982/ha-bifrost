"""Config flow: one instance, no input; the send interval and the names on the card are options.

The bridge needs the Bifrost app, and apps need the Supervisor (Home Assistant OS or Supervised).
Without the Supervisor the setup stops. Without the app (or with a stopped app) an own step says so and
links to it; the owner can continue and install the app later.
"""

from __future__ import annotations

import importlib
import logging
import os
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant, callback

from .appcheck import ADD_REPO_URL, DOCS_URL, MISSING, STOPPED, app_page, find_app
from .const import CONF_CARD_NAMES, CONF_INTERVAL, DOMAIN
from .diff import DEFAULT_INTERVAL, INTERVALS

LOG = logging.getLogger(__name__)


def has_supervisor(hass: HomeAssistant) -> bool:
    """True on Home Assistant OS and Supervised. Home Assistant sets SUPERVISOR there."""
    try:
        is_hassio = getattr(importlib.import_module("homeassistant.helpers.hassio"), "is_hassio", None)
        if callable(is_hassio):
            return bool(is_hassio(hass))
    except Exception:  # noqa: BLE001 – older Home Assistant: fall back to the environment
        LOG.debug("Bifrost Bridge: no is_hassio helper", exc_info=True)
    return "SUPERVISOR" in os.environ


def supervisor_apps(hass: HomeAssistant) -> Any:
    """The Supervisor's app list, or None if Home Assistant gives none (then no hint is shown)."""
    try:
        hassio = importlib.import_module("homeassistant.components.hassio")
        get_info = getattr(hassio, "get_supervisor_info", None)
        info = get_info(hass) if callable(get_info) else None
        if isinstance(info, dict) and isinstance(info.get("addons"), list):
            return info["addons"]
        get_addons = getattr(hassio, "get_addons_info", None)
        return get_addons(hass) if callable(get_addons) else None
    except Exception:  # noqa: BLE001 – no hassio data: unknown, never a wrong hint
        LOG.debug("Bifrost Bridge: no Supervisor app list", exc_info=True)
        return None


class BifrostBridgeConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1
    _slug: str | None = None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if not has_supervisor(self.hass):
            return self.async_abort(reason="no_supervisor", description_placeholders={"docs": DOCS_URL})
        if user_input is not None:
            return self._create()
        state, self._slug = find_app(supervisor_apps(self.hass))
        if state == MISSING:
            return self.async_show_form(step_id="app_missing", description_placeholders={"link": ADD_REPO_URL})
        if state == STOPPED:
            return self.async_show_form(step_id="app_stopped", description_placeholders={"link": app_page(self._slug)})
        return self.async_show_form(step_id="user")

    async def async_step_app_missing(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self._create()
        return self.async_show_form(step_id="app_missing", description_placeholders={"link": ADD_REPO_URL})

    async def async_step_app_stopped(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self._create()
        return self.async_show_form(step_id="app_stopped", description_placeholders={"link": app_page(self._slug)})

    def _create(self) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return self.async_create_entry(title="Bifrost Bridge", data={})

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> BifrostBridgeOptionsFlow:
        return BifrostBridgeOptionsFlow()


class BifrostBridgeOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data={CONF_INTERVAL: float(user_input[CONF_INTERVAL]), CONF_CARD_NAMES: bool(user_input[CONF_CARD_NAMES])})
        cur = self.config_entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
        names = bool(self.config_entry.options.get(CONF_CARD_NAMES, True))
        schema = vol.Schema(
            {
                vol.Required(CONF_INTERVAL, default=str(cur)): vol.In([str(i) for i in INTERVALS]),
                vol.Required(CONF_CARD_NAMES, default=names): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
