"""Price cache helper coordinating with persistent storage."""

from __future__ import annotations

from datetime import datetime
from typing import Sequence

from domain import Offer, SearchParams


class PriceCacheService:
    """Interface for caching offers to reduce provider load."""

    def __init__(self) -> None:
        # TODO: inject repository once implemented.
        return

    async def get_cached_offers(self, params: SearchParams) -> Sequence[Offer]:
        """Retrieve offers from cache if still fresh."""

        # TODO: query database cache by params hash and freshness.
        return []

    async def store_offers(self, params: SearchParams, offers: Sequence[Offer], fetched_at: datetime) -> None:
        """Persist offers for the given search parameters."""

        # TODO: persist offers snapshot to cache table.
        return
