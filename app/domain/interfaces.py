from abc import ABC, abstractmethod
from collections.abc import Sequence
from decimal import Decimal

from app.domain.entities import PriceSnapshot, Ticker


class IndexPriceProvider(ABC):
    """Source of current index prices (e.g. a crypto exchange)."""

    @abstractmethod
    async def get_index_price(self, ticker: Ticker) -> Decimal: ...


class PriceRepository(ABC):
    """Persistence boundary for price snapshots."""

    @abstractmethod
    async def add_many(self, snapshots: Sequence[PriceSnapshot]) -> None: ...

    @abstractmethod
    async def list_by_ticker(
        self,
        ticker: Ticker,
        *,
        timestamp_from: int | None = None,
        timestamp_to: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[PriceSnapshot]:
        """Return snapshots ordered by timestamp ascending, optionally bounded (inclusive)."""

    @abstractmethod
    async def get_latest(self, ticker: Ticker) -> PriceSnapshot | None: ...
