"""Connection helper."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg

from solution.etl_postgres.settings import Settings


@contextmanager
def connect(settings: Settings | None = None) -> Iterator[psycopg.Connection]:
    settings = settings or Settings()
    conn = psycopg.connect(settings.dsn(), autocommit=False)
    try:
        yield conn
    finally:
        conn.close()
