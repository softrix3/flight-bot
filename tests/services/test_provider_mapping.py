"""Tests for provider response mapping helpers."""

from datetime import date, datetime
from decimal import Decimal

from domain import Airport, Offer, SearchParams
from services.aviasales_flightdata import AviasalesFlightData
from services.travelpayouts import TravelPayoutsClient


def _params() -> SearchParams:
    return SearchParams(
        origin="RIX",
        destination="LCA",
        departure_date=date(2025, 2, 10),
        return_date=date(2025, 2, 20),
        passengers=1,
        currency="EUR",
        locale="en",
    )


def test_travelpayouts_mapping_basic() -> None:
    client = TravelPayoutsClient(api_token="token", marker="marker")
    entry = {
        "id": "tp-123",
        "price": 199.55,
        "currency": "EUR",
        "airline": "XY",
        "departure_at": "2025-02-10T06:00:00",
        "return_at": "2025-02-20T21:30:00",
        "legs": [
            {
                "origin": "RIX",
                "destination": "LCA",
                "departure_at": "2025-02-10T06:00:00",
                "arrival_at": "2025-02-10T11:15:00",
                "stops": 1,
            }
        ],
    }

    offer = client._map_offer(entry, _params())

    assert offer is not None
    assert offer.id == "tp-123"
    assert offer.price == Decimal("199.55")
    assert offer.currency == "EUR"
    assert offer.airline == "XY"
    assert offer.departure_at == datetime(2025, 2, 10, 6, 0, 0)
    assert offer.return_at == datetime(2025, 2, 20, 21, 30, 0)
    assert offer.legs[0]["stops"] == "1"
    assert "marker=marker" in offer.deep_link


def test_aviasales_mapping_basic() -> None:
    client = AviasalesFlightData(api_token="token")
    entry = {
        "id": "avs-1",
        "price": "220",
        "currency": "EUR",
        "airline": "SU",
        "departure_at": "2025-02-10T07:00:00",
        "return_at": "2025-02-19T20:00:00",
        "segments": [
            {
                "origin": "RIX",
                "destination": "LCA",
                "departure_at": "2025-02-10T07:00:00",
                "arrival_at": "2025-02-10T12:30:00",
                "stops": 0,
            }
        ],
    }

    offer = client._map_offer(entry, _params())

    assert offer is not None
    assert offer.id == "avs-1"
    assert offer.price == Decimal("220")
    assert offer.currency == "EUR"
    assert offer.airline == "SU"
    assert len(offer.legs) == 1
    assert offer.legs[0]["origin"] == "RIX"
    assert offer.deep_link.startswith("https://www.aviasales.com/search")
