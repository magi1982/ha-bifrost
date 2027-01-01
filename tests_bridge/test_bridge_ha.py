"""The Bifrost Bridge inside Home Assistant: setup, options, WebSocket, entities, repairs, diagnostics (example data only)."""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.bifrost_bridge import entity as bentity
from custom_components.bifrost_bridge.const import CONF_CARD_NAMES, CONF_INTERVAL, DOMAIN, ISSUE_API_CHANGED, VERSION
from custom_components.bifrost_bridge.diagnostics import async_get_config_entry_diagnostics

from .conftest import advert, scanner

ADDR = "AA:BB:CC:00:00:01"  # example address


async def _ws(hass: HomeAssistant, hass_ws_client: Any, token: str | None = None) -> Any:
    return await (hass_ws_client(hass, token) if token else hass_ws_client(hass))


async def _call(client: Any, type_: str, **data: Any) -> dict[str, Any]:
    await client.send_json_auto_id({"type": f"bifrost_bridge/{type_}", **data})
    msg: dict[str, Any] = await client.receive_json()
    return msg


# ---------------------------------------------------------------- config and options flow
FLOW = "custom_components.bifrost_bridge.config_flow"
RUNNING_APP = [{"slug": "a1b2c3d4_bifrost", "state": "started"}]  # example slug


async def test_user_flow_single_instance(hass: HomeAssistant, http: None, gateways: list[Any]) -> None:
    with patch(f"{FLOW}.has_supervisor", return_value=True), patch(f"{FLOW}.supervisor_apps", return_value=RUNNING_APP):
        await _single_instance(hass)


async def test_flow_stops_without_supervisor(hass: HomeAssistant) -> None:
    with patch(f"{FLOW}.has_supervisor", return_value=False):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "no_supervisor"
    assert result["description_placeholders"]["docs"].endswith("#app-and-bridge")


