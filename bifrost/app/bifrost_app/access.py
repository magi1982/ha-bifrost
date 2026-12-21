"""Who may open the app: only active administrators of Home Assistant (1.1.2).

Ingress lets every logged-in user through on some Home Assistant versions, and `panel_admin` only hides
the menu entry. The Supervisor adds the user id to every Ingress request and removes a header with this
name that comes from the browser. The role comes from the user list of Home Assistant.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

LOG = logging.getLogger(__name__)
USER_HEADER = "X-Remote-User-Id"
ADMIN_GROUP = "system-admin"
FRESH_S = 60  # a changed role counts after one minute at the latest
STALE_S = 300  # Home Assistant does not answer: the last list stays valid this long
RETRY_S = 5  # pause after a failed read


def admin_ids(users: list[dict]) -> frozenset[str]:
    """Ids of the active administrators and the owner, from `config/auth/list`."""
    return frozenset(
        u["id"]
        for u in users
        if isinstance(u, dict) and isinstance(u.get("id"), str) and u["id"] and u.get("is_active") is True and (u.get("is_owner") is True or ADMIN_GROUP in (u.get("group_ids") or []))
    )


class AdminGate:
    """Answers "is this user an administrator?" and keeps the user list for a short time."""

    def __init__(self, list_users: Callable[[], list[dict]], clock: Callable[[], float] = time.monotonic) -> None:
        self._list_users, self._clock = list_users, clock
        self._lock = threading.Lock()
        self._list: tuple[frozenset[str], float] | None = None  # administrators and the time of the read
        self._retry_at = float("-inf")

    def is_admin(self, user_id: str | None) -> bool | None:
        """True or False; None = Home Assistant gave no user list (the caller must refuse)."""
        if not user_id:
            return False
        # One request reads the list. The others wait only when there is no valid list yet.
        if self._due() and self._lock.acquire(blocking=self._valid() is None):
            try:
                if self._due():
                    self._read()
            finally:
                self._lock.release()
        admins = self._valid()
        return None if admins is None else user_id in admins

    def _due(self) -> bool:
        now = self._clock()
        return (self._list is None or now - self._list[1] >= FRESH_S) and now >= self._retry_at

    def _valid(self) -> frozenset[str] | None:
        found = self._list
        return found[0] if found and self._clock() - found[1] < STALE_S else None

    def _read(self) -> None:
        started = self._clock()
        try:
            self._list = (admin_ids(self._list_users()), started)
        except Exception as err:  # noqa: BLE001 – any failure means "unknown", never "allowed"
            LOG.warning("Could not read the users of Home Assistant: %s", type(err).__name__)
            self._retry_at = self._clock() + RETRY_S


_TEXT = {
    "en": {
        False: ("Only for administrators", "Bifrost shows private data about your home. Only administrators of Home Assistant can open it."),
        None: ("Please try again", "Bifrost cannot check your user right now. Wait a moment and load the page again."),
    },
    "de": {
        False: ("Nur für Administratoren", "Bifrost zeigt private Daten über dein Zuhause. Nur Administratoren von Home Assistant können es öffnen."),
        None: ("Bitte versuche es nochmals", "Bifrost kann deinen Benutzer gerade nicht prüfen. Warte kurz und lade die Seite neu."),
    },
}


def refusal_page(verdict: bool | None, language: str) -> bytes:
    """Small page for a refused user. It contains no data of the home."""
    lang = "de" if language == "de" else "en"
    title, text = _TEXT[lang][verdict]
    return (
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Bifrost</title>'
        "<style>:root{color-scheme:light dark}body{margin:0;padding:24px 16px;font:16px/1.5 Roboto,system-ui,sans-serif;background:light-dark(#fafafa,#111318);color:light-dark(#212121,#e8eaf0)}"
        "main{max-width:480px;margin:auto;padding:16px;border:1px solid light-dark(#e0e0e0,#2c313c);border-radius:12px;background:light-dark(#fff,#1c1f26)}"
        "h1{margin:0 0 8px;font-size:20px}p{margin:0}</style>"
        f"</head><body><main><h1>{title}</h1><p>{text}</p></main></body></html>"
    ).encode()
