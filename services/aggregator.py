"""Offer aggregation across multiple providers."""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Iterable, Sequence

from domain import Offer, SearchParams
from services.aviasales_flightdata import AviasalesFlightData
from services.price_cache import PriceCacheService
from services.travelpayouts import TravelPayoutsClient


def _unique_offers(offers: Iterable[Offer]) -> list[Offer]:
    seen: set[tuple[str, str, str, str, str]] = set()
    result: list[Offer] = []
    for offer in sorted(offers, key=lambda item: (item.price, item.departure_at)):
        key = (
            offer.origin.code,
            offer.destination.code,
            offer.departure_at.date().isoformat(),
            str(offer.price),
            offer.deep_link,
        )
        if key in seen:
            continue
        seen.add(key)
        result.append(offer)
    return result[:MAX_RESULTS]


MAX_RESULTS = 30


@dataclass(slots=True)
class OfferAggregator:
    """Aggregate offers from configured providers with cache fallback."""

    travelpayouts: TravelPayoutsClient
    aviasales: AviasalesFlightData
    cache: PriceCacheService
    logger: logging.Logger = logging.getLogger(__name__)

    async def search_offers(self, params: SearchParams) -> list[Offer]:
        """Search offers using primary provider, then window, then fallback."""

        origins = params.origin_iatas if params.origin_iatas else [params.origin]
        combined: list[Offer] = []

        for origin in origins:
            origin_params = replace(params, origin=origin, origin_iatas=[origin])
            origin_offers = await self._search_single_origin(origin_params.origin, origin_params)
            combined.extend(origin_offers)

        if not combined:
            self.logger.info("no offers found across providers for origins %s", origins)
            return []

        aggregated = _unique_offers(combined)
        self.logger.info("aggregated %s offers across %s origin(s)", len(aggregated), len(origins))
        return aggregated

    async def _search_single_origin(self, origin: str, params: SearchParams) -> list[Offer]:
        """Run provider searches for a single origin airport."""

        offers = await self._run_with_cache(f"{origin}:travelpayouts:exact", self.travelpayouts, params)
        if offers:
            self.logger.info("origin %s served by Travelpayouts exact (%s offers)", origin, len(offers))
            return list(offers)

        window_offers = await self._search_travelpayouts_window(origin, params)
        if window_offers:
            self.logger.info("origin %s served by Travelpayouts ±3 day window (%s offers)", origin, len(window_offers))
            return window_offers

        fallback = await self._run_with_cache(f"{origin}:aviasales:exact", self.aviasales, params)
        if fallback:
            self.logger.info("origin %s served by Aviasales fallback (%s offers)", origin, len(fallback))
            return list(fallback)

        self.logger.info("origin %s produced no offers across providers", origin)
        return []

    async def _run_with_cache(
        self,
        provider_key: str,
        provider: TravelPayoutsClient | AviasalesFlightData,
        params: SearchParams,
    ) -> Sequence[Offer]:
        cached = await self.cache.get_cached_offers(params, provider_key)
        if cached:
            self.logger.debug("cache hit for %s", provider_key)
            return cached

        offers = await provider.search_offers(params)
        if offers:
            await self.cache.store_offers(params, provider_key, offers)
        return offers

    async def _search_travelpayouts_window(self, origin: str, params: SearchParams) -> list[Offer]:
        deltas = [offset for offset in range(-3, 4) if offset != 0]
        window_offers: list[Offer] = []

        for delta in deltas:
            candidate = self._shift_params(params, delta)
            if candidate is None:
                continue
            provider_key = f"{origin}:travelpayouts:delta:{delta}"
            offers = await self._run_with_cache(provider_key, self.travelpayouts, candidate)
            window_offers.extend(offers)

        return _unique_offers(window_offers)

    @staticmethod
    def _shift_params(params: SearchParams, delta: int) -> SearchParams | None:
        new_departure = params.departure_date + timedelta(days=delta)
        new_return = params.return_date + timedelta(days=delta) if params.return_date else None
        if new_return and new_return < new_departure:
            new_return = new_departure
        if new_departure.year < 1900:
            return None
        return replace(params, departure_date=new_departure, return_date=new_return)


__all__ = ["OfferAggregator"]
