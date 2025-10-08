"""APScheduler setup for recurring jobs."""

from __future__ import annotations

from typing import Callable

from apscheduler.schedulers.asyncio import AsyncIOScheduler


def create_scheduler(configure_jobs: Callable[[AsyncIOScheduler], None] | None = None) -> AsyncIOScheduler:
    """Create scheduler and attach job registration hook."""

    scheduler = AsyncIOScheduler(timezone="UTC")
    if configure_jobs is not None:
        configure_jobs(scheduler)
    return scheduler
