"""Bifrost Bridge: it shows that it needs the Bifrost app and the Supervisor (pure logic and texts)."""

import importlib
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(CC)]
sys.modules.setdefault("bbridge", _pkg)
appcheck = importlib.import_module("bbridge.appcheck")
CARD = (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")


def test_app_state_from_a_list():
    assert appcheck.find_app([{"slug": "core_ssh", "state": "started"}, {"slug": "a1b2c3d4_bifrost", "state": "started"}]) == ("running", "a1b2c3d4_bifrost")
    assert appcheck.find_app([{"slug": "local_bifrost", "state": "stopped"}]) == ("stopped", "local_bifrost")
    assert appcheck.find_app([{"slug": "bifrost", "state": "error"}]) == ("stopped", "bifrost")
    assert appcheck.find_app([{"slug": "core_ssh", "state": "started"}]) == ("missing", None)
    assert appcheck.find_app([]) == ("missing", None)


def test_app_state_from_a_dict_and_unknown_input():
    assert appcheck.find_app({"a1b2c3d4_bifrost": {"state": "started"}}) == ("running", "a1b2c3d4_bifrost")
    assert appcheck.find_app({"x_other": {"state": "started"}}) == ("missing", None)
    for nothing in (None, "addons", 3):
        assert appcheck.find_app(nothing) == ("unknown", None)  # no list: never a false hint


def test_similar_slugs_are_not_bifrost():
    for slug in ("bifrost2", "mybifrost", "a1_bifrost_beta", "", None, 5):
        assert not appcheck.is_bifrost(slug)


def test_app_page_link_is_safe():
    assert appcheck.app_page("a1b2c3d4_bifrost").endswith("?addon=a1b2c3d4_bifrost")
    assert appcheck.app_page(None) == appcheck.ADD_REPO_URL
    assert appcheck.app_page("x_bifrost&evil=1") == appcheck.ADD_REPO_URL  # never builds a link from odd input


def test_setup_texts_in_both_languages():
    for lang, words in (("en", ("Home Assistant OS or Supervised", "{link}", "{docs}")), ("de", ("Home Assistant OS oder Supervised", "{link}", "{docs}"))):
        data = json.loads((CC / "translations" / f"{lang}.json").read_text(encoding="utf-8"))
        cfg = data["config"]
        assert words[0] in cfg["abort"]["no_supervisor"] and words[2] in cfg["abort"]["no_supervisor"]
        for step in ("app_missing", "app_stopped"):
            assert cfg["step"][step]["title"] and words[1] in cfg["step"][step]["description"]


def test_manifest_loads_after_hassio():
    manifest = json.loads((CC / "manifest.json").read_text())
    assert manifest["after_dependencies"] == ["hassio"]
    assert list(manifest)[:2] == ["domain", "name"] and list(manifest)[2:] == sorted(list(manifest)[2:])


def test_card_says_it_needs_the_app():
    assert 'noApp: "Needs the Bifrost app"' in CARD and 'noApp: "Braucht die App Bifrost"' in CARD
    assert "Home Assistant OS or Supervised" in CARD and "Home Assistant OS oder Supervised" in CARD
    assert f'const APP_URL = "{appcheck.ADD_REPO_URL}"' in CARD  # one fixed link, never from data
    assert 'if (own(msg, "app")) this._app = msg.app === true;' in CARD
    assert 'rel="noopener noreferrer"' in CARD
