"""Basic smoke tests for the scaffold."""

from pathlib import Path

from core.i18n import build_translator


def test_translator_loads_default_locale() -> None:
    translator = build_translator(Path("i18n"), "en")
    message = translator.gettext("en", "help.text")
    assert "flight" in message.lower()
