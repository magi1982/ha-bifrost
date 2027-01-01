"""0.50: backup of the map and the settings as one file, and restore (NEXT.md 0.50 proposal 28).

The file holds the house export (maps, floor plans, calibration) and the settings the owner made: people,
door roles, proofs, push topics, notification target, sensor status and more. Learned models are not in it –
Bifrost learns them again. A restore checks everything first and writes nothing when one part is wrong.
"""

from __future__ import annotations

import json
import re

from . import __version__, alarm, blefresh, blehub, bluetooth, housemap, i18n, normal
from .categories import STATUSES, is_valid_category, is_valid_role

KINDS = ("person", "layout", "door_role", "proof", "pattern_entity", "incident_exc", "exception", "label", "map_colors", "weather_cfg", "settings", "push", "pets")
MODEL_IDS = ("alarm_cfg", "blefresh_cfg", "outage_settings", "normal_sensitivity", "everyday_user", "sensorcheck_dismissed")
VALUES = (
    "notify_target",
    "language",
    "household_calendars",
    "shared_access",
    "access_entities",
    "access_ignored",
    "pets",
    "dev_push",
    "floor_groups",
    "numbers_live",
    "echo_ok",
    "entities_off",
    "opt_dismissed",
    "ble_settings",
    "ble_hidden",
    "calib_device",
)
ID_RE = re.compile(r"^[^\x00-\x1f]{1,400}$")
EID_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]{1,200}$")
MAX_ITEM = 200_000  # bytes of one stored object
MAX_ITEMS = 20_000
MAX_VALUE = 200_000
BEFORE_KEY = "backup_before_restore"


OUTAGE_RANGE = {"min_entities": (2, 50), "window_s": (2, 120), "hold_min": (1, 60)}


# values that are a JSON list of texts
TEXT_LISTS = ("household_calendars", "shared_access", "access_entities", "access_ignored", "floor_groups", "echo_ok", "entities_off", "opt_dismissed", "ble_hidden")
CHOICES = {"dev_push": ("on", "off"), "numbers_live": ("on", "off"), "language": i18n.LANGUAGES}


def clean_value(key: str, value: str) -> str:
    """1.2.1: a stored value has the form that the app reads at the start. A wrong one would stop the app. Raises ValueError."""
    bad = ValueError(f"invalid value {key}")
    if key in CHOICES:
        if value not in CHOICES[key]:
            raise bad
        return value
    if key == "notify_target":
        if value and not re.fullmatch(r"[a-z0-9_]{1,120}", value):
            raise bad
        return value
    if key == "calib_device":
        if not ID_RE.fullmatch(value):
            raise bad
        return value
    try:
        data = json.loads(value)
    except (ValueError, RecursionError) as err:  # RecursionError: nested without end
        raise bad from err
    if key in TEXT_LISTS:
        if not isinstance(data, list) or not all(isinstance(x, str) and ID_RE.fullmatch(x) for x in data):
            raise bad
        if key == "ble_hidden" and not all(bluetooth.ADDR.match(x) for x in data):
            raise bad
    elif key == "pets":
        free = data.get("pet_free") or [] if isinstance(data, dict) else None
        if not isinstance(free, list) or not all(isinstance(x, str) and EID_RE.fullmatch(x) for x in free):
            raise bad
    elif key == "ble_settings":
        if not isinstance(data, dict):
            raise bad
        try:
            data = blehub.BleHub.checked_settings(data, {})
        except TypeError as err:  # a list or an object instead of a word
            raise bad from err
    return json.dumps(data)


def clean_colors(data: dict) -> dict:
    """The stored map colours, also in the form from before 0.40. A wrong value is refused, not replaced."""
    if "preset" not in data:
        if set(data) - {"light", "dark"}:
            raise ValueError("colours: light and dark expected")
        st = housemap.color_settings(data)
        return {**st, "own": {p: housemap.validate_colors(v) for p, v in st["own"].items()}}
    shadow = data.get("shadow") or {}
    if not isinstance(shadow, dict) or any(k not in housemap.PRESETS or v not in housemap.SHADOWS for k, v in shadow.items()):
        raise ValueError("colours: invalid shadow")
    st = housemap.validate_color_settings({k: v for k, v in data.items() if k != "shadow"})
    return {**st, "shadow": dict(shadow)}


