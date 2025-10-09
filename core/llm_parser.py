"""Free-text parsing utilities backed by OpenAI Responses API."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict

from openai import OpenAI

from core.settings import get_settings


LOGGER = logging.getLogger(__name__)

MODEL_NAME = "gpt-4.1-mini"
FUNCTION_NAME = "resolve_search_request"

FALLBACK_PROMPTS = {
    "en": "I did not understand that request. Could you clarify origin, destination, and travel dates?",
    "ru": "Не удалось разобрать запрос. Пожалуйста, уточните город вылета, назначения и даты поездки.",
}

TOOL_SCHEMA: Dict[str, Any] = {
    "type": "function",
    "function": {
        "name": FUNCTION_NAME,
        "description": "Return normalized flight search parameters or request clarification.",
        "parameters": {
            "type": "object",
            "properties": {
                "ok": {"type": "boolean"},
                "params": {
                    "type": "object",
                    "properties": {
                        "origin_iatas": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                        "dest_iata": {"type": "string"},
                        "date_from": {"type": ["string", "null"], "description": "ISO 8601 date"},
                        "date_to": {"type": ["string", "null"], "description": "ISO 8601 date"},
                        "passengers": {"type": "integer", "minimum": 1, "default": 1},
                        "max_stops": {"type": ["integer", "null"], "minimum": 0},
                        "currency": {"type": "string"},
                        "expand_nearby": {"type": "boolean", "default": False},
                    },
                    "required": ["origin_iatas", "dest_iata"],
                },
                "ask": {"type": "string"},
            },
            "required": ["ok"],
        },
    },
}


def _build_client() -> OpenAI | None:
    settings = get_settings()
    if not settings.openai_api_key:
        LOGGER.warning("OPENAI_API_KEY is not configured; free-text parsing disabled")
        return None
    return OpenAI(api_key=settings.openai_api_key)


def _fallback(locale: str) -> Dict[str, Any]:
    message = FALLBACK_PROMPTS.get(locale, FALLBACK_PROMPTS["en"])
    return {"ok": False, "ask": message}


def _prepare_instructions(user_locale: str, currency: str) -> list[dict[str, Any]]:
    instructions = (
        "You normalize travel queries into structured data. "
        "Return concise IATA codes (uppercase). origin_iatas is an array and may include multiple airports. "
        "If the user mentions nearby airports or similar wording, set expand_nearby to true. "
        "If information is missing, ask a short question in the user's language. "
        f"Default currency is {currency}. Respond using tool {FUNCTION_NAME}."
    )
    return [
        {"role": "system", "content": instructions},
        {
            "role": "system",
            "content": f"User locale: {user_locale}. Provide clarification prompts in this language.",
        },
    ]


def parse_free_text(text: str, user_locale: str) -> dict[str, Any]:
    """Parse arbitrary text into structured flight search parameters.

    Returns a dict with either ``{"ok": True, "params": {...}}`` or ``{"ok": False, "ask": "..."}``.
    """

    client = _build_client()
    if client is None:
        return _fallback(user_locale)

    settings = get_settings()
    currency = settings.currency

    messages = _prepare_instructions(user_locale, currency)
    messages.append({"role": "user", "content": text})

    try:
        response = client.responses.create(
            model=MODEL_NAME,
            input=messages,
            tools=[TOOL_SCHEMA],
            tool_choice={"type": "function", "function": {"name": FUNCTION_NAME}},
        )
    except Exception as exc:  # pragma: no cover - network errors
        LOGGER.exception("Failed to call OpenAI Responses API: %s", exc)
        return _fallback(user_locale)

    tool_payload = _extract_tool_payload(response)
    if tool_payload is None:
        LOGGER.warning("OpenAI response missing tool payload: %s", response)
        return _fallback(user_locale)

    ok = bool(tool_payload.get("ok"))
    if not ok:
        ask_message = tool_payload.get("ask") or FALLBACK_PROMPTS.get(user_locale, FALLBACK_PROMPTS["en"])
        return {"ok": False, "ask": ask_message}

    params = tool_payload.get("params") or {}
    params.setdefault("currency", currency)
    params.setdefault("passengers", 1)
    params.setdefault("max_stops", None)
    origin_iatas = params.get("origin_iatas") or []
    if isinstance(origin_iatas, str):
        origin_iatas = [origin_iatas]
    elif not isinstance(origin_iatas, list):
        origin_iatas = list(origin_iatas)
    params["origin_iatas"] = [str(code).upper() for code in origin_iatas if code]
    params["expand_nearby"] = bool(params.get("expand_nearby"))

    text_lower = text.lower()
    if any(keyword in text_lower for keyword in ("nearby", "closest", "around", "neighboring")):
        params["expand_nearby"] = True

    return {"ok": True, "params": params}


def _extract_tool_payload(response: Any) -> dict[str, Any] | None:
    outputs = getattr(response, "output", None)
    if outputs is None and isinstance(response, dict):
        outputs = response.get("output")

    if not outputs:
        return None

    for item in outputs:
        item_type = getattr(item, "type", None) or item.get("type") if isinstance(item, dict) else None
        if item_type != "tool_call":
            continue
        tool_call = getattr(item, "tool_call", None)
        if tool_call is None and isinstance(item, dict):
            tool_call = item.get("tool_call")
        if tool_call is None:
            continue
        fn_call = getattr(tool_call, "function", None)
        if fn_call is None and isinstance(tool_call, dict):
            fn_call = tool_call.get("function")
        if fn_call is None:
            continue
        args = getattr(fn_call, "arguments", None)
        if args is None and isinstance(fn_call, dict):
            args = fn_call.get("arguments")
        if args is None:
            continue
        try:
            return json.loads(args)
        except (TypeError, json.JSONDecodeError):
            LOGGER.exception("Failed to decode tool arguments: %s", args)
            return None

    return None
