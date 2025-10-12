"""Unit tests for keyboard helpers."""

from bot.keyboards.common import build_location_keyboard
from domain import AirportOption


def _sample_options() -> list[AirportOption]:
    return [
        AirportOption(code="RIX", city="Riga", country="Latvia", name="Riga International", score=100.0),
    ]


def test_location_keyboard_without_gettext() -> None:
    keyboard = build_location_keyboard(_sample_options())
    assert keyboard.inline_keyboard
    assert keyboard.inline_keyboard[0][0].callback_data.startswith(":opt:")


def test_location_keyboard_with_custom_gettext() -> None:
    def _uppercase(text: str, **kwargs: str) -> str:
        formatted = text.format(**kwargs) if kwargs else text
        return formatted.upper()

    keyboard = build_location_keyboard(_sample_options(), gettext=_uppercase, prefix="search:test")
    assert keyboard.inline_keyboard
    control_row = keyboard.inline_keyboard[-1]
    assert all(btn.text.isupper() for btn in control_row)
