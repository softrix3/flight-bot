"""Tests for the /ask handler flow."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from bot.fsm import AskStates
from bot.handlers import ask as ask_handler


class DummyMessage:
    def __init__(self, text: str):
        self.text = text
        self.from_user = SimpleNamespace(id=42, full_name="Test User")
        self.responses: list[dict] = []

    async def answer(self, text: str, **kwargs):
        self.responses.append({"text": text, "kwargs": kwargs})


class DummyState:
    def __init__(self):
        self.state = None

    async def set_state(self, value):
        self.state = value

    async def clear(self):
        self.state = None

    async def update_data(self, **kwargs):
        pass


class StubUserRepository:
    def __init__(self, session):
        self.session = session

    async def get_or_create_by_tg_id(self, telegram_id: int, language: str):
        return SimpleNamespace(id=99, language=language)


class StubSearchRepository:
    def __init__(self, session):
        self.session = session
        self.records: list[dict] = []

    async def create_search(self, **kwargs):
        self.records.append(kwargs)


def _translator_factory():
    messages = {
        "ask.prompt": "Describe trip",
        "ask.clarify": "Need more details",
        "ask.confirmation": "Trip {origin} to {destination}",
        "ask.todo_alert": "Alert todo",
        "ask.todo_search": "Search todo",
        "ask.buttons.create_alert": "Alert",
        "ask.buttons.search_now": "Search",
        "search.return_not_set": "no return",
    }

    def translate(key: str, *, locale: str | None = None, **kwargs):
        template = messages[key]
        return template.format(**kwargs)

    return translate


@pytest.mark.asyncio
async def test_ask_command_success(monkeypatch):
    translator = _translator_factory()
    state = DummyState()
    message = DummyMessage("/ask")
    settings = SimpleNamespace(locale_default="en", currency="EUR")
    session = object()

    parse_calls = []

    async def fake_parse(text: str, locale: str):
        parse_calls.append((text, locale))
        return {
            "ok": True,
            "params": {
                "origin_iatas": ["NYC"],
                "dest_iata": "LON",
                "date_from": "2025-05-01",
                "date_to": None,
                "passengers": 2,
                "currency": "USD",
            },
        }

    monkeypatch.setattr(ask_handler, "_parse_user_query", fake_parse)
    monkeypatch.setattr(ask_handler, "UserRepository", StubUserRepository)
    fake_search_repo = StubSearchRepository(session)
    monkeypatch.setattr(ask_handler, "SearchRepository", lambda session: fake_search_repo)

    command = SimpleNamespace(args="NYC to London")

    await ask_handler.handle_ask_command(
        message=message,
        state=state,
        translator=translator,
        locale="en",
        settings=settings,
        session=session,
        command=command,
    )

    assert parse_calls == [("NYC to London", "en")]
    assert state.state is None
    assert fake_search_repo.records[0]["origin"] == "NYC"
    assert message.responses[-1]["kwargs"]["reply_markup"] is not None


@pytest.mark.asyncio
async def test_ask_clarification(monkeypatch):
    translator = _translator_factory()
    state = DummyState()
    message = DummyMessage("Need help")
    settings = SimpleNamespace(locale_default="en", currency="EUR")
    session = object()

    async def fake_parse(text: str, locale: str):
        return {"ok": False, "ask": "Please clarify"}

    monkeypatch.setattr(ask_handler, "_parse_user_query", fake_parse)
    monkeypatch.setattr(ask_handler, "UserRepository", StubUserRepository)
    monkeypatch.setattr(ask_handler, "SearchRepository", lambda session: StubSearchRepository(session))

    await ask_handler.handle_free_text(
        message=message,
        state=state,
        translator=translator,
        locale="en",
        settings=settings,
        session=session,
    )

    assert state.state == AskStates.waiting_clarification
    assert message.responses[-1]["text"] == "Please clarify"
