"""Finite state machine definitions."""

from aiogram.fsm.state import State, StatesGroup


class SearchStates(StatesGroup):
    """States for manual flight search flow."""

    waiting_origin = State()
    waiting_destination = State()
    waiting_departure_date = State()
    waiting_return_date = State()
