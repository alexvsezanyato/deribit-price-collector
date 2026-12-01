from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class Ticker(StrEnum):
    """Deribit index names supported by the service."""

    BTC_USD = "btc_usd"
    ETH_USD = "eth_usd"


@dataclass(frozen=True, slots=True)
class PriceSnapshot:
    """Index price of a ticker captured at a given moment (UNIX timestamp, seconds)."""

    ticker: Ticker
    price: Decimal
    timestamp: int
