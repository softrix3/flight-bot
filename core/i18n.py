"""Simple JSON-backed i18n loader."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.utils import load_json


@dataclass(slots=True)
class Translator:
    """Resolve translation keys from locale JSON dictionaries."""

    locales_path: Path
    default_locale: str = "en"

    def __post_init__(self) -> None:  # noqa: D401 - dataclass hook
        self._catalogue: dict[str, dict[str, Any]] = {}
        self._load_catalogue()

    def _load_catalogue(self) -> None:
        for locale_path in self.locales_path.glob("*.json"):
            self._catalogue[locale_path.stem] = load_json(locale_path)

    def gettext(self, locale: str, key: str, **kwargs: Any) -> str:
        """Return translated string for *key*, falling back to default locale."""

        language_pack = self._catalogue.get(locale) or self._catalogue.get(self.default_locale, {})
        message = self._resolve_key(language_pack, key)
        if message is None:
            message = key
        return message.format(**kwargs)

    def _resolve_key(self, payload: dict[str, Any], key: str) -> str | None:
        current: Any = payload
        for path_fragment in key.split('.'):
            if isinstance(current, dict) and path_fragment in current:
                current = current[path_fragment]
            else:
                return None
        if isinstance(current, str):
            return current
        return None


def build_translator(locales_path: Path, default_locale: str) -> Translator:
    """Convenience helper to build a translator instance."""

    return Translator(locales_path=locales_path, default_locale=default_locale)
