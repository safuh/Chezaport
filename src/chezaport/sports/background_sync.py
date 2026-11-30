"""Lifecycle-managed, provider-neutral sports catalogue and fixture refresh."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from chezaport.core.config import Settings
from chezaport.sports.integrations.factory import build_sports_provider_registry
from chezaport.sports.services.sync import SportsSyncReport
from chezaport.sports.sync import synchronize_competitions, synchronize_fixtures

logger = logging.getLogger(__name__)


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
                        "Sports catalogue synchronization completed: %s", _summarize(reports)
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
