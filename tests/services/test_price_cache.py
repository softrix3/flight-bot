"""Tests for the in-memory price cache."""

from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from domain import Airport, Offer, SearchParams
from services.price_cache import PriceCacheService


def _params() -> SearchParams:
    return SearchParams(
        origin="RIX",
        destination="LCA",
        departure_date=date(2025, 2, 10),
        return_date=None,
        passengers=1,
        currency="EUR",
        locale="en",
    )


def _offer() -> Offer:
    airport = Airport(code="RIX", city="Riga", country="Latvia")
    dest = Airport(code="LCA", city="Larnaca", country="Cyprus")
    return Offer(
        id="offer-1",
        price=Decimal("199.00"),
        currency="EUR",
        airline="XY",
        deep_link="https://example.com",
        departure_at=datetime(2025, 2, 10, 6, 0, 0),
        return_at=None,
        origin=airport,
        destination=dest,
        legs=[],
    )


@pytest.mark.asyncio
async def test_cache_hit_and_expiry(tmp_path) -> None:
    current = datetime(2025, 1, 1, 12, 0, 0)

    def _clock() -> datetime:
        return current

    storage = tmp_path / "cache.json"
    cache = PriceCacheService(ttl=timedelta(minutes=45), clock=_clock, storage_path=storage)
    params = _params()
    offer = _offer()

    await cache.store_offers(params, "provider", [offer])
    cached = await cache.get_cached_offers(params, "provider")
    assert len(cached) == 1

    current = current + timedelta(minutes=46)
    expired = await cache.get_cached_offers(params, "provider")
    assert expired == []


@pytest.mark.asyncio
async def test_cache_provider_isolation(tmp_path) -> None:
    storage = tmp_path / "cache.json"
    cache = PriceCacheService(ttl=timedelta(minutes=45), clock=lambda: datetime.utcnow(), storage_path=storage)
    params = _params()
    await cache.store_offers(params, "provider-a", [_offer()])

    cached = await cache.get_cached_offers(params, "provider-b")
    assert cached == []


@pytest.mark.asyncio
async def test_cache_persists_across_instances(tmp_path) -> None:
    storage = tmp_path / "cache.json"
    now = datetime(2025, 1, 1, 8, 0, 0)

    cache_a = PriceCacheService(ttl=timedelta(minutes=45), clock=lambda: now, storage_path=storage)
    params = _params()
    await cache_a.store_offers(params, "provider", [_offer()])

    cache_b = PriceCacheService(ttl=timedelta(minutes=45), clock=lambda: now, storage_path=storage)
    cached = await cache_b.get_cached_offers(params, "provider")
    assert len(cached) == 1
