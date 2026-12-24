"""Application settings, read from environment variables and .env."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite+aiosqlite:///./vaani.db"
    sarvam_api_key: str = ""
    token_secret: str = ""
    token_ttl_seconds: int = 7200


@lru_cache
def get_settings() -> Settings:
    return Settings()
