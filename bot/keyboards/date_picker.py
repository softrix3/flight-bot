"""Inline calendar keyboard helpers for the search flow."""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Callable, Iterable

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

DATE_PREFIX = "dp"


@dataclass(slots=True)
class DatePickerContext:
    """Keeps track of the currently displayed month."""

    month: date


@dataclass(slots=True)
class DatePickerAction:
    """Parsed callback data payload."""

    kind: str
    value: str | None = None


def first_day_of_month(anchor: date | None = None) -> date:
    """Return the first day of the month for *anchor* or today."""

    anchor = anchor or date.today()
    return anchor.replace(day=1)


def shift_month(month: date, delta: int) -> date:
    """Advance *month* by *delta* months keeping day at 1."""

    year = month.year + (month.month - 1 + delta) // 12
    new_month = (month.month - 1 + delta) % 12 + 1
    return date(year, new_month, 1)


def parse_callback_data(payload: str) -> DatePickerAction | None:
    """Parse callback payload into an action structure."""

    if not payload or not payload.startswith(f"{DATE_PREFIX}:"):
        return None
    fragments = payload.split(":", 2)
    if len(fragments) == 2:
        return DatePickerAction(kind=fragments[1], value=None)
    return DatePickerAction(kind=fragments[1], value=fragments[2])


def build_date_picker(
    context: DatePickerContext,
    gettext: Callable[[str], str],
    *,
    stage: str,
    allow_skip: bool,
) -> InlineKeyboardMarkup:
    """Construct inline calendar keyboard with presets and actions."""

    builder = InlineKeyboardBuilder()
    month_names = [part.strip() for part in gettext("calendar.month_names").split(",")]
    weekdays = gettext("calendar.weekdays").split()
    current_month = context.month
    month_label = gettext(
        "calendar.month_label",
        month=month_names[current_month.month - 1] if len(month_names) >= current_month.month else current_month.strftime("%B"),
        year=current_month.year,
    )

    prev_month = shift_month(current_month, -1)
    next_month = shift_month(current_month, 1)

    builder.button(text="«", callback_data=f"{DATE_PREFIX}:prev:{prev_month.isoformat()}")
    builder.button(text=month_label, callback_data=f"{DATE_PREFIX}:noop")
    builder.button(text="»", callback_data=f"{DATE_PREFIX}:next:{next_month.isoformat()}")
    builder.adjust(3)

    # Weekday headers
    for weekday in weekdays:
        builder.button(text=weekday, callback_data=f"{DATE_PREFIX}:noop")
    builder.adjust(7)

    cal = calendar.Calendar(firstweekday=0)
    for week in cal.monthdatescalendar(current_month.year, current_month.month):
        for day in week:
            if day.month != current_month.month:
                builder.button(text=" ", callback_data=f"{DATE_PREFIX}:noop")
                continue
            builder.button(text=f"{day.day}", callback_data=f"{DATE_PREFIX}:day:{day.isoformat()}")
        builder.adjust(7)

    # Presets
    builder.button(text=gettext("calendar.next_weekend"), callback_data=f"{DATE_PREFIX}:preset:next_weekend:{stage}")
    builder.button(text=gettext("calendar.this_month"), callback_data=f"{DATE_PREFIX}:preset:this_month:{stage}")
    builder.button(text=gettext("calendar.next_month"), callback_data=f"{DATE_PREFIX}:preset:next_month:{stage}")
    builder.adjust(3)

    # Control buttons
    if allow_skip:
        builder.button(text=gettext("calendar.skip"), callback_data=f"{DATE_PREFIX}:skip")
    builder.button(text=gettext("calendar.back"), callback_data=f"{DATE_PREFIX}:back")
    builder.button(text=gettext("calendar.cancel"), callback_data=f"{DATE_PREFIX}:cancel")
    builder.adjust(2 if not allow_skip else 3)

    return builder.as_markup()


def parse_manual_date(value: str) -> date | None:
    """Parse YYYY-MM-DD value and return a date if valid."""

    try:
        parsed = date.fromisoformat(value.strip())
    except ValueError:
        return None
    return parsed


def next_weekend(anchor: date) -> date:
    """Return the next Saturday after *anchor* (or the anchor if already Saturday)."""

    days_ahead = (5 - anchor.weekday()) % 7
    target = anchor + timedelta(days=days_ahead)
    if target <= anchor:
        target += timedelta(days=7)
    return target


def apply_preset(preset: str, *, base: date, stage: str, departure: date | None = None) -> date | None:
    """Resolve preset to a concrete date."""

    today = max(base, date.today())
    if preset == "next_weekend":
        selected = next_weekend(today)
        if stage == "return":
            candidate = selected + timedelta(days=1)
            if departure and candidate < departure:
                candidate = departure
            return candidate
        return selected

    if preset == "this_month":
        if stage == "return" and departure:
            return max(today, departure)
        return today

    if preset == "next_month":
        first_next = shift_month(first_day_of_month(today), 1)
        if stage == "return" and departure and first_next < departure:
            return departure
        return first_next

    return None


__all__ = [
    "DATE_PREFIX",
    "DatePickerContext",
    "DatePickerAction",
    "apply_preset",
    "build_date_picker",
    "first_day_of_month",
    "next_weekend",
    "parse_callback_data",
    "parse_manual_date",
    "shift_month",
]
