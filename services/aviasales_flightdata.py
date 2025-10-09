"""Aviasales flight data provider implementation."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterable, Sequence

try:  # pragma: no cover
    import aiohttp
except ImportError:  # pragma: no cover
    aiohttp = None  # type: ignore[assignment]

from domain import Airport, Offer, SearchParams


class AviasalesError(RuntimeError):
    """Raised when Aviasales API fails."""


@dataclass(slots=True)
class AviasalesFlightData:
    """Minimal Aviasales flight data API client."""

    api_token: str | None
    base_url: str = "https://api.travelpayouts.com/v1/prices/cheap"
    timeout: float = 8.0
    retries: int = 2
    session: aiohttp.ClientSession | None = None  # type: ignore[name-defined]
    _logger: logging.Logger = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_logger", logging.getLogger(__name__))

    async def search_offers(self, params: SearchParams) -> Sequence[Offer]:
        if not self.api_token or aiohttp is None:
            self._logger.warning("Aviasales client disabled (missing token or aiohttp)")
            return []

        query = self._build_query(params)
        attempt = 0
        last_error: Exception | None = None

        while attempt <= self.retries:
            try:
                payload = await self._perform_request(query)
                return self._map_offers(payload, params)
            except (AviasalesError, asyncio.TimeoutError, aiohttp.ClientError) as exc:  # type: ignore[attr-defined]
                last_error = exc
                attempt += 1
                if attempt > self.retries:
                    break
                await asyncio.sleep(0.5 * attempt)

        if last_error:
            self._logger.warning("Aviasales request failed after retries: %s", last_error)
        return []

    def _build_query(self, params: SearchParams) -> list[tuple[str, str]]:
        query: list[tuple[str, str]] = [
            ("origin", params.origin),
            ("destination", params.destination),
            ("token", self.api_token or ""),
            ("currency", params.currency),
            ("page", "1"),
            ("limit", "30"),
        ]
        return query

    async def _perform_request(self, query: list[tuple[str, str]]) -> dict[str, Any]:
        session = self.session or aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout))  # type: ignore[attr-defined]
        close_session = self.session is None
        try:
            async with session.get(self.base_url, params=query) as response:
                body = await response.json()
                if response.status >= 400:
                    raise AviasalesError(f"Aviasales error {response.status}: {body}")
                return body if isinstance(body, dict) else {"data": body}
        finally:
            if close_session:
                await session.close()

    def _map_offers(self, payload: dict[str, Any], params: SearchParams) -> list[Offer]:
        data = payload.get("data")
        if isinstance(data, dict):
            items: Iterable[Any] = [
                {"key": key, **value} for key, value in data.items() if isinstance(value, dict)
            ]
        elif isinstance(data, list):
            items = data
        else:
            return []

        offers: list[Offer] = []
        for entry in items:
            if not isinstance(entry, dict):
                continue
            mapped = self._map_offer(entry, params)
            if mapped:
                offers.append(mapped)
        offers.sort(key=lambda offer: (offer.price, offer.departure_at))
        return offers

    def _map_offer(self, entry: dict[str, Any], params: SearchParams) -> Offer | None:
        try:
            price = Decimal(str(entry.get("price")))
        except (TypeError, ValueError, ArithmeticError):
            return None

        airline = str(entry.get("airline") or entry.get("carrier") or "-")
        currency = str(entry.get("currency") or params.currency)
        departure_at = self._parse_datetime(entry.get("departure_at")) or datetime.combine(
            params.departure_date, datetime.min.time()
        )
        return_at = self._parse_datetime(entry.get("return_at")) if entry.get("return_at") else None

        legs = self._extract_legs(entry, params)

        offer_id = str(entry.get("id") or f"avs:{params.origin}:{params.destination}:{departure_at.isoformat()}")
        deep_link = self._build_deep_link(entry, params)

        origin_airport = Airport(
            code=params.origin,
            city=str(entry.get("origin_city") or ""),
            country=str(entry.get("origin_country") or ""),
        )
        destination_airport = Airport(
            code=params.destination,
            city=str(entry.get("destination_city") or ""),
            country=str(entry.get("destination_country") or ""),
        )

        return Offer(
            id=offer_id,
            price=price,
            currency=currency,
            airline=airline,
            deep_link=deep_link,
            departure_at=departure_at,
            return_at=return_at,
            origin=origin_airport,
            destination=destination_airport,
            legs=legs,
        )

    @staticmethod
    def _parse_datetime(raw: Any) -> datetime | None:
        if not raw:
            return None
        if isinstance(raw, datetime):
            return raw
        if isinstance(raw, str):
            try:
                return datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    @staticmethod
    def _build_deep_link(entry: dict[str, Any], params: SearchParams) -> str:
        link = entry.get("deep_link") or entry.get("link")
        if isinstance(link, str) and link:
            return link
        base = "https://www.aviasales.com/search"
        parts = [
            f"{params.origin}{params.destination}{params.departure_date.strftime('%d%m')}",
        ]
        if params.return_date:
            parts.append(params.return_date.strftime("%d%m"))
        return f"{base}/{''.join(parts)}"

    @staticmethod
    def _extract_legs(entry: dict[str, Any], params: SearchParams) -> list[dict[str, Any]]:
        segments = entry.get("segments") or []
        legs: list[dict[str, Any]] = []
        if isinstance(segments, list) and segments:
            for seg in segments:
                if not isinstance(seg, dict):
                    continue
                legs.append(
                    {
                        "origin": seg.get("origin", params.origin),
                        "destination": seg.get("destination", params.destination),
                        "departure_at": seg.get("departure_at"),
                        "arrival_at": seg.get("arrival_at"),
                        "stops": str(seg.get("stops", 0)),
                    }
                )
        else:
            legs.append(
                {
                    "origin": params.origin,
                    "destination": params.destination,
                    "departure_at": params.departure_date.isoformat(),
                    "arrival_at": entry.get("arrival_at"),
                    "stops": str(entry.get("stops", 0)),
                }
            )
        return legs


__all__ = ["AviasalesFlightData", "AviasalesError"]
