import json
from decimal import Decimal
from functools import partial
from types import TracebackType
from typing import Any, Self

import aiohttp

from app.domain.entities import Ticker
from app.domain.exceptions import PriceProviderError
from app.domain.interfaces import IndexPriceProvider


class DeribitClient(IndexPriceProvider):
    """Async client for the public Deribit REST (JSON-RPC over HTTP) API.

    Must be used as an async context manager so the underlying HTTP session is
    opened once and closed deterministically:

        async with DeribitClient(base_url) as client:
            price = await client.get_index_price(Ticker.BTC_USD)
    """

    INDEX_PRICE_METHOD = "public/get_index_price"

    def __init__(self, base_url: str, *, timeout_seconds: float = 10.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._session: aiohttp.ClientSession | None = None

    async def __aenter__(self) -> Self:
        self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def get_index_price(self, ticker: Ticker) -> Decimal:
        result = await self._call(self.INDEX_PRICE_METHOD, {"index_name": ticker.value})
        try:
            return Decimal(result["index_price"])
        except (KeyError, TypeError, ArithmeticError) as error:
            raise PriceProviderError(
                f"Unexpected Deribit response for '{ticker}': {result!r}"
            ) from error

    async def _call(self, method: str, params: dict[str, str]) -> Any:
        if self._session is None:
            raise RuntimeError(f"{type(self).__name__} must be used as an async context manager")

        url = f"{self._base_url}/{method}"
        try:
            async with self._session.get(url, params=params) as response:
                # Deribit reports errors with a 4xx status *and* a JSON-RPC error body.
                payload = await response.json(
                    loads=partial(json.loads, parse_float=Decimal), content_type=None
                )
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            raise PriceProviderError(f"Deribit request '{method}' failed: {error!r}") from error

        if not isinstance(payload, dict):
            raise PriceProviderError(f"Deribit returned a malformed payload: {payload!r}")
        if "error" in payload:
            raise PriceProviderError(
                f"Deribit returned an error for '{method}': {payload['error']}"
            )
        if "result" not in payload:
            raise PriceProviderError(f"Deribit response has no 'result': {payload!r}")
        return payload["result"]
