"""Travelpayouts Locations API helper."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

try:  # pragma: no cover - optional dependency guard
    import aiohttp
except ImportError:  # pragma: no cover - fallback when aiohttp missing
    aiohttp = None  # type: ignore[assignment]

    class _ClientError(Exception):
        """Placeholder error used when aiohttp is absent."""

else:  # pragma: no cover
    _ClientError = aiohttp.ClientError  # type: ignore[attr-defined]

from domain import AirportOption


class TravelPayoutsLocationsError(RuntimeError):
    """Base exception for Travelpayouts autocomplete failures."""


@dataclass(slots=True)
class TravelPayoutsLocationsClient:
    """Minimal async client for Travelpayouts autocomplete endpoint."""

    api_token: str | None = None
    marker: str | None = None
    base_url: str = "https://autocomplete.travelpayouts.com/places2"
    timeout: float = 4.0

    async def autocomplete(
        self,
        term: str,
        *,
        locale: str = "en",
        limit: int = 5,
        types: Iterable[str] = ("city", "airport"),
    ) -> list[AirportOption]:
        if not term:
            return []

        if aiohttp is None:  # pragma: no cover - requires aiohttp installation
            raise TravelPayoutsLocationsError("aiohttp is required for Travelpayouts autocomplete")

        params: list[tuple[str, str]] = [
            ("term", term),
            ("locale", locale),
            ("limit", str(limit)),
        ]
        for type_name in types:
            params.append(("types[]", type_name))
        if self.marker:
            params.append(("marker", self.marker))
        if self.api_token:
            params.append(("token", self.api_token))

        try:
            async with aiohttp.ClientSession(
                raise_for_status=False,
                timeout=aiohttp.ClientTimeout(total=self.timeout),
            ) as session:
                async with session.get(self.base_url, params=params) as response:
                    body = await response.text()
                    if response.status >= 400:
                        raise TravelPayoutsLocationsError(
                            f"Travelpayouts responded with status {response.status}: {body[:120]}"
                        )
                    payload = self._decode_payload(body)
        except asyncio.TimeoutError as exc:
            raise TravelPayoutsLocationsError("Travelpayouts autocomplete request timed out") from exc
        except _ClientError as exc:  # type: ignore[arg-type]
            raise TravelPayoutsLocationsError(f"Travelpayouts request failed: {exc}") from exc

        options: list[AirportOption] = []
        for entry in payload:
            option = self._entry_to_option(entry)
            if option:
                options.append(option)
        return options

    @staticmethod
    def _decode_payload(raw: str) -> Sequence[dict[str, Any]]:
        try:
            decoded = json.loads(raw)
        except json.JSONDecodeError as exc:  # pragma: no cover - defensive
            raise TravelPayoutsLocationsError("Failed to decode Travelpayouts response") from exc

        if isinstance(decoded, dict):
            data = decoded.get("data")
            if isinstance(data, list):
                return data  # pragma: no cover - alternative schema
            return [decoded]

        if not isinstance(decoded, list):
            return []

        return [entry for entry in decoded if isinstance(entry, dict)]

    @staticmethod
    def _entry_to_option(entry: dict[str, Any]) -> AirportOption | None:
        code = TravelPayoutsLocationsClient._extract_iata(entry)
        if not code:
            return None

        city = TravelPayoutsLocationsClient._first_non_empty(
            entry.get("city_name"),
            entry.get("city"),  # pragma: no cover - alternate key
            entry.get("name"),
        )
        country = TravelPayoutsLocationsClient._first_non_empty(
            entry.get("country_name"),
            entry.get("country"),
        )
        name = TravelPayoutsLocationsClient._first_non_empty(
            entry.get("name"),
            entry.get("full_name"),
            city,
        )

        score_raw = entry.get("weight") or entry.get("score") or entry.get("rating")
        try:
            weight = float(score_raw) if score_raw is not None else 0.0
        except (TypeError, ValueError):
            weight = 0.0

        score = 40.0 + min(max(weight, 0.0), 100.0)

        return AirportOption(
            code=code.upper(),
            city=str(city or "").strip(),
            country=str(country or "").strip(),
            name=str(name or "").strip() or code.upper(),
            score=score,
        )

    @staticmethod
    def _extract_iata(entry: dict[str, Any]) -> str | None:
        for key in ("code", "iata", "iata_code", "city_code"):
            value = entry.get(key)
            if isinstance(value, str) and len(value) in {3, 4}:
                return value
        return None

    @staticmethod
    def _first_non_empty(*values: Any) -> str | None:
        for value in values:
            if isinstance(value, str) and value.strip():
                return value
        return None


__all__ = ["TravelPayoutsLocationsClient", "TravelPayoutsLocationsError"]