async def test_flow_app_missing_links_and_continues(hass: HomeAssistant, http: None, gateways: list[Any]) -> None:
    with patch(f"{FLOW}.has_supervisor", return_value=True), patch(f"{FLOW}.supervisor_apps", return_value=[{"slug": "core_ssh", "state": "started"}]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.FORM and result["step_id"] == "app_missing"
        assert "supervisor_add_addon_repository" in result["description_placeholders"]["link"]
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_flow_app_stopped_links_to_the_app(hass: HomeAssistant, http: None, gateways: list[Any]) -> None:
    with patch(f"{FLOW}.has_supervisor", return_value=True), patch(f"{FLOW}.supervisor_apps", return_value=[{"slug": "a1b2c3d4_bifrost", "state": "stopped"}]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.FORM and result["step_id"] == "app_stopped"
        assert result["description_placeholders"]["link"].endswith("?addon=a1b2c3d4_bifrost")
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_flow_without_an_app_list_shows_no_false_hint(hass: HomeAssistant) -> None:
    with patch(f"{FLOW}.has_supervisor", return_value=True), patch(f"{FLOW}.supervisor_apps", return_value=None):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"


def test_supervisor_helpers_never_raise(hass: HomeAssistant) -> None:
    from custom_components.bifrost_bridge import config_flow

    assert isinstance(config_flow.has_supervisor(hass), bool)
    config_flow.supervisor_apps(hass)  # without hassio data: None or a list, never an error


def test_has_supervisor_helper_and_fallback(hass: HomeAssistant, monkeypatch: Any) -> None:
    from custom_components.bifrost_bridge import config_flow

    with patch(f"{FLOW}.importlib.import_module", return_value=SimpleNamespace(is_hassio=lambda h: True)):
        assert config_flow.has_supervisor(hass) is True
    monkeypatch.setenv("SUPERVISOR", "172.30.32.2")  # example address of the Supervisor
    with patch(f"{FLOW}.importlib.import_module", side_effect=ImportError("old Home Assistant")):
        assert config_flow.has_supervisor(hass) is True
    with patch(f"{FLOW}.importlib.import_module", return_value=SimpleNamespace()):
        assert config_flow.has_supervisor(hass) is True
    monkeypatch.delenv("SUPERVISOR")
    with patch(f"{FLOW}.importlib.import_module", return_value=SimpleNamespace()):
        assert config_flow.has_supervisor(hass) is False


def test_supervisor_apps_sources(hass: HomeAssistant) -> None:
    from custom_components.bifrost_bridge import config_flow

    info = SimpleNamespace(get_supervisor_info=lambda h: {"addons": RUNNING_APP})
    with patch(f"{FLOW}.importlib.import_module", return_value=info):
        assert config_flow.supervisor_apps(hass) == RUNNING_APP
    addons = SimpleNamespace(get_supervisor_info=lambda h: None, get_addons_info=lambda h: {"a1b2c3d4_bifrost": {"state": "started"}})
    with patch(f"{FLOW}.importlib.import_module", return_value=addons):
        assert config_flow.supervisor_apps(hass) == {"a1b2c3d4_bifrost": {"state": "started"}}
    with patch(f"{FLOW}.importlib.import_module", return_value=SimpleNamespace()):
        assert config_flow.supervisor_apps(hass) is None
    with patch(f"{FLOW}.importlib.import_module", side_effect=RuntimeError("no hassio")):
        assert config_flow.supervisor_apps(hass) is None


async def test_app_steps_shown_again_and_second_entry_stops(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    from custom_components.bifrost_bridge.config_flow import BifrostBridgeConfigFlow

    flow = BifrostBridgeConfigFlow()
    flow.hass = hass
    flow.context = {"source": config_entries.SOURCE_USER}
    result = await flow.async_step_app_missing()
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "app_missing"
    flow._slug = "a1b2c3d4_bifrost"
    result = await flow.async_step_app_stopped()
    assert result["type"] is FlowResultType.FORM and result["description_placeholders"]["link"].endswith("?addon=a1b2c3d4_bifrost")
    result = await flow.async_step_app_missing({})  # an entry exists already (fixture "entry")
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "single_instance_allowed"


async def _single_instance(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY and result["title"] == "Bifrost Bridge"
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_user_flow_abort_in_step(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """A second flow that was started before the first entry existed stops in the step itself."""
    from custom_components.bifrost_bridge.config_flow import BifrostBridgeConfigFlow

    flow = BifrostBridgeConfigFlow()
    flow.hass = hass
    flow.context = {"source": config_entries.SOURCE_USER}
    result = await flow.async_step_user()
    assert result["type"] is FlowResultType.ABORT and result["reason"] == "single_instance_allowed"


async def test_options_change_the_interval(hass: HomeAssistant, loaded: MockConfigEntry) -> None:
    assert loaded.runtime_data.interval == 0.5
    result = await hass.config_entries.options.async_init(loaded.entry_id)
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(result["flow_id"], {CONF_INTERVAL: "0.25", CONF_CARD_NAMES: True})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()  # the entry reloads
    assert loaded.state is ConfigEntryState.LOADED
    assert loaded.runtime_data.interval == 0.25


async def test_unknown_interval_falls_back(hass: HomeAssistant, http: None, gateways: list[Any]) -> None:
    entry = MockConfigEntry(domain=DOMAIN, data={}, options={CONF_INTERVAL: 7.0})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.runtime_data.interval == 0.5


# ---------------------------------------------------------------- setup and unload
async def test_setup_and_unload(hass: HomeAssistant, loaded: MockConfigEntry, add_js: MagicMock) -> None:
    add_js.assert_called_once()
    assert f"?v={VERSION}" in add_js.call_args.args[1]
    state = hass.states.get("binary_sensor.bifrost_bridge_connected")
    assert state is not None and state.state == "off"
    assert state.attributes["friendly_name"] == "Bifrost Bridge connected"
    reg = er.async_get(hass)
    assert reg.async_get("binary_sensor.bifrost_bridge_connected").entity_category == "diagnostic"  # type: ignore[union-attr]
    assert await hass.config_entries.async_unload(loaded.entry_id)
    assert loaded.state is ConfigEntryState.NOT_LOADED
    # a second setup registers the card file only once
    assert await hass.config_entries.async_setup(loaded.entry_id)
    add_js.assert_called_once()


# ---------------------------------------------------------------- WebSocket: info and subscribe
async def test_info_and_not_loaded(hass: HomeAssistant, loaded: MockConfigEntry, gateways: list[Any], hass_ws_client: Any) -> None:
    gateways.append(scanner("11:22:33:44:55:66", {ADDR: advert(-60, "Tag")}, name="Gateway Flur"))
    client = await _ws(hass, hass_ws_client)
    msg = await _call(client, "info")
    assert msg["success"]
    assert msg["result"]["version"] == VERSION and msg["result"]["scanners"] == 1 and msg["result"]["error"] is None
    assert await hass.config_entries.async_unload(loaded.entry_id)
    for cmd in ("info", "subscribe"):
        msg = await _call(client, cmd)
        assert not msg["success"] and msg["error"]["code"] == "not_loaded"


async def test_commands_need_an_admin(hass: HomeAssistant, loaded: MockConfigEntry, hass_ws_client: Any, hass_read_only_access_token: str) -> None:
    client = await _ws(hass, hass_ws_client, hass_read_only_access_token)
    for cmd, data in (("info", {}), ("subscribe", {}), ("entities", {}), ("card_publish", {"live": {}})):
        msg = await _call(client, cmd, **data)
        assert not msg["success"] and msg["error"]["code"] == "unauthorized"
    msg = await _call(client, "card_subscribe")  # the card is read only and open to every user
    assert msg["success"]


async def test_subscribe_stream(hass: HomeAssistant, loaded: MockConfigEntry, gateways: list[Any], hass_ws_client: Any) -> None:
    gateways.append(scanner("11:22:33:44:55:66", {ADDR: advert(-60, "Tag", {76: b"\x02\x15"})}, times={ADDR: 1.0}))
    client = await _ws(hass, hass_ws_client)
    msg = await _call(client, "subscribe")
    assert msg["success"]
    sub_id = msg["id"]
    first = await client.receive_json()
    assert first["event"]["snapshot"] is True
    assert first["event"]["add"][0]["address"] == ADDR
    assert hass.states.get("binary_sensor.bifrost_bridge_connected").state == "on"  # type: ignore[union-attr]
    # the device moves: only the change is sent
    gateways[0] = scanner("11:22:33:44:55:66", {ADDR: advert(-70, "Tag", {76: b"\x02\x15"})}, times={ADDR: 2.0})
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    change = await client.receive_json()
    assert change["id"] == sub_id and change["event"]["add"][0]["rssi"] == -70
    # the device is gone
    gateways[0] = scanner("11:22:33:44:55:66", {})
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=2))
    await hass.async_block_till_done()
    gone = await client.receive_json()
    assert gone["event"]["remove"] == [{"source": "11:22:33:44:55:66", "address": ADDR}]
    # a reload ends the stream with an error, so the app subscribes again
    assert await hass.config_entries.async_reload(loaded.entry_id)
    ended = await client.receive_json()
    assert ended["id"] == sub_id and ended["error"]["code"] == "unloaded"
    await hass.async_block_till_done()


async def test_unsubscribe(hass: HomeAssistant, loaded: MockConfigEntry, hass_ws_client: Any) -> None:
    client = await _ws(hass, hass_ws_client)
    msg = await _call(client, "subscribe")
    sub_id = msg["id"]
    await client.receive_json()  # snapshot
    assert hass.states.get("binary_sensor.bifrost_bridge_connected").state == "on"  # type: ignore[union-attr]
    await client.send_json_auto_id({"type": "unsubscribe_events", "subscription": sub_id})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.bifrost_bridge_connected").state == "off"  # type: ignore[union-attr]


# ---------------------------------------------------------------- Home Assistant changed its scanner objects
async def test_api_changed_repair(hass: HomeAssistant, loaded: MockConfigEntry, gateways: list[Any], hass_ws_client: Any) -> None:
    gateways.append(SimpleNamespace(source="11:22:33:44:55:66"))  # no device list: the API changed
    client = await _ws(hass, hass_ws_client)
    msg = await _call(client, "info")
    assert msg["result"]["error"] == "ha_api_changed" and msg["result"]["scanners"] == 0
    reg = ir.async_get(hass)
    assert reg.async_get_issue(DOMAIN, ISSUE_API_CHANGED) is not None
    sub = await _call(client, "subscribe")
    assert sub["success"]
    snap = await client.receive_json()
    assert snap["event"]["error"] == "ha_api_changed"
    gateways[0] = scanner("11:22:33:44:55:66", {ADDR: advert(-50)})
    msg = await _call(client, "info")
    assert msg["result"]["error"] is None
    assert reg.async_get_issue(DOMAIN, ISSUE_API_CHANGED) is None


async def test_remove_entry_removes_the_repair(hass: HomeAssistant, loaded: MockConfigEntry, gateways: list[Any]) -> None:
    gateways.append(SimpleNamespace(source="x"))
    loaded.runtime_data.snapshot(hass)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_API_CHANGED) is not None
    assert await hass.config_entries.async_remove(loaded.entry_id)
    assert ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_API_CHANGED) is None


# ---------------------------------------------------------------- Bifrost's own entities
ROWS = [
    {"uid": "home_status", "entity_id": "sensor.bifrost_home_status", "state": "home", "name": "Bifrost Home status", "expire": 30},
    {"uid": "empty_confirmed", "entity_id": "binary_sensor.bifrost_empty_confirmed", "state": "off", "name": "House empty confirmed", "device_class": "occupancy", "icon": "mdi:home-lock"},
    {"uid": "co2_kitchen", "entity_id": "sensor.bifrost_co2_kitchen", "state": "612", "unit": "ppm", "device_class": "carbon_dioxide", "state_class": "measurement", "attrs": {"room": "Kitchen"}},
    {"uid": "odd", "entity_id": "sensor.bifrost_odd", "state": "unknown", "device_class": "no_such_class"},
]


async def test_entities(hass: HomeAssistant, loaded: MockConfigEntry, hass_ws_client: Any) -> None:
    client = await _ws(hass, hass_ws_client)
    msg = await _call(client, "entities", entities=ROWS)
    assert msg["success"] and msg["result"] == {"accepted": 4, "removed": 0}
    await hass.async_block_till_done()
    status = hass.states.get("sensor.bifrost_home_status")
    assert status is not None and status.state == "home"
    assert status.attributes["friendly_name"] == "Bifrost Home status"  # device name + short name, no "Bifrost Bifrost"
    empty = hass.states.get("binary_sensor.bifrost_empty_confirmed")
    assert empty is not None and empty.state == "off" and empty.attributes["device_class"] == "occupancy"
    assert empty.attributes["icon"] == "mdi:home-lock"
    co2 = hass.states.get("sensor.bifrost_co2_kitchen")
    assert co2 is not None and co2.state == "612" and co2.attributes["unit_of_measurement"] == "ppm"
    assert co2.attributes["room"] == "Kitchen" and co2.attributes["state_class"] == "measurement"
    odd = hass.states.get("sensor.bifrost_odd")
    assert odd is not None and odd.state == "unknown" and "device_class" not in odd.attributes
    # a new value
    msg = await _call(client, "entities", entities=[{**ROWS[0], "state": "away"}])
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bifrost_home_status").state == "away"  # type: ignore[union-attr]
    # no new value for longer than "expire": unavailable (fail closed)
    store = bentity.store(hass)
    store["seen"]["home_status"] -= 60
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=6))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bifrost_home_status").state == "unavailable"  # type: ignore[union-attr]
    # switched off in Bifrost: gone from Home Assistant
    msg = await _call(client, "entities", remove=["co2_kitchen", "BAD UID"])
    assert msg["result"] == {"accepted": 0, "removed": 1}
    assert er.async_get(hass).async_get("sensor.bifrost_co2_kitchen") is None
    # bad data is refused
    msg = await _call(client, "entities", entities=[{"uid": "x", "entity_id": "light.nope"}])
    assert not msg["success"] and msg["error"]["code"] == "invalid_format"


