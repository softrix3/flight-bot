"""Search repository stub."""

from __future__ import annotations

from datetime import date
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

    async def create_search(
        self,
        *,
        user_id: int,
        origin: str,
        destination: str,
        departure_date: date | str | None,
        return_date: date | str | None,
        passengers: int,
        currency: str,
    ) -> Search:
        search = Search(
            user_id=user_id,
            origin=origin,
            destination=destination,
            departure_date=_coerce_date(departure_date),
            return_date=_coerce_date(return_date),
            passengers=passengers,
            currency=currency,
        )
        self._session.add(search)
        await self._session.flush()
        return search


def _coerce_date(raw: date | str | None) -> date | None:
    if raw is None or raw == "":
        return None
    if isinstance(raw, date):
        return raw
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None
