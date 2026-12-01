import asyncio
import logging

from celery import Celery

from app.config import Settings
from app.domain.exceptions import PriceProviderError
from app.infrastructure.database import Database
from app.infrastructure.deribit_client import DeribitClient
from app.infrastructure.repositories import SqlAlchemyPriceRepository
from app.services.price_collector import PriceCollector

COLLECT_PRICES_TASK_NAME = "prices.collect_index_prices"

logger = logging.getLogger(__name__)


class PriceCollectionJob:
    """Wires infrastructure together for a single price-collection run.

    Every run gets its own event loop (Celery workers are synchronous), so the HTTP
    session and the DB engine are created and disposed within the run.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def run(self) -> int:
        return asyncio.run(self._run())

    async def _run(self) -> int:
        settings = self._settings
        async with (
            Database(settings.database_url) as database,
            DeribitClient(
                settings.deribit_base_url,
                timeout_seconds=settings.deribit_request_timeout_seconds,
            ) as client,
            database.session() as session,
        ):
            collector = PriceCollector(
                provider=client,
                repository=SqlAlchemyPriceRepository(session),
                tickers=settings.tracked_tickers,
            )
            snapshots = await collector.collect()

        for snapshot in snapshots:
            logger.info("Saved %s = %s at %s", snapshot.ticker, snapshot.price, snapshot.timestamp)
        return len(snapshots)


def register_tasks(celery_app: Celery, settings: Settings) -> None:
    job = PriceCollectionJob(settings)

    @celery_app.task(
        name=COLLECT_PRICES_TASK_NAME,
        autoretry_for=(PriceProviderError,),
        retry_backoff=5,
        max_retries=3,
    )
    def collect_index_prices() -> int:
        return job.run()