async def test_disabled_entity_does_not_stop_the_expiry(hass: HomeAssistant, loaded: MockConfigEntry, hass_ws_client: Any) -> None:
    """HACS review: a disabled entity in front of an expiring one must not stop the expiry check."""
    er.async_get(hass).async_get_or_create("sensor", DOMAIN, "bifrost_first", suggested_object_id="bifrost_first", disabled_by=er.RegistryEntryDisabler.USER)
    rows = [
        {"uid": "first", "entity_id": "sensor.bifrost_first", "state": "home", "expire": 30},
        {"uid": "alarm", "entity_id": "sensor.bifrost_alarm", "state": "arm", "expire": 30},
    ]
    client = await _ws(hass, hass_ws_client)
    assert (await _call(client, "entities", entities=rows))["success"]
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bifrost_first") is None  # disabled: not added
    assert hass.states.get("sensor.bifrost_alarm").state == "arm"  # type: ignore[union-attr]
    store = bentity.store(hass)
    order = list(store["objs"])
    assert order.index("first") < order.index("alarm")  # the disabled one comes first
    store["seen"]["first"] -= 60
    store["seen"]["alarm"] -= 60
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=6))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bifrost_alarm").state == "unavailable"  # type: ignore[union-attr]


async def test_entities_before_the_platforms(hass: HomeAssistant, http: None, gateways: list[Any], entry: MockConfigEntry) -> None:
    """Rows that arrive while the entry is not loaded are added when the platforms start."""
    bentity.publish(hass, [ROWS[1] | {"domain": "binary_sensor", "attrs": {}, "unit": None, "state_class": None, "expire": None}], [])
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.bifrost_empty_confirmed") is not None


