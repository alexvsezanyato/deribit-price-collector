from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities import PriceSnapshot, Ticker
from app.domain.interfaces import PriceRepository
from app.infrastructure.orm import PriceRecord


class SqlAlchemyPriceRepository(PriceRepository):
    """SQLAlchemy-backed repository; transaction control stays with the caller."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_many(self, snapshots: Sequence[PriceSnapshot]) -> None:
        self._session.add_all(
            PriceRecord(ticker=s.ticker.value, price=s.price, timestamp=s.timestamp)
            for s in snapshots
        )
        await self._session.flush()

    async def list_by_ticker(
        self,
        ticker: Ticker,
        *,
        timestamp_from: int | None = None,
        timestamp_to: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[PriceSnapshot]:
        query = (
            select(PriceRecord)
            .where(PriceRecord.ticker == ticker.value)
            .order_by(PriceRecord.timestamp, PriceRecord.id)
            .offset(offset)
            .limit(limit)
        )
        if timestamp_from is not None:
            query = query.where(PriceRecord.timestamp >= timestamp_from)
        if timestamp_to is not None:
            query = query.where(PriceRecord.timestamp <= timestamp_to)

        records = await self._session.scalars(query)
        return [self._to_entity(record) for record in records]

    async def get_latest(self, ticker: Ticker) -> PriceSnapshot | None:
        query = (
            select(PriceRecord)
            .where(PriceRecord.ticker == ticker.value)
            .order_by(PriceRecord.timestamp.desc(), PriceRecord.id.desc())
            .limit(1)
        )
        record = await self._session.scalar(query)
        return self._to_entity(record) if record is not None else None

    @staticmethod
    def _to_entity(record: PriceRecord) -> PriceSnapshot:
        return PriceSnapshot(
            ticker=Ticker(record.ticker),
            price=record.price,
            timestamp=record.timestamp,
        )
