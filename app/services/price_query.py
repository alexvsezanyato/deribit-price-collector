from datetime import UTC, datetime

from app.domain.entities import PriceSnapshot, Ticker
from app.domain.exceptions import InvalidDateRangeError, PriceNotFoundError
from app.domain.interfaces import PriceRepository


class PriceQueryService:
    """Read-side use cases for stored prices."""

    def __init__(self, repository: PriceRepository) -> None:
        self._repository = repository

    async def get_all(
        self, ticker: Ticker, *, limit: int | None = None, offset: int = 0
    ) -> list[PriceSnapshot]:
        return await self._repository.list_by_ticker(ticker, limit=limit, offset=offset)

    async def get_latest(self, ticker: Ticker) -> PriceSnapshot:
        snapshot = await self._repository.get_latest(ticker)
        if snapshot is None:
            raise PriceNotFoundError(ticker)
        return snapshot

    async def get_by_date(
        self,
        ticker: Ticker,
        *,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[PriceSnapshot]:
        """Return prices in the inclusive [date_from, date_to] range; naive datetimes are UTC."""
        timestamp_from = self._to_timestamp(date_from)
        timestamp_to = self._to_timestamp(date_to)
        if (
            timestamp_from is not None
            and timestamp_to is not None
            and timestamp_from > timestamp_to
        ):
            raise InvalidDateRangeError()

        return await self._repository.list_by_ticker(
            ticker,
            timestamp_from=timestamp_from,
            timestamp_to=timestamp_to,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def _to_timestamp(moment: datetime | None) -> int | None:
        if moment is None:
            return None
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        return int(moment.timestamp())
