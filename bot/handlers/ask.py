"""/ask command handler using free-text LLM parser."""

from __future__ import annotations

import asyncio
from typing import Any, Callable

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.filters.command import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.fsm import AskStates
from bot.keyboards import build_search_confirmation_keyboard
from core.llm_parser import parse_free_text
from core.settings import AppSettings
from db.repositories import SearchRepository, UserRepository


router = Router(name="ask")


async def _parse_user_query(text: str, locale: str) -> dict[str, Any]:
    return await asyncio.to_thread(parse_free_text, text, locale)


async def _handle_parsed_result(
    message: Message,
    state: FSMContext,
    parse_result: dict[str, Any],
    session: AsyncSession,
    translator: Callable[..., str],
    locale: str,
    settings: AppSettings,
) -> None:
    if not parse_result.get("ok"):
        ask_message = parse_result.get("ask") or translator("ask.clarify", locale=locale)
        await state.set_state(AskStates.waiting_clarification)
        await message.answer(ask_message)
        return

    params = parse_result.get("params") or {}
    origin_iatas = params.get("origin_iatas") or []
    dest_iata = params.get("dest_iata")
    if not origin_iatas or not dest_iata:
        await state.set_state(AskStates.waiting_clarification)
        await message.answer(translator("ask.clarify", locale=locale))
        return

    origin = str(origin_iatas[0]).upper()
    destination = str(dest_iata).upper()
    passengers = int(params.get("passengers", 1) or 1)
    currency = str(params.get("currency") or settings.currency)
    date_from = params.get("date_from")
    date_to = params.get("date_to")

    user_repo = UserRepository(session)
    user = await user_repo.get_or_create_by_tg_id(message.from_user.id, language=locale)

    search_repo = SearchRepository(session)
    await search_repo.create_search(
        user_id=user.id,
        origin=origin,
        destination=destination,
        departure_date=date_from,
        return_date=date_to,
        passengers=passengers,
        currency=currency,
    )

    await state.clear()

    local_gettext = lambda key, **kwargs: translator(key, locale=locale, **kwargs)
    confirmation = local_gettext(
        "ask.confirmation",
        origin=origin,
        destination=destination,
        date_from=date_from or "?",
        date_to=date_to or local_gettext("search.return_not_set"),
        passengers=passengers,
        currency=currency,
    )
    await message.answer(confirmation, reply_markup=build_search_confirmation_keyboard(local_gettext))


@router.message(Command("ask"))
async def handle_ask_command(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
    settings: AppSettings,
    session: AsyncSession,
    command: CommandObject | None = None,
) -> None:
    if message.from_user is None:
        return

    await state.set_state(AskStates.waiting_query)

    query = (command.args or "").strip() if command else ""
    if query:
        parse_result = await _parse_user_query(query, locale)
        await _handle_parsed_result(message, state, parse_result, session, translator, locale, settings)
    else:
        await message.answer(translator("ask.prompt", locale=locale))


@router.message(AskStates.waiting_query)
@router.message(AskStates.waiting_clarification)
async def handle_free_text(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
    settings: AppSettings,
    session: AsyncSession,
) -> None:
    if message.from_user is None:
        return

    text = (message.text or "").strip()
    if not text:
        await message.answer(translator("ask.prompt", locale=locale))
        return

    parse_result = await _parse_user_query(text, locale)
    await _handle_parsed_result(message, state, parse_result, session, translator, locale, settings)


@router.callback_query(F.data == "ask:create_alert")
async def handle_create_alert(callback: CallbackQuery, translator: Callable[..., str], locale: str) -> None:
    await callback.answer()
    if callback.message:
        await callback.message.answer(translator("ask.todo_alert", locale=locale))


@router.callback_query(F.data == "ask:search_now")
async def handle_search_now(callback: CallbackQuery, translator: Callable[..., str], locale: str) -> None:
    await callback.answer()
    if callback.message:
        await callback.message.answer(translator("ask.todo_search", locale=locale))
