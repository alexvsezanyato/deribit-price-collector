from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.dependencies import PriceQueryServiceDep
from app.api.schemas import ErrorResponse, PriceResponse
from app.domain.entities import Ticker

TickerQuery = Annotated[Ticker, Query(description="Index name, e.g. `btc_usd`")]
LimitQuery = Annotated[int | None, Query(ge=1, le=10_000, description="Max number of records")]
OffsetQuery = Annotated[int, Query(ge=0, description="Number of records to skip")]
DateQuery = Annotated[
    datetime | None,
    Query(description="ISO 8601 datetime or UNIX timestamp; naive values are treated as UTC"),
]


def create_prices_router() -> APIRouter:
    router = APIRouter(prefix="/prices", tags=["prices"])

    @router.get("", response_model=list[PriceResponse], summary="All stored prices of a ticker")
    async def get_all_prices(
        service: PriceQueryServiceDep,
        ticker: TickerQuery,
        limit: LimitQuery = None,
        offset: OffsetQuery = 0,
    ) -> list[PriceResponse]:
        snapshots = await service.get_all(ticker, limit=limit, offset=offset)
        return [PriceResponse.model_validate(snapshot) for snapshot in snapshots]

    @router.get(
        "/latest",
        response_model=PriceResponse,
        responses={status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}},
        summary="Latest stored price of a ticker",
    )
    async def get_latest_price(service: PriceQueryServiceDep, ticker: TickerQuery) -> PriceResponse:
        return PriceResponse.model_validate(await service.get_latest(ticker))

    @router.get(
        "/by-date",
        response_model=list[PriceResponse],
        responses={status.HTTP_400_BAD_REQUEST: {"model": ErrorResponse}},
        summary="Prices of a ticker filtered by date range (inclusive)",
    )
    async def get_prices_by_date(
        service: PriceQueryServiceDep,
        ticker: TickerQuery,
        date_from: DateQuery = None,
        date_to: DateQuery = None,
        limit: LimitQuery = None,
        offset: OffsetQuery = 0,
    ) -> list[PriceResponse]:
        snapshots = await service.get_by_date(
            ticker, date_from=date_from, date_to=date_to, limit=limit, offset=offset
        )
        return [PriceResponse.model_validate(snapshot) for snapshot in snapshots]

    return router
