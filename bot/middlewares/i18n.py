"""i18n middleware that loads user language from storage."""

from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession

from core.i18n import Translator
from db.repositories import UserRepository


class I18nMiddleware(BaseMiddleware):
    """Inject gettext helper into handler data."""

    def __init__(self, translator: Translator, default_locale: str = "en") -> None:
        self._translator = translator
        self._default_locale = default_locale

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        locale = self._default_locale
        session: AsyncSession | None = data.get("session")
        from_user = getattr(event, "from_user", None)

        if from_user and session is not None:
            repo = UserRepository(session)
            user = await repo.get_by_telegram_id(from_user.id)
            if user and user.language:
                locale = user.language

        data["locale"] = locale
        data["gettext"] = lambda key, **kwargs: self._translator.gettext(locale, key, **kwargs)
        data["translator"] = self._translator
        return await handler(event, data)
