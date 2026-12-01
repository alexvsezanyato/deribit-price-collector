from collections.abc import AsyncIterator
from decimal import Decimal
from pathlib import Path

import pytest

from app.domain.entities import PriceSnapshot, Ticker
from app.infrastructure.database import Database
from app.infrastructure.orm import Base
from app.infrastructure.repositories import SqlAlchemyPriceRepository


@pytest.fixture
async def database(tmp_path: Path) -> AsyncIterator[Database]:
    async with Database(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}") as database:
        async with database.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        yield database


@pytest.fixture
async def filled_database(database: Database, snapshots: list[PriceSnapshot]) -> Database:
    async with database.session() as session:
        await SqlAlchemyPriceRepository(session).add_many(snapshots)
    return database


async def test_list_by_ticker_returns_sorted_entities(filled_database: Database) -> None:
    async with filled_database.session() as session:
        result = await SqlAlchemyPriceRepository(session).list_by_ticker(Ticker.BTC_USD)

    assert result == [
        PriceSnapshot(Ticker.BTC_USD, Decimal("90000.5"), 1_700_000_000),
        PriceSnapshot(Ticker.BTC_USD, Decimal("90100.25"), 1_700_000_060),
        PriceSnapshot(Ticker.BTC_USD, Decimal("90200"), 1_700_000_120),
    ]


async def test_list_by_ticker_applies_range_and_pagination(filled_database: Database) -> None:
    async with filled_database.session() as session:
        result = await SqlAlchemyPriceRepository(session).list_by_ticker(
            Ticker.BTC_USD,
            timestamp_from=1_700_000_000,
            timestamp_to=1_700_000_120,
            limit=1,
            offset=1,
        )

    assert [s.timestamp for s in result] == [1_700_000_060]


async def test_get_latest(filled_database: Database) -> None:
    async with filled_database.session() as session:
        result = await SqlAlchemyPriceRepository(session).get_latest(Ticker.ETH_USD)

    assert result == PriceSnapshot(Ticker.ETH_USD, Decimal("3150.2"), 1_700_000_060)


async def test_get_latest_returns_none_for_empty_table(database: Database) -> None:
    async with database.session() as session:
        assert await SqlAlchemyPriceRepository(session).get_latest(Ticker.BTC_USD) is None


async def test_session_rolls_back_on_error(database: Database) -> None:
    snapshot = PriceSnapshot(Ticker.BTC_USD, Decimal("1"), 1)

    with pytest.raises(RuntimeError):
        async with database.session() as session:
            await SqlAlchemyPriceRepository(session).add_many([snapshot])
            raise RuntimeError

    async with database.session() as session:
        assert await SqlAlchemyPriceRepository(session).get_latest(Ticker.BTC_USD) is None
