from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.entities import Ticker


class Settings(BaseSettings):
    """Application configuration loaded from environment variables (or a `.env` file)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://deribit:deribit@localhost:5432/deribit"
    celery_broker_url: str = "redis://localhost:6379/0"

    deribit_base_url: str = "https://www.deribit.com/api/v2"
    deribit_request_timeout_seconds: float = Field(default=10.0, gt=0)

    tracked_tickers: tuple[Ticker, ...] = (Ticker.BTC_USD, Ticker.ETH_USD)
    collect_interval_seconds: float = Field(default=60.0, gt=0)
