"""Alert repository stub."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Alert


class AlertRepository:
    """Persistence helpers for alert entities."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_active(self) -> Sequence[Alert]:
        stmt = select(Alert).where(Alert.is_active.is_(True))
        results = await self._session.execute(stmt)
        return results.scalars().all()
