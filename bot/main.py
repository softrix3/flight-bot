"""Application bootstrap for the Telegram bot."""

from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.routers import build_routers
from bot.middlewares import ContextMiddleware, DbSessionMiddleware, I18nMiddleware
from core.i18n import build_translator
from core.logger import configure_logging
from core.settings import AppSettings, get_settings
from db.session import get_session_factory


async def create_application(settings: AppSettings) -> tuple[Bot, Dispatcher]:
    """Create bot and dispatcher instances with middlewares."""

    configure_logging()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    storage = MemoryStorage()
    dispatcher = Dispatcher(storage=storage)

    session_factory = get_session_factory(settings)
    translate = build_translator(settings.locales_path, settings.locale_default)

    dispatcher.update.middleware(ContextMiddleware(settings))
    dispatcher.update.middleware(DbSessionMiddleware(session_factory))
    dispatcher.update.middleware(I18nMiddleware(translate, settings.locale_default))

    dispatcher.include_router(build_routers())
    return bot, dispatcher


async def main() -> None:
    """Entry point for running with `python -m bot.main`."""

    settings = get_settings()
    bot, dispatcher = await create_application(settings)
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
