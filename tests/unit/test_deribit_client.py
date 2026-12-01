from collections.abc import AsyncIterator
from decimal import Decimal

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from app.domain.entities import Ticker
from app.domain.exceptions import PriceProviderError
from app.infrastructure.deribit_client import DeribitClient


class FakeDeribitServer:
    """Local HTTP server imitating `GET /api/v2/public/get_index_price`."""

    def __init__(self) -> None:
        self.response = web.json_response({"result": {"index_price": 1}})
        self.received_queries: list[dict[str, str]] = []

    async def handle_index_price(self, request: web.Request) -> web.Response:
        self.received_queries.append(dict(request.query))
        return self.response

    def build_app(self) -> web.Application:
        app = web.Application()
        app.router.add_get("/api/v2/public/get_index_price", self.handle_index_price)
        return app


@pytest.fixture
def fake_deribit() -> FakeDeribitServer:
    return FakeDeribitServer()


@pytest.fixture
async def base_url(fake_deribit: FakeDeribitServer) -> AsyncIterator[str]:
    async with TestServer(fake_deribit.build_app()) as server:
        yield str(server.make_url("/api/v2"))


async def test_returns_index_price_as_exact_decimal(
    fake_deribit: FakeDeribitServer, base_url: str
) -> None:
    fake_deribit.response = web.Response(
        text='{"jsonrpc": "2.0", "result": {"index_price": 91234.56789012, '
        '"estimated_delivery_price": 91234.56789012}, "usIn": 1, "usOut": 2}',
        content_type="application/json",
    )

    async with DeribitClient(base_url) as client:
        price = await client.get_index_price(Ticker.BTC_USD)

    assert price == Decimal("91234.56789012")


async def test_sends_ticker_as_index_name(fake_deribit: FakeDeribitServer, base_url: str) -> None:
    async with DeribitClient(base_url) as client:
        await client.get_index_price(Ticker.ETH_USD)

    assert fake_deribit.received_queries == [{"index_name": "eth_usd"}]


async def test_raises_on_json_rpc_error(fake_deribit: FakeDeribitServer, base_url: str) -> None:
    fake_deribit.response = web.json_response(
        {"jsonrpc": "2.0", "error": {"code": -32602, "message": "Invalid params"}}, status=400
    )

    async with DeribitClient(base_url) as client:
        with pytest.raises(PriceProviderError, match="Invalid params"):
            await client.get_index_price(Ticker.BTC_USD)


async def test_raises_on_unexpected_result_shape(
    fake_deribit: FakeDeribitServer, base_url: str
) -> None:
    fake_deribit.response = web.json_response({"result": {"something_else": 1}})

    async with DeribitClient(base_url) as client:
        with pytest.raises(PriceProviderError, match="Unexpected Deribit response"):
            await client.get_index_price(Ticker.BTC_USD)


async def test_raises_on_non_json_response(fake_deribit: FakeDeribitServer, base_url: str) -> None:
    fake_deribit.response = web.Response(text="<html>Bad gateway</html>", status=502)

    async with DeribitClient(base_url) as client:
        with pytest.raises(PriceProviderError):
            await client.get_index_price(Ticker.BTC_USD)


async def test_wraps_network_errors() -> None:
    async with DeribitClient("http://127.0.0.1:9/api/v2", timeout_seconds=2) as client:
        with pytest.raises(PriceProviderError, match="failed"):
            await client.get_index_price(Ticker.BTC_USD)


async def test_requires_context_manager() -> None:
    client = DeribitClient("http://unused")

    with pytest.raises(RuntimeError, match="async context manager"):
        await client.get_index_price(Ticker.BTC_USD)
