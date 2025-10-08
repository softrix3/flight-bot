"""SQLAlchemy engine and session factory helpers."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.settings import AppSettings


def create_engine(settings: AppSettings):
    """Create an async SQLAlchemy engine."""

    return create_async_engine(settings.db_dsn, echo=settings.db_echo, pool_pre_ping=True)


def get_session_factory(settings: AppSettings) -> async_sessionmaker[AsyncSession]:
    """Return configured session factory tied to the engine."""

    engine = create_engine(settings)
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


def session_provider(session_factory: async_sessionmaker[AsyncSession]) -> Callable[[], AsyncIterator[AsyncSession]]:
    """Return dependency that yields a managed session."""

    @asynccontextmanager
    async def _get_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    return _get_session
