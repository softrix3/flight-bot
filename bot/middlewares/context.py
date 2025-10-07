"""Common context injection middleware."""

from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from core.settings import AppSettings


class ContextMiddleware(BaseMiddleware):
    """Inject shared context (settings) into handler data."""

    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        data.setdefault("settings", self._settings)
        return await handler(event, data)