def test_short_name() -> None:
    assert bentity.short_name("Bifrost Home status") == "Home status"
    assert bentity.short_name("bifrost home") == "home"
    assert bentity.short_name("Bifrost") == "Bifrost"
    assert bentity.short_name("Kitchen") == "Kitchen"
    assert bentity.short_name(None) is None


# ---------------------------------------------------------------- dashboard card
async def test_card(hass: HomeAssistant, loaded: MockConfigEntry, hass_ws_client: Any) -> None:
    admin = await _ws(hass, hass_ws_client)
    viewer = await _ws(hass, hass_ws_client)
    msg = await _call(viewer, "card_subscribe")
    assert msg["success"]
    card_sub = msg["id"]
    first = await viewer.receive_json()
    assert first["event"] == {"map": None, "live": None, "app": False}  # no app yet: the card shows "Needs the Bifrost app"
    live = {"ts": "12:00", "people": [{"name": "Lea", "place": "room", "floor": "EG", "x": 1, "y": 2}], "ble": [], "visitors": []}
    msg = await _call(admin, "card_publish", live=live)
    assert msg["success"]
    pushed = await viewer.receive_json()
    assert pushed["event"]["live"]["people"][0]["name"] == "Lea"
    app = await _ws(hass, hass_ws_client)
    msg = await _call(app, "subscribe")  # the app connects (Bluetooth); its stream stays on its own connection
    assert msg["success"]
    assert (await viewer.receive_json())["event"] == {"app": True}
    msg = await _call(admin, "card_publish", live={"people": "nope"})
    assert not msg["success"] and msg["error"]["code"] == "invalid_format"
    await viewer.send_json_auto_id({"type": "unsubscribe_events", "subscription": card_sub})
    assert (await viewer.receive_json())["success"]


