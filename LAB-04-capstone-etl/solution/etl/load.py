"""Load: Parquet → Postgres staging → upsert."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import psycopg
import pyarrow.parquet as pq
import structlog

log = structlog.get_logger("etl.load")

COLUMNS = (
    "id",
    "repo",
    "number",
    "title",
    "state",
    "user_login",
    "labels",
    "created_at",
    "updated_at",
    "closed_at",
    "body",
    "html_url",
)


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


def _iter_parquet_rows(parquet_dir: Path) -> list[tuple[Any, ...]]:
    table = pq.read_table(str(parquet_dir), columns=list(COLUMNS))
    df = table.to_pandas()
    rows: list[tuple[Any, ...]] = []
    for record in df.to_dict(orient="records"):
        rows.append(
            (
                int(record["id"]),
                str(record["repo"]),
                int(record["number"]),
                str(record["title"]),
                str(record["state"]),
                str(record["user_login"]),
                list(record["labels"]) if record["labels"] is not None else [],
                record["created_at"].to_pydatetime() if record["created_at"] is not None else None,
                record["updated_at"].to_pydatetime() if record["updated_at"] is not None else None,
                record["closed_at"].to_pydatetime() if record["closed_at"] is not None and not _is_nat(record["closed_at"]) else None,
                record.get("body"),
                str(record["html_url"]),
            )
        )
    return rows


def _is_nat(ts: Any) -> bool:
    try:
        import pandas as pd

        return pd.isna(ts)
    except Exception:
        return False


_UPSERT = """
INSERT INTO issues ({cols})
SELECT {cols} FROM staging_issues
ON CONFLICT (id) DO UPDATE
SET title = EXCLUDED.title,
    state = EXCLUDED.state,
    labels = EXCLUDED.labels,
    updated_at = EXCLUDED.updated_at,
    closed_at = EXCLUDED.closed_at,
    body = EXCLUDED.body
WHERE issues.updated_at < EXCLUDED.updated_at
""".strip()


def load(conn: psycopg.Connection, repo: str, parquet_dir: Path) -> dict[str, Any]:
    cols_csv = ", ".join(COLUMNS)
    upsert = _UPSERT.format(cols=cols_csv)

    all_rows = _iter_parquet_rows(parquet_dir)
    read = len(all_rows)

    max_updated: datetime | None = None
    kept_rows: list[tuple[Any, ...]] = []

    with conn.transaction():
        watermark = get_watermark(conn, repo)
        for row in all_rows:
            updated_at = row[8]
            if watermark is not None and updated_at is not None and updated_at <= watermark:
                continue
            kept_rows.append(row)
            if max_updated is None or (updated_at is not None and updated_at > max_updated):
                max_updated = updated_at

        with conn.cursor() as cur:
            cur.execute(
                "CREATE TEMP TABLE staging_issues "
                "(LIKE issues INCLUDING DEFAULTS) ON COMMIT DROP"
            )
            with cur.copy(f"COPY staging_issues ({cols_csv}) FROM STDIN") as copy:
                for row in kept_rows:
                    copy.write_row(row)
            cur.execute(upsert)
            upserted = cur.rowcount

        new_wm = max_updated if watermark is None else (
            max(watermark, max_updated) if max_updated is not None else watermark
        )
        if new_wm is not None:
            set_watermark(conn, repo, new_wm)

    log.info(
        "load_done",
        repo=repo,
        read=read,
        kept=len(kept_rows),
        upserted=upserted,
        new_watermark=str(new_wm) if new_wm else None,
    )
    return {
        "read": read,
        "kept": len(kept_rows),
        "upserted": upserted,
        "new_watermark": new_wm,
    }
