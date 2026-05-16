"""Объединённый конфиг pipeline."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    # GitHub
    github_token: str | None = None
    github_base_url: str = "https://api.github.com"
    per_page: int = 100
    retry_max_attempts: int = 5
    retry_backoff_base: float = 2.0

    # Postgres
    pg_host: str = "localhost"
    pg_port: int = 5434
    pg_user: str = "etl"
    pg_password: str = "etl_pw"
    pg_database: str = "etl"

    # Прочее
    log_level: str = "INFO"
    data_dir: Path = Path("data")

    def dsn(self) -> str:
        return (
            f"postgresql://{self.pg_user}:{self.pg_password}@"
            f"{self.pg_host}:{self.pg_port}/{self.pg_database}"
        )
