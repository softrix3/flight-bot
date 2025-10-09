"""Travelpayouts API client with response mapping."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterable, Sequence

try:  # pragma: no cover - optional dependency guard
    import aiohttp
except ImportError:  # pragma: no cover
    aiohttp = None  # type: ignore[assignment]

from domain import Airport, Offer, SearchParams


class TravelPayoutsError(RuntimeError):
    """Raised when Travelpayouts API responds with an error."""


@dataclass(slots=True)
class TravelPayoutsClient:
    """Minimal Travelpayouts partner API client."""

    api_token: str | None
    marker: str | None = None
    base_url: str = "https://api.travelpayouts.com/v2/prices/latest"
    timeout: float = 8.0
    retries: int = 2
    session: aiohttp.ClientSession | None = None  # type: ignore[name-defined]
    _logger: logging.Logger = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_logger", logging.getLogger(__name__))

    async def search_offers(self, params: SearchParams) -> Sequence[Offer]:
        """Search for offers using Travelpayouts."""

        if not self.api_token or aiohttp is None:
            self._logger.warning("Travelpayouts client disabled (missing token or aiohttp)")
            return []

        query = self._build_query(params)
        attempt = 0
        last_error: Exception | None = None

        while attempt <= self.retries:
            try:
                payload = await self._perform_request(query)
                return self._map_offers(payload, params)
            except (TravelPayoutsError, asyncio.TimeoutError, aiohttp.ClientError) as exc:  # type: ignore[attr-defined]
                last_error = exc
                attempt += 1
                if attempt > self.retries:
                    break
                await asyncio.sleep(0.5 * attempt)

        if last_error:
            self._logger.warning("Travelpayouts request failed after retries: %s", last_error)
        return []

    def _build_query(self, params: SearchParams) -> list[tuple[str, str]]:
        query: list[tuple[str, str]] = [
            ("origin", params.origin),
            ("destination", params.destination),
            ("depart_date", params.departure_date.isoformat()),
            ("one_way", "false" if params.return_date else "true"),
            ("direct", "false"),
        ]
        if params.return_date:
            query.append(("return_date", params.return_date.isoformat()))
        if self.marker:
            query.append(("marker", self.marker))
        query.append(("token", self.api_token or ""))
        return query

    async def _perform_request(self, query: list[tuple[str, str]]) -> dict[str, Any]:
        session = self.session or aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout))  # type: ignore[attr-defined]
        close_session = self.session is None
        try:
            async with session.get(self.base_url, params=query) as response:
                body = await response.json()
                if response.status >= 400:
                    raise TravelPayoutsError(f"Travelpayouts error {response.status}: {body}")
                return body if isinstance(body, dict) else {"data": body}
        finally:
            if close_session:
                await session.close()

    def _map_offers(self, payload: dict[str, Any], params: SearchParams) -> list[Offer]:
        items = payload.get("data")
        if not isinstance(items, Iterable):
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

        currency = str(entry.get("currency") or params.currency or "USD")
        airline = str(entry.get("airline") or entry.get("carrier") or "-")
        deep_link = self._build_deep_link(entry, params)
        departure_at = self._parse_datetime(entry.get("departure_at")) or datetime.combine(
            params.departure_date, datetime.min.time()
        )
        return_at = self._parse_datetime(entry.get("return_at")) if entry.get("return_at") else None

        legs = self._extract_legs(entry)
        if not legs:
            legs = [
                {
                    "origin": params.origin,
                    "destination": params.destination,
                    "departure_at": departure_at.isoformat(),
                    "arrival_at": return_at.isoformat() if return_at else "",
                    "stops": str(entry.get("stops", 0)),
                }
            ]

        offer_id = str(entry.get("id") or f"tp:{params.origin}:{params.destination}:{departure_at.isoformat()}")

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

    def _build_deep_link(self, entry: dict[str, Any], params: SearchParams) -> str:
        link = entry.get("deep_link") or entry.get("link")
        if isinstance(link, str) and link:
            return link

        base = "https://www.travelpayouts.com/flights"
        components = [
            f"from={params.origin}",
            f"to={params.destination}",
            f"at={params.departure_date.isoformat()}",
        ]
        if params.return_date:
            components.append(f"return_at={params.return_date.isoformat()}")
        if self.marker:
            components.append(f"marker={self.marker}")
        return f"{base}?{'&'.join(components)}"

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if not value:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    @staticmethod
    def _extract_legs(entry: dict[str, Any]) -> list[dict[str, Any]]:
        legs: list[dict[str, Any]] = []
        for key in ("legs", "segments", "outbound_segments", "return_segments"):
            raw = entry.get(key)
            if isinstance(raw, list):
                for item in raw:
                    if not isinstance(item, dict):
                        continue
                    legs.append(
                        {
                            "origin": item.get("origin"),
                            "destination": item.get("destination"),
                            "departure_at": item.get("departure_at"),
                            "arrival_at": item.get("arrival_at"),
                            "stops": str(item.get("stops", item.get("stopovers", 0))),
                        }
                    )
        return legs


__all__ = ["TravelPayoutsClient", "TravelPayoutsError"]