def clean_object(kind: str, oid: str, data: dict) -> dict:
    """1.2.1: the settings that the pages draw or the app calculates with pass the same check as a change in the app.

    A backup file can come from anywhere. Raises ValueError."""
    if kind == "map_colors":
        return clean_colors(data)
    if kind == "weather_cfg":
        return housemap.validate_weather(data)
    if kind != "model":
        return data
    if oid == "alarm_cfg":
        return alarm.validate_cfg(data)
    if oid == "normal_sensitivity":
        return normal.validate_sensitivity(data) if data else {}
    if oid == "blefresh_cfg":
        out = {}
        for eid, change in data.items():
            if not isinstance(change, dict):
                raise ValueError("invalid Bluetooth setting")
            if change:
                out.update([blefresh.validate_setting({**change, "entity_id": eid})])
        return out
    if oid == "outage_settings":
        for k, v in data.items():
            lo, hi = OUTAGE_RANGE.get(k, (1, 0))
            if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
                raise ValueError(f"invalid outage setting {str(k)[:40]}")
    return data


class BackupMixin:
    """Mixed into BifrostService."""

    def _settings_part(self) -> dict:
        objects: dict[str, dict] = {k: dict(self.store.list_items(k)) for k in KINDS}
        objects["model"] = {i: d for i in MODEL_IDS if (d := self.store.get_obj("model", i)) is not None}
        values = {k: v for k in VALUES if (v := self.store.get_value(k)) is not None}
        return {"objects": {k: v for k, v in objects.items() if v}, "values": values, "overrides": self.store.get_overrides()}

    def export_backup(self) -> dict:
        house = self.export_house(True)
        return {"bifrost": __version__, "kind": "backup", "created": house["created"], "house": house, "settings": self._settings_part()}

    @staticmethod
    def _check_settings(st: object) -> tuple[list, dict, dict]:
        if not isinstance(st, dict):
            raise ValueError("invalid settings")
        objs, vals, ovs = st.get("objects") or {}, st.get("values") or {}, st.get("overrides") or {}
        if not isinstance(objs, dict) or not isinstance(vals, dict) or not isinstance(ovs, dict):
            raise ValueError("invalid settings")
        items = []
        for kind, group in objs.items():
            if kind not in (*KINDS, "model") or not isinstance(group, dict):
                raise ValueError(f"unknown settings kind {str(kind)[:40]}")
            for oid, data in group.items():
                if not isinstance(oid, str) or not ID_RE.fullmatch(oid) or not isinstance(data, dict):
                    raise ValueError(f"invalid entry in {kind}")
                if kind == "model" and oid not in MODEL_IDS:
                    raise ValueError(f"unknown model entry {oid[:40]}")
                if len(json.dumps(data)) > MAX_ITEM:
                    raise ValueError(f"entry too large in {kind}")
                try:
                    items.append((kind, oid, clean_object(kind, oid, data)))
                except (TypeError, AttributeError) as err:  # a value of the wrong type deep inside
                    raise ValueError(f"invalid entry in {kind}") from err
        if len(items) > MAX_ITEMS:
            raise ValueError("too many entries")
        for k, v in vals.items():
            if k not in VALUES or not isinstance(v, str) or len(v) > MAX_VALUE:
                raise ValueError(f"invalid value {str(k)[:40]}")
        vals = {k: clean_value(k, v) for k, v in vals.items()}
        if len(ovs) > MAX_ITEMS:
            raise ValueError("too many sensor settings")
        for eid, ov in ovs.items():
            ok = isinstance(eid, str) and EID_RE.fullmatch(eid) and isinstance(ov, dict) and ov.get("status") in STATUSES
            if not ok or not is_valid_category(ov.get("category")) or not is_valid_role(ov.get("role")):
                raise ValueError(f"invalid sensor setting {str(eid)[:60]}")
        return items, vals, ovs

    def import_backup(self, body: object) -> dict:
        """Check the whole file first, keep a copy of the current settings, then write house and settings."""
        if isinstance(body, dict) and body.get("kind") == "house":
            return {"house": self.import_house(body), "settings": None, "restart": False}
        if not isinstance(body, dict) or body.get("kind") != "backup":
            raise ValueError("not a Bifrost backup")
        items, vals, ovs = self._check_settings(body.get("settings"))
        house = body.get("house")
        if house is not None and (not isinstance(house, dict) or house.get("kind") != "house"):
            raise ValueError("invalid house part")
        self.store.set_value(BEFORE_KEY, json.dumps(self._settings_part()))  # one step back is always possible
        report = self.import_house(house) if house else None  # validates maps and plans before it writes
        for kind, oid, data in items:
            self.store.put_obj(kind, oid, data)
        for k, v in vals.items():
            self.store.set_value(k, v)
        for eid, ov in ovs.items():
            self.store.set_override(eid, ov["status"], ov.get("category"), ov.get("role"))
        self._scan_requested.set()  # sensor settings take effect with the next scan
        self.want.touch()
        return {"house": report, "settings": {"objects": len(items), "values": len(vals), "sensors": len(ovs)}, "restart": True}
