"""1.0.0: every version string agrees and the docs carry the release."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "bifrost"
CC = ROOT / "custom_components" / "bifrost_bridge"


def test_version_100_everywhere():
    from bifrost_app import __version__

    cfg = re.search(r'^version: "([^"]+)"', (APP / "config.yaml").read_text(encoding="utf-8"), re.MULTILINE)[1]
    py = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    man = json.loads((CC / "manifest.json").read_text(encoding="utf-8"))["version"]
    assert cfg == __version__ == py == man and __version__.startswith("1.")  # 1.0.1: patch releases, 1.1: menu
    assert f'VERSION = "{__version__}"' in (CC / "const.py").read_text(encoding="utf-8")
    assert f'const CARD_VERSION = "{__version__}"' in (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [1.0.0] – 2026-12-09" in log and log == (APP / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (APP / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 1.0" in docs and "### Neu in 1.0" in docs
