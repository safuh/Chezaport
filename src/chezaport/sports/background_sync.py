"""Lifecycle-managed, provider-neutral sports catalogue and fixture refresh."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from chezaport.core.config import Settings
from chezaport.sports.integrations.factory import build_sports_provider_registry
from chezaport.sports.services.sync import SportsSyncReport
from chezaport.sports.sync import synchronize_competitions, synchronize_fixtures

logger = logging.getLogger(__name__)

_LOCK_NAMESPACE = 1_128_817_232  # "CHZP"
_LOCK_KEY = 1


@asynccontextmanager
async def _sports_sync_lock(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[bool]:
    """Allow only one production instance to run the provider sync worker."""
    engine = session_factory.kw.get("bind")
    if engine is None or engine.dialect.name != "postgresql":
        yield True
        return

    async with engine.connect() as connection:
        acquired = await connection.scalar(
            text("SELECT pg_try_advisory_lock(:namespace, :lock_key)"),
            {"namespace": _LOCK_NAMESPACE, "lock_key": _LOCK_KEY},
        )
        await connection.commit()
        if not acquired:
            logger.info("Sports synchronization is already active on another instance")
            yield False
            return
        try:
            yield True
        finally:
            await connection.execute(
                text("SELECT pg_advisory_unlock(:namespace, :lock_key)"),
                {"namespace": _LOCK_NAMESPACE, "lock_key": _LOCK_KEY},
            )
            await connection.commit()


def _summarize(reports: tuple[SportsSyncReport, ...]) -> str:
    return "; ".join(
        f"{item.resource.value}/{item.competition_code or 'catalogue'}:"
        f"fetched={item.records_fetched},created={item.created},updated={item.updated}"
        for item in reports
    )


async def run_sports_sync_worker(
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Keep configured competitions and fixtures fresh without blocking startup.

    The first successful pass imports the catalogue, current seasons, teams,
    historical results, and scheduled fixtures. Later passes refresh fixtures
    from the preceding seven days forward so provider corrections are captured.
    """
    if not settings.sports_sync_enabled or not settings.football_data_api_token:
        return
    codes = tuple(
        dict.fromkeys(code.strip().upper() for code in settings.football_data_competition_codes)
    )
    if not codes:
        logger.warning("Sports sync is enabled but no competition codes are configured")
        return

    async with _sports_sync_lock(session_factory) as acquired:
        if not acquired:
            return
        initialized = False
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0)) as client:
            registry = build_sports_provider_registry(settings, client=client)
            while True:
                try:
                    if not initialized:
                        reports = await synchronize_competitions(
                            settings,
                            session_factory,
                            registry,
                            codes,
                        )
                        initialized = True
                        logger.info(
                            "Sports catalogue synchronization completed: %s",
                            _summarize(reports),
                        )
                    else:
                        since = datetime.now(UTC) - timedelta(days=7)
                        reports = await synchronize_fixtures(
                            settings,
                            session_factory,
                            registry,
                            codes,
                            since=since,
                        )
                        logger.info("Sports fixture refresh completed: %s", _summarize(reports))
                except asyncio.CancelledError:
                    raise
                except Exception:
                    logger.exception(
                        "Sports provider synchronization failed; will retry on the next cycle"
                    )
                await asyncio.sleep(settings.sports_sync_interval_seconds)
