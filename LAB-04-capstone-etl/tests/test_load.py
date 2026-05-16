"""Интеграционные тесты load: Parquet -> Postgres."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from etl.load import load

pytestmark = pytest.mark.integration


def _write_parquet(parquet_dir: Path, rows: list[dict]) -> None:
    df = pd.DataFrame(rows)
    df["updated_at"] = pd.to_datetime(df["updated_at"], utc=True)
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["closed_at"] = pd.to_datetime(df["closed_at"], utc=True)
    df["event_date"] = df["updated_at"].dt.date.astype("string")
    parquet_dir.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_to_dataset(
        table,
        root_path=str(parquet_dir),
        partition_cols=["event_date"],
        existing_data_behavior="overwrite_or_ignore",
    )


def _normalized(num: int, *, updated: datetime) -> dict:
    return {
        "id": 1000 + num,
        "repo": "o/r",
        "number": num,
        "title": f"Issue {num}",
        "state": "open",
        "user_login": "alice",
        "labels": ["bug"],
        "created_at": datetime(2024, 3, 1, tzinfo=timezone.utc),
        "updated_at": updated,
        "closed_at": None,
        "body": "b",
        "html_url": f"https://x/{num}",
    }


def _count(conn, repo):
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM issues WHERE repo=%s", (repo,))
        return cur.fetchone()[0]


def test_load_inserts(conn, tmp_path):
    parquet_dir = tmp_path / "parquet"
    _write_parquet(
        parquet_dir,
        [
            _normalized(1, updated=datetime(2024, 3, 10, tzinfo=timezone.utc)),
            _normalized(2, updated=datetime(2024, 3, 11, tzinfo=timezone.utc)),
        ],
    )
    stats = load(conn, "o/r", parquet_dir)
    assert stats["upserted"] == 2
    assert _count(conn, "o/r") == 2


def test_load_idempotent(conn, tmp_path):
    parquet_dir = tmp_path / "parquet"
    _write_parquet(
        parquet_dir,
        [
            _normalized(1, updated=datetime(2024, 3, 10, tzinfo=timezone.utc)),
            _normalized(2, updated=datetime(2024, 3, 11, tzinfo=timezone.utc)),
        ],
    )
    load(conn, "o/r", parquet_dir)
    stats2 = load(conn, "o/r", parquet_dir)
    assert stats2["kept"] == 0
    assert stats2["upserted"] == 0
    assert _count(conn, "o/r") == 2
