from decimal import Decimal

import pytest

from app.domain.entities import PriceSnapshot, Ticker
from app.domain.exceptions import PriceProviderError
from app.services.price_collector import PriceCollector
from tests.fakes import InMemoryPriceRepository, StubPriceProvider


async def test_collects_and_saves_all_tickers_with_shared_timestamp() -> None:
    provider = StubPriceProvider(
        {Ticker.BTC_USD: Decimal("90000"), Ticker.ETH_USD: Decimal("3000")}
    )
    repository = InMemoryPriceRepository()
    collector = PriceCollector(
        provider, repository, [Ticker.BTC_USD, Ticker.ETH_USD], clock=lambda: 1_700_000_000.9
    )

    result = await collector.collect()

    expected = [
        PriceSnapshot(Ticker.BTC_USD, Decimal("90000"), 1_700_000_000),
        PriceSnapshot(Ticker.ETH_USD, Decimal("3000"), 1_700_000_000),
    ]
    assert result == expected
    assert repository.snapshots == expected


async def test_saves_nothing_when_any_ticker_fails() -> None:
    provider = StubPriceProvider({Ticker.BTC_USD: Decimal("90000")})
    repository = InMemoryPriceRepository()
    collector = PriceCollector(provider, repository, [Ticker.BTC_USD, Ticker.ETH_USD])

    with pytest.raises(PriceProviderError):
        await collector.collect()

    assert repository.snapshots == []
