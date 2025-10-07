"""Routers grouping command handlers."""

from aiogram import Router

from . import help as help_handler
from . import search as search_handler
from . import settings as settings_handler
from . import start as start_handler


router = Router(name="root")
router.include_router(start_handler.router)
router.include_router(help_handler.router)
router.include_router(settings_handler.router)
router.include_router(search_handler.router)

__all__ = ["router"]
