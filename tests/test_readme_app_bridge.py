"""README: the app is the main part, the Bifrost Bridge an optional extra (HACS review)."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).parents[1]
BLOB = "https://github.com/magi1982/ha-bifrost/blob/main/"


def _site():
    spec = importlib.util.spec_from_file_location("site_builder", ROOT / "tools" / "site.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_readmes_say_bridge_needs_app_at_the_top():
    for name, needs, works in (
        ("README.md", "The bridge needs the Bifrost app and Home Assistant OS or Supervised.", "The app works without the bridge."),
        ("README.de.md", "Die Bridge braucht die App Bifrost und Home Assistant OS oder Supervised.", "Die App funktioniert ohne Bridge."),
    ):
        text = (ROOT / name).read_text()
        top = text[: text.index("Experiment")]
        assert needs in top and works in top, name


def test_bridge_section_keeps_its_anchor_and_starts_with_the_need():
    for name, first in (("README.md", "**Requires the Bifrost app and Home Assistant OS or Supervised.**"), ("README.de.md", "**Braucht die App Bifrost und Home Assistant OS oder Supervised.**")):
        text = (ROOT / name).read_text()
        assert text.count("\n#### Bifrost Bridge\n") == 1, name  # manifest documentation links to #bifrost-bridge
        assert text.split("\n#### Bifrost Bridge\n", 1)[1].startswith(first), name
        assert "#bifrost-bridge-1" not in text, name


def test_readmes_have_no_relative_file_links_and_no_version_history():
    for name in ("README.md", "README.de.md"):
        text = (ROOT / name).read_text()
        for rel in ('href="README', "](SECURITY.md)", "](NEXT.md)", "](llms.txt)", "](custom_components/"):
            assert rel not in text, (name, rel)  # HACS shows the README without the repository around it
        assert "### New in" not in text and "### Neu in" not in text, name
        assert BLOB + "CHANGELOG.md" in text, name


def test_bridge_setup_text_says_it_needs_the_app():
    for lang, words in (("en", "It needs the Bifrost app and Home Assistant OS or Supervised."), ("de", "Sie braucht die App Bifrost und Home Assistant OS oder Supervised.")):
        import json

        data = json.loads((ROOT / "custom_components" / "bifrost_bridge" / "translations" / f"{lang}.json").read_text())
        assert words in data["config"]["step"]["user"]["description"]


def test_site_keeps_absolute_readme_links_on_the_site():
    site = _site()
    assert site._link(BLOB + "README.de.md", "en") == "de/"
    assert site._link(BLOB + "README.md", "de") == "../"
    assert site._link(BLOB + "llms.txt", "de") == "../llms.txt"
    assert site._link(BLOB + "SECURITY.md", "en") == BLOB + "SECURITY.md"
