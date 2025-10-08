"""Tests for the LLM free-text parser."""

import json
from types import SimpleNamespace

import pytest

from core import llm_parser
from core.settings import get_settings


@pytest.fixture(autouse=True)
def reset_settings_cache(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "dummy")
    monkeypatch.setenv("DB_DSN", "mysql+asyncmy://user:pass@localhost:3306/db")
    monkeypatch.setenv("CURRENCY", "EUR")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _make_response(payload: dict):
    return SimpleNamespace(
        output=[
            {
                "type": "tool_call",
                "tool_call": {
                    "type": "function",
                    "function": {"name": "resolve_search_request", "arguments": json.dumps(payload)},
                },
            }
        ]
    )


def test_parse_free_text_success(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    captured = {}

    class DummyResponses:
        def create(self, **kwargs):
            captured.update(kwargs)
            return _make_response(
                {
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
            )

    class DummyClient:
        responses = DummyResponses()

    monkeypatch.setattr(llm_parser, "OpenAI", lambda api_key=None: DummyClient())

    result = llm_parser.parse_free_text("NYC to London", "en")
    assert result["ok"] is True
    assert result["params"]["origin_iatas"] == ["NYC"]
    assert result["params"]["dest_iata"] == "LON"
    assert captured["model"] == llm_parser.MODEL_NAME


def test_parse_free_text_returns_fallback_on_no_payload(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    class DummyResponses:
        def create(self, **kwargs):
            return SimpleNamespace(output=[])

    class DummyClient:
        responses = DummyResponses()

    monkeypatch.setattr(llm_parser, "OpenAI", lambda api_key=None: DummyClient())

    result = llm_parser.parse_free_text("???", "ru")
    assert result["ok"] is False
    assert "уточните" in result["ask"].lower()


def test_parse_free_text_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    result = llm_parser.parse_free_text("anything", "en")
    assert result["ok"] is False
