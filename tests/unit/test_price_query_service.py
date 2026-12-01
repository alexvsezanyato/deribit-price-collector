from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.domain.entities import PriceSnapshot, Ticker
from app.domain.exceptions import InvalidDateRangeError, PriceNotFoundError
from app.services.price_query import PriceQueryService
from tests.fakes import InMemoryPriceRepository


@pytest.fixture
def service(snapshots: list[PriceSnapshot]) -> PriceQueryService:
    return PriceQueryService(InMemoryPriceRepository(snapshots))


async def test_get_all_returns_only_requested_ticker(service: PriceQueryService) -> None:
    result = await service.get_all(Ticker.ETH_USD)

    assert [s.ticker for s in result] == [Ticker.ETH_USD, Ticker.ETH_USD]


async def test_get_latest_returns_most_recent(service: PriceQueryService) -> None:
    result = await service.get_latest(Ticker.BTC_USD)

    assert result.timestamp == 1_700_000_120


async def test_get_latest_raises_when_empty() -> None:
    service = PriceQueryService(InMemoryPriceRepository())

    with pytest.raises(PriceNotFoundError):
        await service.get_latest(Ticker.BTC_USD)


async def test_get_by_date_filters_inclusive_range(service: PriceQueryService) -> None:
    result = await service.get_by_date(
        Ticker.BTC_USD,
        date_from=datetime.fromtimestamp(1_700_000_060, UTC),
        date_to=datetime.fromtimestamp(1_700_000_120, UTC),
    )

    assert [s.timestamp for s in result] == [1_700_000_060, 1_700_000_120]


async def test_get_by_date_treats_naive_datetime_as_utc(service: PriceQueryService) -> None:
    naive = datetime.fromtimestamp(1_700_000_060, UTC).replace(tzinfo=None)

    result = await service.get_by_date(Ticker.BTC_USD, date_from=naive)

    assert [s.timestamp for s in result] == [1_700_000_060, 1_700_000_120]


async def test_get_by_date_respects_timezone(service: PriceQueryService) -> None:
    plus_three = timezone(timedelta(hours=3))
    date_to = datetime.fromtimestamp(1_700_000_000, plus_three)

    result = await service.get_by_date(Ticker.BTC_USD, date_to=date_to)

    assert [s.timestamp for s in result] == [1_700_000_000]


async def test_get_by_date_rejects_inverted_range(service: PriceQueryService) -> None:
    with pytest.raises(InvalidDateRangeError):
        await service.get_by_date(
            Ticker.BTC_USD,
            date_from=datetime(2024, 1, 2, tzinfo=UTC),
            date_to=datetime(2024, 1, 1, tzinfo=UTC),
        )
