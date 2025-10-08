"""/start command handler."""

from __future__ import annotations

from typing import Callable

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards import build_main_menu_keyboard
from core.settings import AppSettings
from db.repositories import UserRepository


SUPPORTED_LANGUAGES = {"en", "ru"}

router = Router(name="start")


@router.message(CommandStart())
async def handle_start(
    message: Message,
    session: AsyncSession,
    translator: Callable[..., str],
    settings: AppSettings,
) -> None:
    """Greet user, persist profile, and show main menu."""

    from_user = message.from_user
    if from_user is None:
        return

    preferred_language = (from_user.language_code or "").split("-")[0].lower()
    if preferred_language not in SUPPORTED_LANGUAGES:
        preferred_language = settings.locale_default

    repo = UserRepository(session)
    user = await repo.get_or_create_by_tg_id(from_user.id, language=preferred_language)
    locale = user.language or settings.locale_default

    local_gettext = lambda key, **kwargs: translator(key, locale=locale, **kwargs)
    welcome = local_gettext("start_welcome", name=from_user.full_name)
    commands = local_gettext("cmd_list")
    keyboard = build_main_menu_keyboard(local_gettext)

    await message.answer(f"{welcome}\n\n{commands}", reply_markup=keyboard)
