"""Search repository stub."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Search


class SearchRepository:
    """CRUD helpers for search entities."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_recent_by_user(self, user_id: int, limit: int = 5) -> Sequence[Search]:
        stmt = select(Search).where(Search.user_id == user_id).order_by(Search.created_at.desc()).limit(limit)
        results = await self._session.execute(stmt)
        return results.scalars().all()