@pytest.mark.parametrize(("option", "for_all"), [(False, False), (True, True), (None, True)])
async def test_card_names(hass: HomeAssistant, loaded: MockConfigEntry, hass_ws_client: Any, hass_read_only_access_token: str, option: bool | None, for_all: bool) -> None:
    """1.2.1: a user without administrator rights sees the names, unless the option is off."""
    hass.config_entries.async_update_entry(loaded, options={} if option is None else {CONF_CARD_NAMES: option})
    await hass.async_block_till_done()
    admin = await _ws(hass, hass_ws_client)
    viewer = await hass_ws_client(hass, hass_read_only_access_token)
    person = {"name": "Lea", "place": "room", "floor": "EG", "x": 1, "y": 2}
    live = {"ts": "12:00", "people": [person], "ble": [{"name": "Lea Uhr", "x": 1, "y": 2, "floor": "EG", "icon": "watch", "group": "wear"}], "visitors": [{"name": "Tom", "door": ""}]}
    assert (await _call(viewer, "card_subscribe"))["success"]
    await viewer.receive_json()
    assert (await _call(admin, "card_publish", live=live))["success"]
    got = (await viewer.receive_json())["event"]["live"]
    assert got["people"][0]["x"] == 1
    assert ("Lea" in str(got) and "Tom" in str(got)) is for_all
    assert ("Lea" in str(got) or "Tom" in str(got)) is for_all
    assert "Lea" in str(bentity.shared(hass)["card"]["live"])  # the stored data stays whole for administrators


