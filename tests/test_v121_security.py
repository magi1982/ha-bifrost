"""1.2.1: a restored backup passes the same checks as a change in the app; negative chunk sizes are refused."""

from __future__ import annotations

import http.client
import json

import pytest
from test_v050_gw import _settings_svc
from test_web import _server

from bifrost_app import svc_backup
from bifrost_app.blehub import BleHub

BAD_COLOR = '"/><img src=x onerror=alert(1)>'


@pytest.mark.parametrize(
    ("kind", "oid", "data"),
    [
        ("map_colors", "all", {"preset": "neon", "own": {"neon": {"light": {"walls": BAD_COLOR}}}}),
        ("map_colors", "all", {"light": {"walls": BAD_COLOR}}),
        ("map_colors", "all", {"preset": "neon", "own": {"neon": "x"}}),
        ("map_colors", "all", {"preset": ["neon"]}),
        ("map_colors", "all", {"preset": "<img>"}),
        ("map_colors", "all", {"preset": "neon", "own": "x"}),
        ("map_colors", "all", {"preset": "neon", "own": {"pink": {}}}),
        ("map_colors", "all", {"preset": "neon", "shadow": {"neon": "x"}}),
        ("map_colors", "all", {"preset": "neon", "icon_style": "x"}),
        ("map_colors", "all", {"preset": "neon", "map_style": "x"}),
        ("map_colors", "all", {"walls": "<img>"}),
        ("weather_cfg", "all", {"lux": BAD_COLOR}),
        ("model", "outage_settings", {"min_entities": BAD_COLOR}),
        ("model", "outage_settings", {"min_entities": True}),
        ("model", "outage_settings", {"window_s": 9999}),
        ("model", "outage_settings", {"other": 5}),
        ("model", "alarm_cfg", {"state_entity": "sensor.bifrost_alarm"}),
        ("model", "normal_sensitivity", {"power": "max"}),
        ("model", "blefresh_cfg", {"device_tracker.phone": {"timeout": -1}}),
        ("model", "blefresh_cfg", {"light.x": {"timeout": 60}}),
        ("model", "blefresh_cfg", {"device_tracker.phone": 5}),
    ],
)
def test_restore_refuses_bad_settings(tmp_path, kind, oid, data):
    svc = _settings_svc(tmp_path)
    with pytest.raises(ValueError):
        svc.import_backup({"kind": "backup", "settings": {"objects": {kind: {oid: data}}}})
    assert svc.store.get_obj(kind, oid) is None and svc.store.get_value(svc_backup.BEFORE_KEY) is None


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("ble_settings", '"abc"'),
        ("ble_settings", '{"cell": "x"}'),
        ("ble_settings", '{"calm": "<img>"}'),
        ("ble_hidden", "5"),
        ("ble_hidden", '["x"]'),
        ("entities_off", "5"),
        ("floor_groups", "{}"),
        ("echo_ok", "[1]"),
        ("pets", "[]"),
        ("pets", '{"pet_free": 5}'),
        ("language", "xx"),
        ("dev_push", "maybe"),
        ("notify_target", "light.x"),
        ("opt_dismissed", "no json"),
    ],
)
def test_restore_refuses_values_that_would_stop_the_app(tmp_path, key, value):
    svc = _settings_svc(tmp_path)
    before = svc.store.get_value(key)
    with pytest.raises(ValueError):
        svc.import_backup({"kind": "backup", "settings": {"values": {key: value}}})
    assert svc.store.get_value(key) == before


def test_restore_takes_stored_values_and_old_forms(tmp_path):
    svc = _settings_svc(tmp_path)
    values = {
        "ble_settings": json.dumps({"on": True, "hide_house": False, "calm": "fast", "build": "wood", "cell": 1.0, "moves": "info"}),
        "ble_hidden": '["AA:BB:CC:DD:EE:01"]',
        "pets": '{"kind": "cat", "pet_free": ["binary_sensor.hall"]}',
        "shared_access": '["Cleaning 1"]',
        "opt_dismissed": '["sensor.a|role"]',
        "notify_target": "",
        "language": "de",
        "numbers_live": "on",
        "echo_ok": "[]",
    }
    svc.import_backup({"kind": "backup", "settings": {"values": values}})
    assert {k: svc.store.get_value(k) for k in values if k != "ble_settings"} == {k: v for k, v in values.items() if k != "ble_settings"}
    hub = BleHub(svc.store)
    assert hub.settings["calm"] == "fast" and "build" not in hub.settings and len(hub.hidden) == 1
    for old, preset in (({"light": {"walls": "#112233"}, "dark": None}, "neon"), ({}, None), ({"preset": "grey", "shadow": {"white": "soft"}, "map_style": "glass"}, "grey")):
        cleaned = svc_backup.clean_colors(old)
        assert preset is None or cleaned["preset"] == preset


def test_restore_takes_what_the_app_saves(tmp_path):
    src = _settings_svc(tmp_path)
    src.set_outage_settings({"min_entities": 7})
    src.set_map_colors({"preset": "white", "own": {"white": {"light": {"walls": "#112233"}}}})
    src.store.put_obj("model", "blefresh_cfg", {"device_tracker.phone": {"timeout": 120, "mark": "own"}, "device_tracker.tag": {}})
    src.store.put_obj("model", "normal_sensitivity", {"power": "high"})
    src.store.put_obj("model", "alarm_cfg", {"state_entity": "alarm_control_panel.house", "by_entity": None})
    src.store.put_obj("weather_cfg", "all", {"weather": "weather.home"})
    backup = json.loads(json.dumps(src.export_backup()))
    dst = _settings_svc(tmp_path, "d.db")
    dst.import_backup(backup)
    for kind, oid in (("model", "outage_settings"), ("map_colors", "all"), ("model", "normal_sensitivity"), ("model", "alarm_cfg"), ("weather_cfg", "all")):
        assert dst.store.get_obj(kind, oid) == src.store.get_obj(kind, oid) is not None
    assert dst.store.get_obj("model", "blefresh_cfg") == {"device_tracker.phone": {"timeout": 120, "mark": "own"}}


def test_negative_chunk_is_refused():
    httpd, _svc, _base = _server(dev=True)
    try:
        conn = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1], timeout=5)
        conn.putrequest("POST", "/api/entity")
        for k, v in (("Content-Type", "application/json"), ("X-Bifrost-Request", "1"), ("Transfer-Encoding", "chunked")):
            conn.putheader(k, v)
        conn.endheaders()
        conn.send(b"-1\r\nabc\r\n0\r\n\r\n")
        assert conn.getresponse().status in (400, 413)
    finally:
        httpd.shutdown()


def test_restore_takes_long_entity_ids_and_answers_broken_values(tmp_path):
    svc = _settings_svc(tmp_path)
    values = {
        "household_calendars": json.dumps(["calendar." + "a" * 200]),
        "opt_dismissed": json.dumps(["binary_sensor." + "a" * 200 + "|some_key"]),
    }
    svc.import_backup({"kind": "backup", "settings": {"values": values}})
    assert {k: svc.store.get_value(k) for k in values} == values
    for key, value in (("ble_settings", '{"calm": []}'), ("floor_groups", "[" * 100_000)):
        with pytest.raises(ValueError):
            svc.import_backup({"kind": "backup", "settings": {"values": {key: value}}})
