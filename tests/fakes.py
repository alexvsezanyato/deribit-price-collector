from collections.abc import Sequence
from decimal import Decimal

from app.domain.entities import PriceSnapshot, Ticker
from app.domain.exceptions import PriceProviderError
from app.domain.interfaces import IndexPriceProvider, PriceRepository


class InMemoryPriceRepository(PriceRepository):
    def __init__(self, snapshots: Sequence[PriceSnapshot] = ()) -> None:
        self.snapshots = list(snapshots)

    async def add_many(self, snapshots: Sequence[PriceSnapshot]) -> None:
        self.snapshots.extend(snapshots)

    async def list_by_ticker(
        self,
        ticker: Ticker,
        *,
        timestamp_from: int | None = None,
        timestamp_to: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[PriceSnapshot]:
        matching = sorted(
            (
                s
                for s in self.snapshots
                if s.ticker == ticker
                and (timestamp_from is None or s.timestamp >= timestamp_from)
                and (timestamp_to is None or s.timestamp <= timestamp_to)
            ),
            key=lambda s: s.timestamp,
        )
        end = None if limit is None else offset + limit
        return matching[offset:end]

    async def get_latest(self, ticker: Ticker) -> PriceSnapshot | None:
        matching = await self.list_by_ticker(ticker)
        return matching[-1] if matching else None


class StubPriceProvider(IndexPriceProvider):
    def __init__(self, prices: dict[Ticker, Decimal]) -> None:
        self._prices = prices

    async def get_index_price(self, ticker: Ticker) -> Decimal:
        if ticker not in self._prices:
            raise PriceProviderError(f"no price for {ticker}")
        return self._prices[ticker]
