"""Travelpayouts API client stub."""

from __future__ import annotations

from typing import Sequence

from domain import Offer, SearchParams


class TravelPayoutsClient:
    """Async client placeholder for the Travelpayouts partner API."""

    def __init__(self, api_token: str | None) -> None:
        self.api_token = api_token

    async def search_offers(self, params: SearchParams) -> Sequence[Offer]:
        """Search for offers using Travelpayouts (not yet implemented)."""

        # TODO: integrate with the Travelpayouts API once available.
        return []
