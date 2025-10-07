"""/help command handler."""

from __future__ import annotations

from typing import Callable

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message


router = Router(name="help")


@router.message(Command("help"))
async def handle_help(message: Message, gettext: Callable[..., str]) -> None:
    """Respond with short help text."""

    await message.answer(gettext("help.text"))
