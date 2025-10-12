"""Common reply and inline keyboards."""

from __future__ import annotations

from typing import Callable, Iterable

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from domain import AirportOption


def _noop(text: str, **kwargs: str) -> str:
    return text.format(**kwargs) if kwargs else text


def build_language_keyboard() -> InlineKeyboardMarkup:
    """Inline keyboard with language choices."""

    builder = InlineKeyboardBuilder()
    builder.button(text="English", callback_data="lang:en")
    builder.button(text="???????", callback_data="lang:ru")
    builder.adjust(2)
    return builder.as_markup()


def build_main_menu_keyboard(gettext: Callable[[str], str]) -> ReplyKeyboardMarkup:
    """Reply keyboard for main menu actions."""

    builder = ReplyKeyboardBuilder()
    builder.button(text=gettext("btn_search"))
    builder.button(text=gettext("btn_update"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=False)


def build_search_confirmation_keyboard(gettext: Callable[[str], str]) -> InlineKeyboardMarkup:
    """Inline keyboard with CTA actions after parsing a search."""

    builder = InlineKeyboardBuilder()
    builder.button(text=gettext("ask.buttons.create_alert"), callback_data="ask:create_alert")
    builder.button(text=gettext("ask.buttons.search_now"), callback_data="ask:search_now")
    builder.adjust(2)
    return builder.as_markup()


def build_location_keyboard(
    options: Iterable[AirportOption],
    gettext: Callable[[str], str] = _noop,
    prefix: str = "",
    *,
    include_back: bool = True,
    include_cancel: bool = True,
) -> InlineKeyboardMarkup:
    """Inline keyboard listing airport suggestions."""

    builder = InlineKeyboardBuilder()
    for option in options:
        label = f"{option.code} | {option.city}, {option.country}"
        builder.button(text=label, callback_data=f"{prefix}:opt:{option.code}")
    builder.adjust(1)

    controls: list[InlineKeyboardButton] = []
    if include_back:
        controls.append(
            InlineKeyboardButton(
                text=gettext("search.back_button"),
                callback_data=f"{prefix}:cmd:back",
            )
        )
    if include_cancel:
        controls.append(
            InlineKeyboardButton(
                text=gettext("search.cancel_button"),
                callback_data="flow:cancel",
            )
        )
    if controls:
        builder.row(*controls)

    return builder.as_markup()


def build_nearby_settings_keyboard(
    include_nearby: bool,
    radius_km: int,
    gettext: Callable[[str], str],
) -> InlineKeyboardMarkup:
    """Inline keyboard for nearby airport preferences."""

    builder = InlineKeyboardBuilder()
    toggle_text = (
        gettext("settings.include_nearby_on")
        if include_nearby
        else gettext("settings.include_nearby_off")
    )
    builder.button(text=toggle_text, callback_data="settings:nearby:toggle")
    builder.adjust(1)

    for km_option in (50, 100, 150, 250):
        mark = "✅" if km_option == radius_km else "❌"
        label = gettext("settings.radius_option", mark=mark, km=km_option)
        builder.button(text=label, callback_data=f"settings:radius:{km_option}")
    builder.adjust(2, 2)

    return builder.as_markup()


def build_nearby_airports_keyboard(
    options: Iterable[object],
    gettext: Callable[[str], str] = _noop,
    callback_prefix: str = "",
    *,
    include_back: bool = True,
    include_cancel: bool = True,
) -> InlineKeyboardMarkup:
    """Inline keyboard for nearby airport suggestions with distance labels."""

    builder = InlineKeyboardBuilder()
    for option in options:
        code = getattr(option, "code", "")
        city = getattr(option, "city", "")
        distance = getattr(option, "distance_km", 0.0)
        distance_int = int(round(float(distance)))
        label = gettext(
            "search.nearby_option",
            code=code,
            city=city,
            distance=distance_int,
        )
        builder.button(text=label, callback_data=f"{callback_prefix}:opt:{code}")
    builder.adjust(1)

    controls: list[InlineKeyboardButton] = []
    if include_back:
        controls.append(
            InlineKeyboardButton(
                text=gettext("search.back_button"),
                callback_data=f"{callback_prefix}:cmd:back",
            )
        )
    if include_cancel:
        controls.append(
            InlineKeyboardButton(
                text=gettext("search.cancel_button"),
                callback_data="flow:cancel",
            )
        )
    if controls:
        builder.row(*controls)

    return builder.as_markup()

