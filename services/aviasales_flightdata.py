"""Aviasales flight data provider stub."""

from __future__ import annotations

from typing import Sequence

from domain import Offer, SearchParams


class AviasalesFlightData:
    """Placeholder service for the Aviasales Flight Data API."""

    def __init__(self, api_token: str | None) -> None:
        self.api_token = api_token

    async def search_offers(self, params: SearchParams) -> Sequence[Offer]:
        """Search for offers in Aviasales (TODO)."""

        # TODO: implement Aviasales API call and response parsing.
        return []
