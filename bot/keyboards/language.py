"""Language selection keyboard."""

from aiogram.utils.keyboard import InlineKeyboardBuilder


def build_language_keyboard() -> InlineKeyboardBuilder:
    builder = InlineKeyboardBuilder()
    builder.button(text="English", callback_data="lang:en")
    builder.button(text="Русский", callback_data="lang:ru")
    builder.adjust(2)
    return builder
