"""1.0.1: the bridge limits the size of WebSocket messages; the page escapes values from Home Assistant. Example data only."""

import ast
import importlib
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
HTML = (ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html").read_text(encoding="utf-8")

_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
ents = importlib.import_module("bbridge.ents")
card = importlib.import_module("bbridge.card")


def _schema(name: str) -> str:
    """Source of the websocket_command decorator of one handler in __init__.py."""
    tree = ast.parse((CC / "__init__.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    dec = next(d for d in fn.decorator_list if isinstance(d, ast.Call) and ast.unparse(d.func).endswith("websocket_command"))
    return ast.unparse(dec)


def test_entities_schema_limits_lists():
    src = _schema("ws_entities")
    assert "vol.Optional('entities'): vol.All(list, vol.Length(max=ents.MAX_ROWS))" in src
    assert "vol.Optional('remove'): vol.All(list, vol.Length(max=ents.MAX_ROWS))" in src


def test_card_publish_schema_limits_objects():
    src = _schema("ws_card_publish")
    assert "vol.Optional('map'): vol.All(dict, vol.Length(max=card.MAX_KEYS))" in src
    assert "vol.Optional('live'): vol.All(dict, vol.Length(max=card.MAX_KEYS))" in src
    assert 0 < card.MAX_KEYS <= 64


def test_schemas_reject_too_large_input():
    vol = pytest.importorskip("voluptuous")
    lst = vol.Schema(vol.All(list, vol.Length(max=ents.MAX_ROWS)))
    assert len(lst(["sensor_a"] * ents.MAX_ROWS)) == ents.MAX_ROWS
    with pytest.raises(vol.Invalid):
        lst(["sensor_a"] * (ents.MAX_ROWS + 1))
    obj = vol.Schema(vol.All(dict, vol.Length(max=card.MAX_KEYS)))
    assert obj({"ts": "", "floors": []})
    with pytest.raises(vol.Invalid):
        obj({f"k{i}": i for i in range(card.MAX_KEYS + 1)})
    with pytest.raises(vol.Invalid):
        obj(["not", "a", "dict"])


def test_page_escapes_ids_in_attributes():
    assert "data-pecm=\"'+esc(x[0])+'\"" in HTML
    for attr in ("edsave", "edren", "edhide"):
        assert f"data-{attr}=\"'+esc(p.id)+'\"" in HTML
    assert not re.search(r"data-(pecm|edsave|edren|edhide)=\"'\+(?!esc\()", HTML)
