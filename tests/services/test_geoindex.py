"""Tests for the geo autocomplete service."""

import pytest

from domain import AirportOption
from services.geoindex import (
    nearby_airports,
    nearest_airports_for_city,
    resolve_city_and_airports,
    resolve_place,
    resolve_place_enriched,
)


def test_limassol_prefers_larnaca() -> None:
    results = resolve_place("Limassol", "en")
    assert results, "Expected autocomplete results for Limassol"
    assert results[0].code == "LCA"


def test_tallinn_prefers_tll() -> None:
    results = resolve_place("Tallinn", "en")
    assert results, "Expected autocomplete results for Tallinn"
    assert results[0].code == "TLL"


def test_resolve_city_and_airports_returns_multiple() -> None:
    city, airports = resolve_city_and_airports("Limassol", "en")
    assert city
    codes = {option.code for option in airports}
    assert "LCA" in codes
    assert "PFO" in codes or city.lower().startswith("larnaca")


def test_nearby_airports_for_city() -> None:
    results = nearby_airports("Limassol", "en", radius_km=200, limit=6)
    codes = {option.code for option in results}
    assert "PFO" in codes


def test_nearby_airports_for_code_skips_self() -> None:
    results = nearby_airports("TLL", "en", radius_km=200, limit=6)
    assert all(option.code != "TLL" for option in results)


@pytest.mark.asyncio
async def test_enriched_merges_remote_results_with_local() -> None:
    class StubClient:
        async def autocomplete(self, term: str, *, locale: str, limit: int):
            assert term == "Limassol"
            assert locale == "en"
            assert limit > 0
            return [
                AirportOption(
                    code="LCA",
                    city="Larnaca",
                    country="Cyprus",
                    name="Larnaca International Airport",
                    score=200.0,
                ),
                AirportOption(
                    code="JSH",
                    city="Sitia",
                    country="Greece",
                    name="Sitia Public Airport",
                    score=150.0,
                ),
            ]

    results = await resolve_place_enriched(
        "Limassol",
        "en",
        client=StubClient(),
        use_remote=True,
    )

    assert results, "Expected merged autocomplete results"
    assert results[0].code == "LCA"
    assert any(option.code == "JSH" for option in results)


@pytest.mark.asyncio
async def test_enriched_falls_back_to_local_when_remote_empty() -> None:
    class EmptyClient:
        async def autocomplete(self, term: str, *, locale: str, limit: int):
            return []

    results = await resolve_place_enriched(
        "Tallinn",
        "en",
        client=EmptyClient(),
        use_remote=True,
    )

    assert results, "Expected fallback to local dataset"
    assert results[0].code == "TLL"


@pytest.mark.asyncio
async def test_nearest_airports_for_city_includes_lca_pfo() -> None:
    results = await nearest_airports_for_city("Limassol", "en")
    codes = {item.code for item in results}
    assert "LCA" in codes
    assert "PFO" in codes
    assert all(item.distance_km >= 0 for item in results)


