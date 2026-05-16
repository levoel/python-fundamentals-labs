"""Работа с etl_watermark."""
from __future__ import annotations

from datetime import datetime

import psycopg


def get_watermark(conn: psycopg.Connection, repo: str) -> datetime | None:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT last_updated_at FROM etl_watermark WHERE repo = %s",
            (repo,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def set_watermark(conn: psycopg.Connection, repo: str, ts: datetime) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO etl_watermark (repo, last_updated_at) VALUES (%s, %s) "
            "ON CONFLICT (repo) DO UPDATE "
            "SET last_updated_at = EXCLUDED.last_updated_at, last_run_at = NOW()",
            (repo, ts),
        )
