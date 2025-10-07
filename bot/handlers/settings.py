"""/settings command handler."""

from __future__ import annotations

from typing import Callable

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards import build_language_keyboard
from db.repositories import UserRepository


router = Router(name="settings")


@router.message(Command("settings"))
async def handle_settings(
    message: Message,
    session: AsyncSession,
    gettext: Callable[..., str],
    locale: str,
) -> None:
    """Allow user to change preferences."""

    from_user = message.from_user
    if from_user is None:
        return

    repo = UserRepository(session)
    current = await repo.get_by_telegram_id(from_user.id)
    keyboard = build_language_keyboard().as_markup()

    await message.answer(
        gettext("settings.language_prompt", current=(current.language if current else locale)),
        reply_markup=keyboard,
    )
