"""Фикстуры для интеграционных тестов.

Тесты предполагают, что Postgres запущен через docker-compose
(порт 5433, креды из .env.example). Все интеграционные тесты
помечены @pytest.mark.integration.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import pytest

from etl_postgres.settings import Settings
from etl_postgres.migrate import apply_migrations

ROOT = Path(__file__).parent.parent
MIGRATIONS = ROOT / "migrations"


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="session")
def _migrated_db(settings: Settings):
    """Один раз применить миграции. Если Postgres не запущен — skip всего модуля."""
    try:
        conn = psycopg.connect(settings.dsn(), connect_timeout=3)
    except psycopg.OperationalError as exc:
        pytest.skip(f"Postgres not available at {settings.pg_host}:{settings.pg_port}: {exc}")
    try:
        apply_migrations(conn, MIGRATIONS)
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def conn(settings: Settings, _migrated_db):
    conn = psycopg.connect(settings.dsn())
    try:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE issues, etl_watermark RESTART IDENTITY CASCADE")
        conn.commit()
        yield conn
    finally:
        conn.close()


def make_raw_issue(num: int, *, updated: datetime, state: str = "open") -> dict:
    return {
        "id": 1000 + num,
        "number": num,
        "title": f"Issue {num}",
        "state": state,
        "user": {"login": "alice", "id": 1},
        "labels": [{"id": 1, "name": "bug"}, {"id": 2, "name": "p1"}],
        "created_at": datetime(2024, 3, 1, tzinfo=timezone.utc).isoformat(),
        "updated_at": updated.isoformat(),
        "closed_at": None,
        "body": "hello",
        "html_url": f"https://example.com/{num}",
    }


@pytest.fixture
def write_jsonl(tmp_path: Path):
    def _write(rows: list[dict]) -> Path:
        p = tmp_path / "issues.jsonl"
        with p.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row) + "\n")
        return p
    return _write


@pytest.fixture
def make_issue():
    return make_raw_issue
