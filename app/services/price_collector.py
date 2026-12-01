import asyncio
import time
from collections.abc import Callable, Sequence

from app.domain.entities import PriceSnapshot, Ticker
from app.domain.interfaces import IndexPriceProvider, PriceRepository


class PriceCollector:
    """Fetches current index prices for the tracked tickers and stores them."""

    def __init__(
        self,
        provider: IndexPriceProvider,
        repository: PriceRepository,
        tickers: Sequence[Ticker],
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._provider = provider
        self._repository = repository
        self._tickers = tuple(tickers)
        self._clock = clock

    async def collect(self) -> list[PriceSnapshot]:
        """Fetch all prices concurrently and persist them as one batch.

        All snapshots of one run share the same timestamp so they can be compared directly.
        If any ticker fails, nothing is saved and the error is propagated.
        """
        timestamp = int(self._clock())
        prices = await asyncio.gather(
            *(self._provider.get_index_price(ticker) for ticker in self._tickers)
        )
        snapshots = [
            PriceSnapshot(ticker=ticker, price=price, timestamp=timestamp)
            for ticker, price in zip(self._tickers, prices, strict=True)
        ]
        await self._repository.add_many(snapshots)
        return snapshots
