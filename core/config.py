"""
Configuration management for InfraDeck.

This module uses Pydantic Settings to load configuration from environment variables.
All configuration values have sensible defaults for development.
"""

import os
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database settings
    db_url: str = os.getenv(
        "COURSEDECK_DB_URL", "sqlite:///./coursedeck.db"
    )

    # Security settings
    secret_key: str = os.getenv(
        "COURSEDECK_SECRET_KEY", "dev-secret-key-change-in-production"
    )
    algorithm: str = os.getenv("COURSEDECK_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(
        os.getenv("COURSEDECK_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )

    # API settings
    api_host: str = os.getenv("COURSEDECK_API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("COURSEDECK_API_PORT", "8000"))

    # Content settings
    default_content_dir: str = os.getenv("COURSEDECK_CONTENT_DIR", "./content")

    # Rate limiting
    rate_limit_per_minute: int = int(
        os.getenv("COURSEDECK_RATE_LIMIT_PER_MINUTE", "60")
    )

    class Config:
        """Pydantic config."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

