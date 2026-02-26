from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', case_sensitive=False)

    app_name: str = 'MoodSong API'
    environment: str = 'development'
    api_v1_prefix: str = '/api/v1'

    database_url: str = 'sqlite+aiosqlite:///./moodsong.db'
    redis_url: str = 'redis://localhost:6379/0'
    qdrant_url: str = 'local://./qdrant_local'
    qdrant_collection: str = 'songs'

    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    openai_model: str = 'gpt-4o-mini'
    anthropic_model: str = 'claude-3-5-sonnet-20241022'
    llm_timeout_seconds: int = 12

    jwt_secret: str = 'change_me'
    jwt_algorithm: str = 'HS256'
    access_token_expire_minutes: int = 60
    refresh_token_expire_minutes: int = 60 * 24 * 14

    cors_origins: str = 'http://localhost:3000,http://localhost:5173'
    rate_limit_per_hour: int = 100


@lru_cache
def get_settings() -> Settings:
    return Settings()
