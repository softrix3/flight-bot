"""/search command handler (placeholder)."""

from __future__ import annotations

from typing import Callable

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message


router = Router(name="search")


@router.message(Command("search"))
async def handle_search(message: Message, gettext: Callable[..., str]) -> None:
    """Return a placeholder search response."""

    await message.answer(gettext("search.placeholder"))
