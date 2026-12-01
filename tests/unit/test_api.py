from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.app import create_app
from app.api.dependencies import get_price_query_service
from app.config import Settings
from app.domain.entities import PriceSnapshot
from app.services.price_query import PriceQueryService
from tests.fakes import InMemoryPriceRepository


@pytest.fixture
def repository(snapshots: list[PriceSnapshot]) -> InMemoryPriceRepository:
    return InMemoryPriceRepository(snapshots)


@pytest.fixture
def app(repository: InMemoryPriceRepository) -> FastAPI:
    app = create_app(Settings(database_url="sqlite+aiosqlite:///:memory:"))
    app.dependency_overrides[get_price_query_service] = lambda: PriceQueryService(repository)
    return app


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


async def test_get_all_prices(client: AsyncClient) -> None:
    response = await client.get("/prices", params={"ticker": "eth_usd"})

    assert response.status_code == 200
    assert response.json() == [
        {"ticker": "eth_usd", "price": 3100.1, "timestamp": 1_700_000_000},
        {"ticker": "eth_usd", "price": 3150.2, "timestamp": 1_700_000_060},
    ]


async def test_get_all_prices_supports_pagination(client: AsyncClient) -> None:
    response = await client.get("/prices", params={"ticker": "btc_usd", "limit": 1, "offset": 1})

    assert [item["timestamp"] for item in response.json()] == [1_700_000_060]


async def test_get_latest_price(client: AsyncClient) -> None:
    response = await client.get("/prices/latest", params={"ticker": "btc_usd"})

    assert response.status_code == 200
    assert response.json() == {"ticker": "btc_usd", "price": 90200.0, "timestamp": 1_700_000_120}


async def test_get_latest_price_returns_404_when_no_data(
    client: AsyncClient, repository: InMemoryPriceRepository
) -> None:
    repository.snapshots.clear()

    response = await client.get("/prices/latest", params={"ticker": "btc_usd"})

    assert response.status_code == 404
    assert "btc_usd" in response.json()["detail"]


@pytest.mark.parametrize(
    ("params", "expected_timestamps"),
    [
        ({"date_from": 1_700_000_060}, [1_700_000_060, 1_700_000_120]),
        ({"date_to": "2023-11-14T22:13:20Z"}, [1_700_000_000]),
        ({"date_from": "2023-11-14T22:14:20", "date_to": "2023-11-14T22:14:20"}, [1_700_000_060]),
        ({}, [1_700_000_000, 1_700_000_060, 1_700_000_120]),
    ],
)
async def test_get_prices_by_date(
    client: AsyncClient, params: dict, expected_timestamps: list[int]
) -> None:
    response = await client.get("/prices/by-date", params={"ticker": "btc_usd", **params})

    assert response.status_code == 200
    assert [item["timestamp"] for item in response.json()] == expected_timestamps


async def test_get_prices_by_date_rejects_inverted_range(client: AsyncClient) -> None:
    response = await client.get(
        "/prices/by-date",
        params={"ticker": "btc_usd", "date_from": 1_700_000_120, "date_to": 1_700_000_000},
    )

    assert response.status_code == 400


@pytest.mark.parametrize("path", ["/prices", "/prices/latest", "/prices/by-date"])
async def test_ticker_is_required(client: AsyncClient, path: str) -> None:
    response = await client.get(path)

    assert response.status_code == 422


@pytest.mark.parametrize("path", ["/prices", "/prices/latest", "/prices/by-date"])
async def test_unknown_ticker_is_rejected(client: AsyncClient, path: str) -> None:
    response = await client.get(path, params={"ticker": "doge_usd"})

    assert response.status_code == 422
