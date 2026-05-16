"""Общие фикстуры."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import httpx
import psycopg
import pytest

from etl.migrate import apply_migrations
from etl.settings import Settings

ROOT = Path(__file__).parent.parent
MIGRATIONS = ROOT / "migrations"


def make_issue(
    num: int,
    *,
    updated: datetime | None = None,
    is_pr: bool = False,
    state: str = "open",
) -> dict:
    if updated is None:
        updated = datetime(2024, 3, num % 28 + 1, tzinfo=timezone.utc)
    raw = {
        "id": 1000 + num,
        "number": num,
        "title": f"Issue {num}",
        "state": state,
        "user": {"login": "alice", "id": 1},
        "labels": [{"id": 1, "name": "bug"}, {"id": 2, "name": "p1"}],
        "created_at": datetime(2024, 3, 1, tzinfo=timezone.utc).isoformat(),
        "updated_at": updated.isoformat(),
        "closed_at": None,
        "body": f"body {num}",
        "html_url": f"https://x/{num}",
    }
    if is_pr:
        raw["pull_request"] = {"url": "..."}
    return raw


@pytest.fixture
def make_issue_factory():
    return make_issue


def make_mock_pages(pages: list[list[dict]]) -> httpx.MockTransport:
    """MockTransport, который отдаёт pages по очереди с Link-header."""
    responses: list[httpx.Response] = []
    base = "https://api.github.com/repos/o/r/issues"
    for i, page in enumerate(pages):
        headers = {}
        if i + 1 < len(pages):
            headers["Link"] = f'<{base}?page={i + 2}>; rel="next"'
        responses.append(httpx.Response(200, json=page, headers=headers))
    iterator = iter(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        return next(iterator)

    return httpx.MockTransport(handler)


@pytest.fixture
def mock_pages():
    return make_mock_pages


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="session")
def _migrated(settings: Settings):
    try:
        conn = psycopg.connect(settings.dsn(), connect_timeout=3)
    except psycopg.OperationalError as exc:
        pytest.skip(f"Postgres not available: {exc}")
    try:
        apply_migrations(conn, MIGRATIONS)
        conn.commit()
    finally:
        conn.close()


@pytest.fixture
def conn(settings: Settings, _migrated):
    c = psycopg.connect(settings.dsn())
    try:
        with c.cursor() as cur:
            cur.execute("TRUNCATE issues, etl_watermark RESTART IDENTITY CASCADE")
        c.commit()
        yield c
    finally:
        c.close()
