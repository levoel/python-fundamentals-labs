"""Конфигурация через pydantic-settings."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    pg_host: str = "localhost"
    pg_port: int = 5433
    pg_user: str = "etl"
    pg_password: str = "etl_pw"
    pg_database: str = "etl"
    log_level: str = "INFO"

    def dsn(self) -> str:
        return (
            f"postgresql://{self.pg_user}:{self.pg_password}@"
            f"{self.pg_host}:{self.pg_port}/{self.pg_database}"
        )
