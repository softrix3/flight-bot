"""Tests for the geo autocomplete service."""

import pytest

from domain import AirportOption
from services.geoindex import resolve_place, resolve_place_enriched


def test_limassol_prefers_larnaca() -> None:
    results = resolve_place("Limassol", "en")
    assert results, "Expected autocomplete results for Limassol"
    assert results[0].code == "LCA"


def test_tallinn_prefers_tll() -> None:
    results = resolve_place("Tallinn", "en")
    assert results, "Expected autocomplete results for Tallinn"
    assert results[0].code == "TLL"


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
