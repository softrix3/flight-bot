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
