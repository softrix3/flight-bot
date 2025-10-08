"""Simple JSON-backed i18n loader."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass(slots=True)
class Translator:
    """Resolve translation keys from locale JSON dictionaries."""

    locales_path: Path
    default_locale: str = "en"
    _catalogue: dict[str, dict[str, Any]] = field(default_factory=dict, init=False)

    def _load(self, locale: str) -> None:
        """Load locale JSON file into catalogue if not cached."""

        if locale in self._catalogue:
            return

        locale_path = self.locales_path / f"{locale}.json"
        try:
            with locale_path.open("r", encoding="utf-8") as handler:
                self._catalogue[locale] = json.load(handler)
        except FileNotFoundError:
            self._catalogue[locale] = {}
        except json.JSONDecodeError:
            self._catalogue[locale] = {}

    def gettext(self, key: str, locale: str | None = None, **kwargs: Any) -> str:
        """Return translated string for *key* with locale fallback."""

        requested_locale = locale or self.default_locale
        self._load(requested_locale)
        if requested_locale != self.default_locale:
            self._load(self.default_locale)

        message = self._resolve_key(self._catalogue.get(requested_locale, {}), key)
        if message is None and requested_locale != self.default_locale:
            message = self._resolve_key(self._catalogue.get(self.default_locale, {}), key)
        if message is None:
            message = key

        if kwargs:
            try:
                return message.format(**kwargs)
            except Exception:
                return message
        return message

    def _resolve_key(self, payload: dict[str, Any], key: str) -> str | None:
        current: Any = payload
        for fragment in key.split('.'):
            if isinstance(current, dict) and fragment in current:
                current = current[fragment]
            else:
                return None
        return current if isinstance(current, str) else None


def build_translator(locales_path: Path, default_locale: str = "en") -> Callable[..., str]:
    """Return callable translation helper bound to translator instance."""

    translator = Translator(locales_path=locales_path, default_locale=default_locale)

    def _t(key: str, **kwargs: Any) -> str:
        return translator.gettext(key, **kwargs)

    return _t
