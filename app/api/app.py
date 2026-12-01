from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.routes import create_prices_router
from app.config import Settings
from app.domain.exceptions import InvalidDateRangeError, PriceNotFoundError
from app.infrastructure.database import Database


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory (run with `uvicorn --factory app.api.app:create_app`)."""
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with Database(settings.database_url) as database:
            app.state.database = database
            yield

    app = FastAPI(
        title="Deribit Price Collector API",
        description="Access to Deribit index prices collected every minute.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.include_router(create_prices_router())
    _register_exception_handlers(app)
    return app


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(PriceNotFoundError)
    async def handle_price_not_found(_: Request, error: PriceNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)})

    @app.exception_handler(InvalidDateRangeError)
    async def handle_invalid_range(_: Request, error: InvalidDateRangeError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(error)})
