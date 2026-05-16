"""Конфигурация через pydantic-settings."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    github_token: str | None = None
    github_base_url: str = "https://api.github.com"
    log_level: str = "INFO"
    per_page: int = 100
    retry_max_attempts: int = 5
    retry_backoff_base: float = 2.0
