from decimal import Decimal

import pytest

from app.domain.entities import PriceSnapshot, Ticker


@pytest.fixture
def snapshots() -> list[PriceSnapshot]:
    return [
        PriceSnapshot(Ticker.BTC_USD, Decimal("90000.5"), 1_700_000_000),
        PriceSnapshot(Ticker.BTC_USD, Decimal("90100.25"), 1_700_000_060),
        PriceSnapshot(Ticker.BTC_USD, Decimal("90200"), 1_700_000_120),
        PriceSnapshot(Ticker.ETH_USD, Decimal("3100.1"), 1_700_000_000),
        PriceSnapshot(Ticker.ETH_USD, Decimal("3150.2"), 1_700_000_060),
    ]
