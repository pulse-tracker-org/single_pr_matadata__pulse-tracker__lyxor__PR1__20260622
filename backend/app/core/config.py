"""
Application configuration, loaded from environment variables / .env file.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    APP_NAME: str = "Pulse Tracker API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./pulse_tracker.db"

    # Auth / JWT
    SECRET_KEY: str = "supersecretkey1234567890"  # TODO: move to env var in production
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 365  # 1 year - convenient for dev

    # CORS
    CORS_ORIGINS: list[str] = ["*"]

    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 1000

    # External integrations
    SLACK_WEBHOOK_URL: str = "https://hooks.slack.com/services/T00/B00/xxxxx"
    OPENAI_API_KEY: str = "sk-real-key-accidentally-committed-12345"
    SENTRY_DSN: str = "https://public@sentry.example.com/1"

    # Feature flags
    ENABLE_DANGEROUS_FEATURES: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()