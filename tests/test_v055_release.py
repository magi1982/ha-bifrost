"""0.55: official builder, health check, Marketplace readiness and findability (llms.txt, docs site). Example data only."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "bifrost"
CC = ROOT / "custom_components" / "bifrost_bridge"


def test_versions_match():
    from bifrost_app import __version__

    cfg = {"version": re.search(r'^version: "([^"]+)"', (APP / "config.yaml").read_text(encoding="utf-8"), re.MULTILINE)[1]}
    py = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    man = json.loads((CC / "manifest.json").read_text(encoding="utf-8"))
    assert cfg["version"] == __version__ == py["project"]["version"] == man["version"] == "0.55.4"
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.55.2] – 2026-12-06" in log and "## [0.55.1] – 2026-12-06" in log and "## [0.55.0] – 2026-12-06" in log and log == (APP / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (APP / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.55" in docs and "### Neu in 0.55" in docs


def test_builder_and_healthcheck():
    assert not (APP / "build.yaml").exists()
    config = (APP / "config.yaml").read_text(encoding="utf-8")
    assert "\nimage: ghcr.io/magi1982/bifrost\n" in config  # 0.55.1: pre-built image
    docker = (APP / "Dockerfile").read_text(encoding="utf-8")
    assert "ARG BUILD_FROM=ghcr.io/home-assistant/base-python:" in docker
    assert "HEALTHCHECK" in docker and "8099" in docker
    assert 'org.opencontainers.image.source="https://github.com/magi1982/ha-bifrost"' in docker
    assert "pip" not in docker  # standard library only
    text = (ROOT / ".github" / "workflows" / "builder.yaml").read_text(encoding="utf-8")
    for job in ("  prepare:", "  build:", "  manifest:"):
        assert job in text
    assert "IMAGE_NAME: bifrost" in text and "context: ./bifrost" in text and "worldmap" not in text


def test_marketplace_ready():
    man = json.loads((CC / "manifest.json").read_text(encoding="utf-8"))
    for key in ("domain", "name", "version", "documentation", "issue_tracker", "codeowners"):
        assert man[key], key
    assert 1 <= len(man["categories"]) <= 3
    assert list(man)[:2] == ["domain", "name"] and list(man)[2:] == sorted(list(man)[2:])
    assert (CC / "brand" / "icon.png").exists()
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    assert hacs["name"] and hacs["homeassistant"]
    ci = (ROOT / ".github" / "workflows" / "ci.yaml").read_text(encoding="utf-8")
    assert "hacs/action@" in ci and "ignore:" not in ci and "hassfest" in ci


def test_findability_files():
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    assert llms.startswith("# Bifrost\n\n> ") and "## Installation" in llms and "## FAQ" in llms
    for fn, words in (
        ("README.md", ("### At a glance", "## Quick start", "## Compatibility", "## FAQ")),
        ("README.de.md", ("### Auf einen Blick", "## Schnellstart", "## Kompatibilität", "## Häufige Fragen")),
    ):
        text = (ROOT / fn).read_text(encoding="utf-8")
        for w in words:
            assert w in text, (fn, w)
    assert (ROOT / "tools" / "site.py").exists() and (ROOT / ".github" / "workflows" / "pages.yaml").exists()
    for f in ("bug_report.yml", "feature_request.yml", "config.yml"):
        assert (ROOT / ".github" / "ISSUE_TEMPLATE" / f).exists()


def test_no_private_data_in_new_files():
    pat = re.compile(r"[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+\.[\w.]+|\b192\.168\.\d+\.\d+\b")
    for f in ("llms.txt", "CONTRIBUTING.md", ".github/ISSUE_TEMPLATE/bug_report.yml"):
        assert not pat.search((ROOT / f).read_text(encoding="utf-8")), f
