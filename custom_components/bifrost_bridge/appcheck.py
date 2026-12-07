"""Does this Home Assistant have the Supervisor and the Bifrost app? Pure logic, no Home Assistant import.

The bridge alone does nothing: the Bifrost app sends Bluetooth requests, entities and the map. Apps run only on
Home Assistant OS or Supervised. The config flow uses this module to tell the owner what is missing.
"""

from __future__ import annotations

from typing import Any

APP_SLUG = "bifrost"
REPO_URL = "https://github.com/magi1982/ha-bifrost"
ADD_REPO_URL = "https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fmagi1982%2Fha-bifrost"
APP_PAGE_URL = "https://my.home-assistant.io/redirect/supervisor_addon/?addon={slug}"
DOCS_URL = "https://github.com/magi1982/ha-bifrost#app-and-bridge"

RUNNING = "running"
STOPPED = "stopped"
MISSING = "missing"
UNKNOWN = "unknown"


def is_bifrost(slug: object) -> bool:
    """The app's slug: ``bifrost`` (local) or ``<repository hash>_bifrost`` (from the app store)."""
    return isinstance(slug, str) and (slug == APP_SLUG or slug.endswith("_" + APP_SLUG))


def find_app(addons: Any) -> tuple[str, str | None]:
    """State and slug of the Bifrost app from the Supervisor's app list.

    ``addons`` is a list of dicts (``slug``, ``state``) or a dict ``slug -> info``. ``None`` or another type means
    Home Assistant gave no list: the answer is ``unknown``, so the flow shows no false hint.
    """
    if isinstance(addons, dict):
        items = [{**info, "slug": slug} if isinstance(info, dict) else {"slug": slug} for slug, info in addons.items()]
    elif isinstance(addons, list):
        items = [a for a in addons if isinstance(a, dict)]
    else:
        return UNKNOWN, None
    for app in items:
        slug = app.get("slug")
        if is_bifrost(slug):
            return (RUNNING if app.get("state") == "started" else STOPPED), str(slug)
    return MISSING, None


def app_page(slug: str | None) -> str:
    """Link to the app's page; without a valid slug the link to add the repository."""
    if slug and is_bifrost(slug) and slug.replace("_", "").isalnum():
        return APP_PAGE_URL.format(slug=slug)
    return ADD_REPO_URL