async def test_remove_entry_forgets_map_and_values(hass: HomeAssistant, loaded: MockConfigEntry, hass_ws_client: Any) -> None:
    """1.2.1: after the bridge is removed, no map, dots or values stay in memory, and new ones are refused."""
    admin = await _ws(hass, hass_ws_client)
    viewer = await _ws(hass, hass_ws_client)
    live = {"ts": "12:00", "people": [{"name": "Lea", "place": "room", "floor": "EG", "x": 1, "y": 2}], "ble": [], "visitors": []}
    assert (await _call(admin, "card_publish", live=live))["success"]
    assert (await _call(admin, "entities", entities=ROWS[:1]))["success"]
    assert (await _call(viewer, "card_subscribe"))["success"]
    assert (await viewer.receive_json())["event"]["live"]["people"][0]["name"] == "Lea"
    assert await hass.config_entries.async_remove(loaded.entry_id)
    await hass.async_block_till_done()
    assert (await viewer.receive_json())["event"] == {"map": None, "live": None}
    data = bentity.shared(hass)
    assert data["card"]["live"] is None and not data["ents"]["rows"] and not data["ents"]["seen"]
    for cmd, body in (("card_publish", {"live": live}), ("entities", {"entities": ROWS[:1]})):
        msg = await _call(admin, cmd, **body)
        assert not msg["success"] and msg["error"]["code"] == "not_loaded"


# ---------------------------------------------------------------- diagnostics
async def test_diagnostics(hass: HomeAssistant, loaded: MockConfigEntry, gateways: list[Any], hass_ws_client: Any) -> None:
    gateways.append(scanner("11:22:33:44:55:66", {ADDR: advert(-60, "Lea Handy")}, name="Gateway Flur"))
    client = await _ws(hass, hass_ws_client)
    await _call(client, "entities", entities=ROWS[:2])
    diag = await async_get_config_entry_diagnostics(hass, loaded)
    assert diag["bridge_version"] == VERSION and diag["gateways"] == 1 and diag["gateway_devices"] == [1]
    assert diag["entities"] == {"binary_sensor": 2, "sensor": 1}  # incl. the bridge's own entity
    text = str(diag)
    for secret in (ADDR, "11:22:33:44:55:66", "Lea", "Gateway Flur"):
        assert secret not in text
