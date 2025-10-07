"""/start command handlers."""

from __future__ import annotations

from typing import Callable

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards import build_language_keyboard
from core.i18n import Translator
from db.repositories import UserRepository


router = Router(name="start")

LANGUAGE_CALLBACK_PREFIX = "lang:"


@router.message(CommandStart())
async def handle_start(
    message: Message,
    session: AsyncSession,
    gettext: Callable[..., str],
    translator: Translator,
) -> None:
    """Greet user and ask for language on first run."""

    from_user = message.from_user
    if from_user is None:
        return

    repo = UserRepository(session)
    existing = await repo.get_by_telegram_id(from_user.id)

    if existing is None:
        keyboard = build_language_keyboard().as_markup()
        prompt = translator.gettext("en", "start.choose_language")
        await message.answer(prompt, reply_markup=keyboard)
        return

    greeting = gettext("start.welcome_back", name=from_user.full_name)
    await message.answer(greeting)


@router.callback_query(F.data.startswith(LANGUAGE_CALLBACK_PREFIX))
async def select_language(
    callback: CallbackQuery,
    session: AsyncSession,
    translator: Translator,
) -> None:
    """Persist language selection and confirm to the user."""

    if callback.data is None or callback.from_user is None:
        return

    language = callback.data.split(":", 1)[1]
    repo = UserRepository(session)
    await repo.upsert_language(callback.from_user.id, language)

    confirmation = translator.gettext(language, "start.language_confirmed")
    await callback.answer()
    if callback.message:
        await callback.message.edit_text(confirmation)
