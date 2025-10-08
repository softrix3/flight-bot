"""Router assembly helpers."""

from aiogram import Router

from bot.handlers import ask as ask_handlers
from bot.handlers import help as help_handlers
from bot.handlers import search as search_handlers
from bot.handlers import settings as settings_handlers
from bot.handlers import start as start_handlers


def build_routers() -> Router:
    """Create root router and include sub-routers."""

    root = Router(name="root")
    root.include_router(start_handlers.router)
    root.include_router(ask_handlers.router)
    root.include_router(help_handlers.router)
    root.include_router(settings_handlers.router)
    root.include_router(search_handlers.router)
    return root


__all__ = ["build_routers"]
