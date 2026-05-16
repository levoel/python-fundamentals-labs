"""Простой раннер SQL-миграций."""
from __future__ import annotations

from pathlib import Path

import psycopg

_BOOTSTRAP = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def apply_migrations(conn: psycopg.Connection, migrations_dir: Path) -> list[str]:
    """Применить все pending миграции, вернуть имена."""
    applied: list[str] = []
    with conn.cursor() as cur:
        cur.execute(_BOOTSTRAP)
        conn.commit()

        cur.execute("SELECT version FROM schema_migrations")
        done = {row[0] for row in cur.fetchall()}

    for path in sorted(migrations_dir.glob("*.sql")):
        if path.name in done:
            continue
        sql = path.read_text(encoding="utf-8")
        with conn.transaction(), conn.cursor() as cur:
            cur.execute(sql)
            cur.execute(
                "INSERT INTO schema_migrations (version) VALUES (%s)",
                (path.name,),
            )
        applied.append(path.name)

    return applied
