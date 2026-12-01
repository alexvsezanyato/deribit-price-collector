from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer

from app.domain.entities import Ticker

# Keep full precision internally but expose prices as JSON numbers, not strings.
JsonNumber = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class PriceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticker: Ticker
    price: JsonNumber
    timestamp: int


class ErrorResponse(BaseModel):
    detail: str
