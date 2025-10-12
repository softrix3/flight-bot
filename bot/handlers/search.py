"""/search command handler with location autocomplete."""

from __future__ import annotations

from typing import Callable, Mapping

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.fsm import SearchStates
from bot.keyboards import build_location_keyboard, build_nearby_airports_keyboard
from domain import AirportOption
from core.settings import AppSettings
from services.geoindex import resolve_place_enriched, nearest_airports_for_city
from services.travelpayouts_locations import TravelPayoutsLocationsClient


router = Router(name="search")


def _localize(translator: Callable[..., str], locale: str) -> Callable[[str], str]:
    return lambda key, **kwargs: translator(key, locale=locale, **kwargs)


def _option_to_payload(option: AirportOption) -> dict[str, object]:
    return {
        "code": option.code,
        "city": option.city,
        "country": option.country,
        "name": option.name,
        "score": option.score,
    }


def _format_selection(option_payload: Mapping[str, object]) -> str:
    code = str(option_payload.get("code", "")).upper()
    name_or_city = str(option_payload.get("name") or option_payload.get("city") or "").strip()
    country = str(option_payload.get("country") or "").strip()

    parts = [code] if code else []
    if name_or_city:
        parts.append(f"- {name_or_city}")

    label = " ".join(parts) if parts else name_or_city
    if country:
        label = f"{label} ({country})"
    return label or code


def _city_prompt(local_gettext: Callable[[str], str], base_key: str) -> str:
    examples = local_gettext("search.examples")
    lines = [
        local_gettext(base_key),
        local_gettext("search.enter_city", examples=examples),
    ]
    return "\n".join(line for line in lines if line)


async def _handle_empty_query(message: Message, local_gettext: Callable[[str], str]) -> None:
    examples = local_gettext("search.examples")
    text = local_gettext("search.enter_city", examples=examples)
    await message.answer(text)


def _build_keyboard(options: list[AirportOption], prefix: str, gettext: Callable[[str], str]):
    return build_location_keyboard(options, gettext=gettext, prefix=prefix)


def _build_locations_client(settings: AppSettings) -> TravelPayoutsLocationsClient | None:
    if not settings.tp_api_token and not settings.tp_marker:
        return None
    return TravelPayoutsLocationsClient(
        api_token=settings.tp_api_token,
        marker=settings.tp_marker,
    )


async def _resolve_options(
    query: str,
    locale: str,
    settings: AppSettings,
) -> list[AirportOption]:
    client = _build_locations_client(settings)
    return await resolve_place_enriched(
        query,
        locale,
        client=client,
        use_remote=client is not None,
    )


@router.message(Command("search"))
async def start_search(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
    settings: AppSettings,
) -> None:
    """Kick off search conversation."""

    del settings  # settings reserved for future use (e.g., default locales)

    local_gettext = _localize(translator, locale)
    await state.clear()
    await state.set_state(SearchStates.waiting_origin)
    await message.answer(_city_prompt(local_gettext, "search.ask_origin"))


@router.message(SearchStates.waiting_origin)
async def capture_origin(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
    settings: AppSettings,
) -> None:
    local_gettext = _localize(translator, locale)
    query = (message.text or "").strip()

    if not query:
        await _handle_empty_query(message, local_gettext)
        return

    options = await _resolve_options(query, locale, settings)
    if not options:
        examples = local_gettext("search.examples")
        await message.answer(local_gettext("search.not_found", query=query, examples=examples))
        return

    await state.update_data(
        origin_options={option.code: _option_to_payload(option) for option in options},
    )
    keyboard = _build_keyboard(options, "search:origin", local_gettext)
    await message.answer(local_gettext("search.choose_from_list"), reply_markup=keyboard)


@router.callback_query(SearchStates.waiting_origin, F.data.startswith("search:origin:"))
async def choose_origin(
    callback: CallbackQuery,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    local_gettext = _localize(translator, locale)
    selected_code = (callback.data or "").split(":")[-1].upper()

    state_data = await state.get_data()
    options = state_data.get("origin_options") or {}
    option_payload = options.get(selected_code)

    if not option_payload:
        await callback.answer(local_gettext("search.choose_from_list"), show_alert=True)
        return

    label = _format_selection(option_payload)
    await state.update_data(
        origin=label,
        origin_airport=option_payload,
        origin_options={},
    )
    await state.set_state(SearchStates.waiting_destination)

    await callback.answer(label)
    if callback.message:
        await callback.message.edit_reply_markup()
        await callback.message.answer(_city_prompt(local_gettext, "search.ask_destination"))


@router.message(SearchStates.waiting_destination)
async def capture_destination(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
    settings: AppSettings,
) -> None:
    local_gettext = _localize(translator, locale)
    query = (message.text or "").strip()

    if not query:
        await _handle_empty_query(message, local_gettext)
        return

    options = await _resolve_options(query, locale, settings)
    if not options:
        examples = local_gettext("search.examples")
        await message.answer(local_gettext("search.not_found", query=query, examples=examples))
        return

    await state.update_data(
        destination_options={option.code: _option_to_payload(option) for option in options},
    )
    keyboard = _build_keyboard(options, "search:destination", local_gettext)
    await message.answer(local_gettext("search.choose_from_list"), reply_markup=keyboard)


@router.callback_query(SearchStates.waiting_destination, F.data.startswith("search:destination:"))
async def choose_destination(
    callback: CallbackQuery,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    local_gettext = _localize(translator, locale)
    selected_code = (callback.data or "").split(":")[-1].upper()

    state_data = await state.get_data()
    options = state_data.get("destination_options") or {}
    option_payload = options.get(selected_code)

    if not option_payload:
        await callback.answer(local_gettext("search.choose_from_list"), show_alert=True)
        return

    label = _format_selection(option_payload)
    await state.update_data(
        destination=label,
        destination_airport=option_payload,
        destination_options={},
    )
    await state.set_state(SearchStates.waiting_departure_date)

    await callback.answer(label)
    if callback.message:
        await callback.message.edit_reply_markup()
        await callback.message.answer(local_gettext("search.ask_departure"))


@router.message(SearchStates.waiting_departure_date)
async def capture_departure(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    local_gettext = _localize(translator, locale)
    departure_date = (message.text or "").strip()
    if not departure_date:
        await message.answer(local_gettext("search.ask_departure"))
        return

    await state.update_data(departure_date=departure_date)
    await state.set_state(SearchStates.waiting_return_date)
    await message.answer(local_gettext("search.ask_return"))


@router.message(SearchStates.waiting_return_date)
async def capture_return(
    message: Message,
    state: FSMContext,
    translator: Callable[..., str],
    locale: str,
) -> None:
    local_gettext = _localize(translator, locale)
    return_date_raw = (message.text or "").strip()
    return_date = None if return_date_raw.lower() in {"", "skip"} else return_date_raw

    data = await state.get_data()
    await state.clear()

    summary = local_gettext(
        "search.summary",
        origin=data.get("origin", "-"),
        destination=data.get("destination", "-"),
        departure=data.get("departure_date", "-"),
        return_date=return_date or local_gettext("search.return_not_set"),
    )

    await message.answer(summary)






