"""Unit tests for the date picker helpers."""

from datetime import date

import pytest

from bot.keyboards.date_picker import (
    DATE_PREFIX,
    DatePickerContext,
    apply_preset,
    build_date_picker,
    first_day_of_month,
    parse_callback_data,
    parse_manual_date,
    shift_month,
)


def test_parse_manual_date_valid_and_invalid() -> None:
    assert parse_manual_date("2025-02-14") == date(2025, 2, 14)
    assert parse_manual_date(" 2025-02-01 ") == date(2025, 2, 1)
    assert parse_manual_date("2025/02/01") is None
    assert parse_manual_date("2025-13-01") is None


def test_parse_callback_data_variants() -> None:
    action = parse_callback_data(f"{DATE_PREFIX}:day:2025-02-14")
    assert action and action.kind == "day" and action.value == "2025-02-14"

    action = parse_callback_data(f"{DATE_PREFIX}:next:2025-03-01")
    assert action and action.kind == "next" and action.value == "2025-03-01"

    action = parse_callback_data("dp:preset:next_weekend:departure")
    assert action and action.kind == "preset" and action.value == "next_weekend:departure"


def test_shift_month_rolls_year() -> None:
    assert shift_month(date(2025, 12, 1), 1) == date(2026, 1, 1)
    assert shift_month(date(2025, 1, 1), -1) == date(2024, 12, 1)


def test_apply_preset_next_weekend_departure(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeDate(date):
        @classmethod
        def today(cls) -> date:
            return date(2025, 2, 10)

    monkeypatch.setattr("bot.keyboards.date_picker.date", FakeDate)
    today = date(2025, 2, 10)  # Monday
    selected = apply_preset("next_weekend", base=today, stage="departure")
    assert selected == date(2025, 2, 15)


def test_apply_preset_next_weekend_return(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeDate(date):
        @classmethod
        def today(cls) -> date:
            return date(2025, 2, 10)

    monkeypatch.setattr("bot.keyboards.date_picker.date", FakeDate)
    today = date(2025, 2, 10)
    departure = date(2025, 2, 15)
    selected = apply_preset("next_weekend", base=today, stage="return", departure=departure)
    assert selected == date(2025, 2, 16)


def test_build_date_picker_structure(gettext_stub) -> None:
    context = DatePickerContext(month=first_day_of_month(date(2025, 2, 17)))
    markup = build_date_picker(context, gettext_stub, stage="departure", allow_skip=False)
    # Expect keyboard to contain callbacks for days and control buttons
    callbacks = {button.callback_data for row in markup.inline_keyboard for button in row}
    assert f"{DATE_PREFIX}:day:2025-02-14" in callbacks
    assert f"{DATE_PREFIX}:back" in callbacks
    assert f"{DATE_PREFIX}:cancel" in callbacks


@pytest.fixture
def gettext_stub():
    def _gettext(key: str, **kwargs):
        catalogue = {
            "calendar.month_names": "January,February,March,April,May,June,July,August,September,October,November,December",
            "calendar.weekdays": "Mo Tu We Th Fr Sa Su",
            "calendar.month_label": "{month} {year}",
            "calendar.next_weekend": "Next weekend",
            "calendar.this_month": "This month",
            "calendar.next_month": "Next month",
            "calendar.skip": "Skip",
            "calendar.back": "Back",
            "calendar.cancel": "Cancel",
        }
        text = catalogue.get(key, key)
        return text.format(**kwargs) if kwargs else text

    return _gettext
