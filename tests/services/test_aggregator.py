"""Tests for the offer aggregator."""

from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Tuple

import pytest

from domain import Airport, Offer, SearchParams
from services.aggregator import OfferAggregator
from services.price_cache import PriceCacheService


def _params() -> SearchParams:
    return SearchParams(
        origin="RIX",
        origin_iatas=["RIX"],
        destination="LCA",
        departure_date=date(2025, 2, 10),
        return_date=date(2025, 2, 17),
        passengers=1,
        currency="EUR",
        locale="en",
    )


def _make_offer(origin_code: str, identifier: str, price: str, departure: datetime) -> Offer:
    origin_airport = Airport(code=origin_code, city=f"City {origin_code}", country="Country")
    dest_airport = Airport(code="LCA", city="Larnaca", country="Cyprus")
    return Offer(
        id=identifier,
        price=Decimal(price),
        currency="EUR",
        airline="XY",
        deep_link=f"https://example.com/{identifier}",
        departure_at=departure,
        return_at=departure + timedelta(hours=3),
        origin=origin_airport,
        destination=dest_airport,
        legs=[],
    )


class StubProvider:
    def __init__(self, mapping: Dict[Tuple[str, date], List[Offer]]) -> None:
        self.mapping = mapping
        self.calls: list[Tuple[str, date]] = []

    async def search_offers(self, params: SearchParams):
        key = (params.origin, params.departure_date)
        self.calls.append(key)
        return self.mapping.get(key, [])


@pytest.mark.asyncio
async def test_aggregator_uses_window_before_fallback() -> None:
    base = _params()
    window_offer = _make_offer("RIX", "tp-window", "210", datetime(2025, 2, 12, 6, 0))
    tp_stub = StubProvider({("RIX", base.departure_date + timedelta(days=2)): [window_offer]})
    avs_stub = StubProvider({})
    aggregator = OfferAggregator(tp_stub, avs_stub, PriceCacheService())

    offers = await aggregator.search_offers(base)

    assert offers == [window_offer]
    assert ("RIX", base.departure_date) in tp_stub.calls
    assert ("RIX", base.departure_date + timedelta(days=2)) in tp_stub.calls
    assert avs_stub.calls == []


@pytest.mark.asyncio
async def test_aggregator_fallback_to_aviasales() -> None:
    base = _params()
    tp_stub = StubProvider({})
    avs_offer = _make_offer("RIX", "avs", "230", datetime(2025, 2, 10, 8, 0))
    avs_stub = StubProvider({("RIX", base.departure_date): [avs_offer]})
    aggregator = OfferAggregator(tp_stub, avs_stub, PriceCacheService())

    offers = await aggregator.search_offers(base)

    assert offers == [avs_offer]
    assert ("RIX", base.departure_date) in avs_stub.calls


@pytest.mark.asyncio
async def test_multi_origin_results_are_merged_and_sorted() -> None:
    base = replace(_params(), origin_iatas=["RIX", "TLL"], origin="RIX")
    tp_stub = StubProvider(
        {
            ("RIX", base.departure_date): [_make_offer("RIX", "rix", "220", datetime(2025, 2, 10, 6, 0))],
            ("TLL", base.departure_date): [],
        }
    )
    avs_stub = StubProvider(
        {
            ("TLL", base.departure_date): [_make_offer("TLL", "tll", "210", datetime(2025, 2, 10, 7, 0))],
        }
    )
    aggregator = OfferAggregator(tp_stub, avs_stub, PriceCacheService())

    offers = await aggregator.search_offers(base)

    assert [offer.origin.code for offer in offers] == ["TLL", "RIX"]
    assert offers[0].price <= offers[1].price
    assert ("RIX", base.departure_date) in tp_stub.calls
    assert ("TLL", base.departure_date) in avs_stub.calls
