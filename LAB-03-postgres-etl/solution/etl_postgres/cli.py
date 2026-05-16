"""CLI entry points: migrate / load / stats."""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import structlog

from solution.etl_postgres.db import connect
from solution.etl_postgres.load import load_file
from solution.etl_postgres.migrate import apply_migrations
from solution.etl_postgres.settings import Settings

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent.parent / "migrations"


def _setup_logs(level: str) -> None:
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO))
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.KeyValueRenderer(),
        ]
    )


def migrate_main() -> int:
    settings = Settings()
    _setup_logs(settings.log_level)
    log = structlog.get_logger("migrate")
    with connect(settings) as conn:
        applied = apply_migrations(conn, MIGRATIONS_DIR)
    log.info("migrations_done", applied=applied)
    return 0


def load_main() -> int:
    parser = argparse.ArgumentParser(prog="etl-load")
    parser.add_argument("repo", help="<owner>/<repo>")
    parser.add_argument("path", type=Path, help="path to JSONL")
    args = parser.parse_args()

    settings = Settings()
    _setup_logs(settings.log_level)
    with connect(settings) as conn:
        load_file(conn, args.repo, args.path)
    return 0


def stats_main() -> int:
    parser = argparse.ArgumentParser(prog="etl-stats")
    parser.add_argument("repo", help="<owner>/<repo>")
    args = parser.parse_args()

    settings = Settings()
    _setup_logs(settings.log_level)
    with connect(settings) as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM issues WHERE repo = %s", (args.repo,))
        result = cur.fetchone()
        rows = result[0] if result else 0
        cur.execute(
            "SELECT last_updated_at, last_run_at FROM etl_watermark WHERE repo = %s",
            (args.repo,),
        )
        wm_row = cur.fetchone()
    if wm_row is None:
        print(f"repo={args.repo} rows={rows} watermark=<none>")
    else:
        print(
            f"repo={args.repo} rows={rows} "
            f"last_updated_at={wm_row[0].isoformat()} "
            f"last_run_at={wm_row[1].isoformat()}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(load_main())
