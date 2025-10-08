"""Common reply and inline keyboards."""

from __future__ import annotations

from typing import Callable

from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder


def build_language_keyboard() -> InlineKeyboardMarkup:
    """Inline keyboard with language choices."""

    builder = InlineKeyboardBuilder()
    builder.button(text="English", callback_data="lang:en")
    builder.button(text="Русский", callback_data="lang:ru")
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
