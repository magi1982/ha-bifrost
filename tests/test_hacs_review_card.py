"""HACS review (hacs/default#15816): the card keeps what the app sends – language, weather, uncertainty, climate."""

import importlib
import re
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_pkg = types.ModuleType("bbridge")
_pkg.__path__ = [str(ROOT / "custom_components" / "bifrost_bridge")]
sys.modules.setdefault("bbridge", _pkg)
card = importlib.import_module("bbridge.card")
CARD = (ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")


def _body(name: str) -> str:
    i = CARD.index(f"function {name}(")
    return CARD[i : CARD.index("\n}", i)]


def test_bridge_passes_uncertainty_on():
    live = {
        "people": [
            {"name": "Alex", "x": 1, "y": 1, "err": 2.5, "unsure": True},
            {"name": "Sam", "x": 1, "y": 1, "err": 99, "unsure": "yes"},
            {"name": "Kim"},
        ]
    }
    people = card.clean_live(live)["people"]
    assert people[0]["err"] == 2.5 and people[0]["unsure"] is True
    assert people[1]["err"] == 8.0 and "unsure" not in people[1]  # clamped, only a real true counts
    assert "err" not in people[2] and "unsure" not in people[2]


def test_card_keeps_language_and_weather():
    body = _body("cleanMap")
    assert "out.lang = m.lang" in body and "out.weather = w" in body
    keys = re.findall(r'"([^"]+)"', re.search(r"const WEATHER_KEYS = \[([^\]]*)\]", CARD).group(1))
    assert keys == list(card._WEATHER)  # the same entities the bridge validates


def test_card_reads_climate_per_area():
    m = re.search(r"\^\((light\|[a-z_|]+)\)", CARD)
    assert m and "climate" in m.group(1).split("|")
