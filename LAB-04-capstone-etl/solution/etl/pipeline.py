"""Сборка stages в единый pipeline."""
from __future__ import annotations

from typing import Any, Literal

import psycopg

from solution.etl.extract import extract_pages
from solution.etl.land import land, land_raw_dir
from solution.etl.load import load
from solution.etl.logging_config import pipeline_logger
from solution.etl.settings import Settings
from solution.etl.transform import transform


def run_pipeline(
    repo: str,
    *,
    state: Literal["open", "closed", "all"] = "open",
    settings: Settings | None = None,
    conn: psycopg.Connection | None = None,
) -> dict[str, Any]:
    settings = settings or Settings()
    log = pipeline_logger(repo)

    log.info("pipeline_start", state=state)

    pages_iter = extract_pages(repo, state, settings)
    raw_dir = land(pages_iter, settings.data_dir, repo)
    parquet_dir = settings.data_dir / "parquet" / repo.replace("/", "__")
    transform(raw_dir, parquet_dir, repo)

    own_conn = False
    if conn is None:
        conn = psycopg.connect(settings.dsn())
        own_conn = True
    try:
        stats = load(conn, repo, parquet_dir)
    finally:
        if own_conn:
            conn.close()

    log.info("pipeline_done", **stats, raw_dir=str(raw_dir), parquet_dir=str(parquet_dir))
    return stats


__all__ = ["run_pipeline", "land_raw_dir"]
