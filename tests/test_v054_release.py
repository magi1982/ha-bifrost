"""0.54: Bifrost Bridge to quality scale Platinum – versions, changelog, docs and the quality scale file."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CC = ROOT / "custom_components" / "bifrost_bridge"


def test_version_054_and_changelog():
    from bifrost_app import __version__

    assert __version__ == "0.54.0"
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.54.0] – 2026-12-06" in log
    assert log == (ROOT / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (ROOT / "bifrost" / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.54" in docs and "### Neu in 0.54" in docs
    assert json.loads((CC / "manifest.json").read_text(encoding="utf-8"))["version"] == "0.54.0"
    assert 'const CARD_VERSION = "0.54.0"' in (CC / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")


def test_quality_scale_has_no_open_rule():
    text = (CC / "quality_scale.yaml").read_text(encoding="utf-8")
    assert "todo" not in text
    for rule in ("strict-typing: done", "test-coverage: done", "runtime-data: done", "has-entity-name: done", "diagnostics: done", "repair-issues: done"):
        assert rule in text


def test_translations_match():
    en = json.loads((CC / "translations" / "en.json").read_text(encoding="utf-8"))
    de = json.loads((CC / "translations" / "de.json").read_text(encoding="utf-8"))

    def keys(d, pre=""):
        out = set()
        for k, v in d.items():
            out |= keys(v, f"{pre}{k}.") if isinstance(v, dict) else {pre + k}
        return out

    assert keys(en) == keys(de)
    assert "{ha_version}" in de["issues"]["ha_api_changed"]["description"]
    icons = json.loads((CC / "icons.json").read_text(encoding="utf-8"))
    assert set(icons["entity"]["sensor"]["home_status"]["state"]) == set(en["entity"]["sensor"]["home_status"]["state"])
