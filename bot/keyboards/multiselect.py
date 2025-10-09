"""Inline keyboard helpers for multi-select airport choices."""

from __future__ import annotations

from typing import Iterable, Sequence

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from domain import AirportOption

MULTISELECT_PREFIX = "ms"


def _format_option(option: AirportOption, selected: bool) -> str:
    mark = "✅" if selected else "❌"
    city_part = f"{option.city}, {option.country}" if option.country else option.city
    return f"{mark} {option.code} — {city_part}"


def build_multiselect_keyboard(
    options: Iterable[AirportOption],
    selected_codes: Sequence[str],
    *,
    callback_prefix: str,
    gettext,
    radius_km: int,
    include_nearby_button: bool = True,
) -> InlineKeyboardMarkup:
    """Build a multiselect keyboard with toggle buttons and action footer."""

    selected_set = {code.upper() for code in selected_codes}
    builder = InlineKeyboardBuilder()

    for option in options:
        is_selected = option.code.upper() in selected_set
        builder.button(
            text=_format_option(option, is_selected),
            callback_data=f"{callback_prefix}:toggle:{option.code.upper()}",
        )
    if options:
        builder.adjust(1)

    footer_buttons: list[InlineKeyboardButton] = [
        InlineKeyboardButton(text=gettext("search.multiselect.save_continue"), callback_data=f"{callback_prefix}:save"),
    ]
    if include_nearby_button:
        footer_buttons.append(
            InlineKeyboardButton(
                text=gettext("search.multiselect.nearby", km=radius_km),
                callback_data=f"{callback_prefix}:nearby:{radius_km}",
            )
        )
    footer_buttons.append(
        InlineKeyboardButton(text=gettext("search.multiselect.clear"), callback_data=f"{callback_prefix}:clear")
    )
    footer_buttons.append(
        InlineKeyboardButton(text=gettext("search.multiselect.cancel"), callback_data=f"{callback_prefix}:cancel")
    )

    builder.row(*footer_buttons)
    return builder.as_markup()
