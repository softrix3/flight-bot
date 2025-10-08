"""/search command handler with placeholder FSM."""

from __future__ import annotations

from typing import Callable

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.fsm import SearchStates


router = Router(name="search")


@router.message(Command("search"))
async def start_search(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    """Kick off search conversation."""

    local_gettext = lambda key, **kwargs: translator(key, locale=locale, **kwargs)
    await state.clear()
    await state.set_state(SearchStates.waiting_origin)
    await message.answer(local_gettext("search.ask_origin"))


@router.message(SearchStates.waiting_origin)
async def capture_origin(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    origin = (message.text or "").strip()
    if not origin:
        await message.answer(translator("search.ask_origin", locale=locale))
        return

    await state.update_data(origin=origin)
    await state.set_state(SearchStates.waiting_destination)
    await message.answer(translator("search.ask_destination", locale=locale))


@router.message(SearchStates.waiting_destination)
async def capture_destination(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    destination = (message.text or "").strip()
    if not destination:
        await message.answer(translator("search.ask_destination", locale=locale))
        return

    await state.update_data(destination=destination)
    await state.set_state(SearchStates.waiting_departure_date)
    await message.answer(translator("search.ask_departure", locale=locale))


@router.message(SearchStates.waiting_departure_date)
async def capture_departure(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    departure_date = (message.text or "").strip()
    if not departure_date:
        await message.answer(translator("search.ask_departure", locale=locale))
        return

    await state.update_data(departure_date=departure_date)
    await state.set_state(SearchStates.waiting_return_date)
    await message.answer(translator("search.ask_return", locale=locale))


@router.message(SearchStates.waiting_return_date)
async def capture_return(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    return_date_raw = (message.text or "").strip()
    return_date = None if return_date_raw.lower() in {"", "skip"} else return_date_raw

    data = await state.get_data()
    await state.clear()

    local_gettext = lambda key, **kwargs: translator(key, locale=locale, **kwargs)

    summary = local_gettext(
        "search.summary",
        origin=data.get("origin", "-"),
        destination=data.get("destination", "-"),
        departure=data.get("departure_date", "-"),
        return_date=return_date or local_gettext("search.return_not_set"),
    )

    await message.answer(summary)
