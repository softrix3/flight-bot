"""Offer cache repository stub."""

from __future__ import annotations

from datetime import datetime
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import OfferCache


class OfferCacheRepository:
    """Provide helpers for caching provider offers."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def find_valid(self, search_id: int, now: datetime) -> Sequence[OfferCache]:
        stmt = select(OfferCache).where(OfferCache.search_id == search_id, OfferCache.expires_at > now)
        results = await self._session.execute(stmt)
        return results.scalars().all()
