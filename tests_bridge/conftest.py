"""Home Assistant for the Bifrost Bridge tests: Bluetooth and the frontend are faked (no adapter, no frontend package)."""

from __future__ import annotations

from collections.abc import Generator
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bifrost_bridge.const import DOMAIN


def advert(rssi: int, name: str = "", mfr: dict[int, bytes] | None = None) -> SimpleNamespace:
    return SimpleNamespace(rssi=rssi, manufacturer_data=mfr or {}, service_data={}, service_uuids=[], tx_power=None, local_name=name)


def scanner(source: str, devices: dict[str, Any], name: str = "", times: dict[str, float] | None = None) -> SimpleNamespace:
    """A gateway like Home Assistant's scanner objects (example addresses only)."""
    return SimpleNamespace(
        source=source,
        name=name or source,
        discovered_devices_and_advertisement_data={a: (None, adv) for a, adv in devices.items()},
        discovered_device_timestamps=times or {},
    )


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: Any) -> None:
    """Load the integration from custom_components."""


@pytest.fixture(autouse=True)
def fake_components(hass: HomeAssistant) -> None:
    """No Bluetooth adapter and no frontend package in the tests: count them as set up."""
    hass.config.components.update({"bluetooth", "frontend"})


@pytest.fixture(autouse=True)
def add_js() -> Generator[MagicMock]:
    with patch("homeassistant.components.frontend.add_extra_js_url") as mock:
        yield mock


@pytest.fixture
def gateways() -> Generator[list[Any]]:
    """The scanners Home Assistant reports; a test changes the list in place."""
    found: list[Any] = []
    with (
        patch("custom_components.bifrost_bridge.bluetooth.async_current_scanners", side_effect=lambda hass: list(found)),
        patch("custom_components.bifrost_bridge.diagnostics.bluetooth.async_scanner_count", side_effect=lambda hass, connectable=False: len(found)),
    ):
        yield found


@pytest.fixture
async def http(hass: HomeAssistant) -> None:
    assert await async_setup_component(hass, "http", {})


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="Bifrost Bridge", data={})
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded(hass: HomeAssistant, http: None, gateways: list[Any], entry: MockConfigEntry) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
