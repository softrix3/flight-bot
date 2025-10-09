"""User repository for persistence helpers."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import User


class UserRepository:
    """Data access helper for user entities."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        stmt = select(User).where(User.telegram_id == telegram_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create_by_tg_id(
        self,
        telegram_id: int,
        language: str,
        *,
        include_nearby: bool = True,
        nearby_radius_km: int = 150,
    ) -> User:
        user = await self.get_by_telegram_id(telegram_id)
        if user is None:
            user = User(
                telegram_id=telegram_id,
                language=language,
                include_nearby=include_nearby,
                nearby_radius_km=nearby_radius_km,
            )
            self._session.add(user)
            await self._session.flush()
        return user

    async def set_language(self, telegram_id: int, language: str) -> User:
        user = await self.get_or_create_by_tg_id(telegram_id, language)
        user.language = language
        await self._session.flush()
        return user

    async def set_nearby_preferences(
        self,
        telegram_id: int,
        *,
        include_nearby: bool,
        nearby_radius_km: int,
        language: str,
    ) -> User:
        user = await self.get_or_create_by_tg_id(
            telegram_id,
            language,
            include_nearby=include_nearby,
            nearby_radius_km=nearby_radius_km,
        )
        user.include_nearby = include_nearby
        user.nearby_radius_km = nearby_radius_km
        await self._session.flush()
        return user
