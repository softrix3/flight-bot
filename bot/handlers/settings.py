"""/settings command handler."""

from __future__ import annotations

from typing import Callable

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards import build_language_keyboard
from core.settings import AppSettings
from db.repositories import UserRepository


SUPPORTED_LANGUAGES = {"en", "ru"}
LANGUAGE_CALLBACK_PREFIX = "lang:"

router = Router(name="settings")


@router.message(Command("settings"))
async def handle_settings(
    message: Message,
    session: AsyncSession,
    translator: Callable[..., str],
    locale: str,
) -> None:
    """Allow user to change language preferences."""

    if message.from_user is None:
        return

    prompt = translator("settings.language_prompt", locale=locale)
    await message.answer(prompt, reply_markup=build_language_keyboard())


@router.callback_query(F.data.startswith(LANGUAGE_CALLBACK_PREFIX))
async def select_language(
    callback: CallbackQuery,
    session: AsyncSession,
    translator: Callable[..., str],
    settings: AppSettings,
) -> None:
    """Persist selected language and notify the user."""

    if callback.data is None or callback.from_user is None:
        return

    language = callback.data.split(":", 1)[1]
    if language not in SUPPORTED_LANGUAGES:
        await callback.answer()
        return
    repo = UserRepository(session)
    await repo.set_language(callback.from_user.id, language)

    confirmation = translator(
        "settings.language_saved",
        locale=language,
        language=language.upper(),
    )

    await callback.answer()
    if callback.message:
        await callback.message.edit_text(confirmation)
