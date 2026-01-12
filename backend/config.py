"""
Configuration Module
~~~~~~~~~~~~~~~~~~~~

Application configuration using Pydantic Settings.
Loads configuration from environment variables (.env file).

Environment variables:
    TELEGRAM_BOT_TOKEN: Telegram bot token (required)
    TELEGRAM_CHAT_ID: Telegram chat ID (required)
    CHECK_INTERVAL_SECONDS: How often to check filters (default: 300)
    COOLDOWN_MINUTES: Cooldown between notifications (default: 15)
    PARSE_SPOT: Parse spot market (default: true)
    PARSE_FUTURES: Parse futures market (default: true)
    DB_PATH: Path to SQLite database (default: /data/screener.db)
    LOG_LEVEL: Logging level (default: INFO)
    LOG_PATH: Path to log file (default: /logs/screener.log)
    API_HOST: API host (default: 0.0.0.0)
    API_PORT: API port (default: 8000)
"""

import os
from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Uses Pydantic Settings for automatic validation and type conversion.
    Reads from .env file if present.
    """
    
    # ============================================
    # Telegram Configuration (REQUIRED)
    # ============================================
    telegram_bot_token: str = Field(
        ...,
        description="Telegram bot token from @BotFather"
    )
    
    telegram_chat_id: str = Field(
        ...,
        description="Telegram chat ID for notifications"
    )
    
    # ============================================
    # Screener Settings
    # ============================================
    check_interval_seconds: int = Field(
        default=300,
        ge=60,
        le=3600,
        description="How often to check filters (60-3600 seconds)"
    )
    
    cooldown_minutes: int = Field(
        default=15,
        ge=1,
        le=1440,
        description="Cooldown between notifications for same symbol (1-1440 minutes)"
    )
    
    # ============================================
    # Market Selection
    # ============================================
    parse_spot: bool = Field(
        default=True,
        description="Parse spot market"
    )
    
    parse_futures: bool = Field(
        default=True,
        description="Parse futures market"
    )
    
    # ============================================
    # Database
    # ============================================
    db_path: str = Field(
        default="/data/screener.db",
        description="Path to SQLite database file"
    )
    
    # ============================================
    # Logging
    # ============================================
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )
    
    log_path: str = Field(
        default="/logs/screener.log",
        description="Path to log file"
    )
    
    # ============================================
    # API Server
    # ============================================
    api_host: str = Field(
        default="0.0.0.0",
        description="API server host"
    )
    
    api_port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        description="API server port"
    )
    
    # ============================================
    # Advanced Settings (Optional)
    # ============================================
    max_concurrent_requests: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum concurrent requests to exchange"
    )
    
    exchange_timeout: int = Field(
        default=30,
        ge=5,
        le=120,
        description="Exchange request timeout in seconds"
    )
    
    retry_max_attempts: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum retry attempts for failed requests"
    )
    
    retry_delay_seconds: float = Field(
        default=5.0,
        ge=1.0,
        le=60.0,
        description="Delay between retry attempts in seconds"
    )
    
    # ============================================
    # Pydantic Settings Configuration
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
        """Validate log level is one of the allowed values."""
        allowed = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in allowed:
            raise ValueError(f"log_level must be one of {allowed}")
        return v_upper
    
    @field_validator("telegram_bot_token")
    @classmethod
    def validate_telegram_token(cls, v: str) -> str:
        """Validate Telegram bot token format."""
        if not v or v == "your_bot_token_here":
            raise ValueError(
                "TELEGRAM_BOT_TOKEN must be set! "
                "Get it from @BotFather on Telegram"
            )
        # Basic format check: should contain ":"
        if ":" not in v:
            raise ValueError(
                "Invalid TELEGRAM_BOT_TOKEN format. "
                "Should be like: 123456:ABC-DEF1234ghIkl..."
            )
        return v
    
    @field_validator("telegram_chat_id")
    @classmethod
    def validate_chat_id(cls, v: str) -> str:
        """Validate Telegram chat ID."""
        if not v or v == "your_chat_id_here":
            raise ValueError(
                "TELEGRAM_CHAT_ID must be set! "
                "Find it at: https://api.telegram.org/bot<TOKEN>/getUpdates"
            )
        return v
    
    # ============================================
    # Helper Methods
    # ============================================
    def get_markets(self) -> list[str]:
        """
        Get list of markets to parse based on settings.
        
        Returns:
            List of market names ('spot' and/or 'futures')
        
        Examples:
            >>> settings.get_markets()
            ['spot', 'futures']
        """
        markets = []
        if self.parse_spot:
            markets.append("spot")
        if self.parse_futures:
            markets.append("futures")
        return markets
    
    def is_production(self) -> bool:
        """
        Check if running in production mode.
        
        Returns:
            True if log level is not DEBUG
        """
        return self.log_level != "DEBUG"
    
    def __repr__(self) -> str:
        """String representation (hide secrets)."""
        return (
            f"Settings("
            f"markets={self.get_markets()}, "
            f"check_interval={self.check_interval_seconds}s, "
            f"cooldown={self.cooldown_minutes}m, "
            f"db={self.db_path}"
            f")"
        )


# ============================================
# Global Settings Instance
# ============================================
def get_settings() -> Settings:
    """
    Get application settings instance.
    
    Loads settings from environment variables and .env file.
    Singleton pattern - creates only once.
    
    Returns:
        Settings instance
    
    Raises:
        ValidationError: If required settings are missing or invalid
    
    Examples:
        >>> settings = get_settings()
        >>> print(settings.check_interval_seconds)
        300
    """
    return Settings()


# For convenience, create global instance
settings = get_settings()


if __name__ == "__main__":
    # Test configuration
    print("=" * 50)
    print("Configuration Test")
    print("=" * 50)
    
    try:
        s = get_settings()
        print(f"✅ Settings loaded successfully!")
        print(f"   {s}")
        print(f"   Markets: {s.get_markets()}")
        print(f"   Production: {s.is_production()}")
    except Exception as e:
        print(f"❌ Error loading settings: {e}")
