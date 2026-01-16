import os
from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ============================================
    # Telegram
    # ============================================
    telegram_bot_token: str = Field(...)
    telegram_chat_id: str = Field(...)

    # ============================================
    # CoinGecko
    # ============================================
    coingecko_api_key: str = Field(...)
    coingecko_enabled: bool = True

    coingecko_sync_interval_days: int = Field(7, ge=1, le=30)
    coingecko_top_symbols_hourly: int = Field(100, ge=10, le=500)
    coingecko_cache_ttl: int = Field(3600, ge=300, le=86400)
    coingecko_cache_ttl_rare: int = Field(14400, ge=3600, le=86400)

    # ============================================
    # Screener
    # ============================================
    check_interval_seconds: int = Field(300, ge=60, le=3600)
    cooldown_minutes: int = Field(15, ge=1, le=1440)

    # ============================================
    # Exchange (ВАЖНО — ДОБАВЛЕНО)
    # ============================================
    exchange_timeout: int = Field(
        10,
        ge=1,
        le=60,
        description="Exchange request timeout in seconds"
    )

    retry_max_attempts: int = Field(
        3,
        ge=0,
        le=10,
        description="Max retry attempts for exchange requests"
    )

    retry_delay_seconds: int = Field(
        2,
        ge=0,
        le=30,
        description="Delay between retries in seconds"
    )

    # ============================================
    # Markets
    # ============================================
    parse_spot: bool = True
    parse_futures: bool = True

    # ============================================
    # Database
    # ============================================
    db_path: str = "/data/screener.db"

    # ============================================
    # Logging
    # ============================================
    log_level: str = "INFO"
    log_path: str = "/logs/screener.log"

    # ============================================
    # API
    # ============================================
    api_host: str = "0.0.0.0"
    api_port: int = Field(8000, ge=1024, le=65535)

    # ============================================
    # Pydantic config
    # ============================================
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # ============================================
    # Validators
    # ============================================
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v = v.upper()
        if v not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return v

    # ============================================
    # Helpers
    # ============================================
    def should_use_coingecko(self) -> bool:
        return self.coingecko_enabled

    def get_markets(self) -> list[str]:
        markets = []
        if self.parse_spot:
            markets.append("spot")
        if self.parse_futures:
            markets.append("futures")
        return markets


def get_settings() -> Settings:
    return Settings()


settings = get_settings()
