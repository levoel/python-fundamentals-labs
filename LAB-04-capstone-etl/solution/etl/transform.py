"""Transform: JSONL.gz → нормализованный pandas DataFrame → Parquet partitioned."""
from __future__ import annotations

import gzip
import json
import os
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import structlog

log = structlog.get_logger("etl.transform")


def _iter_raw(raw_dir: Path) -> Iterator[dict[str, Any]]:
    for path in sorted(raw_dir.glob("page_*.jsonl.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)


def _normalize(raw: dict[str, Any], repo: str) -> dict[str, Any] | None:
    if "pull_request" in raw:
        return None
    user = raw["user"]
    labels = raw.get("labels") or []
    if labels and isinstance(labels[0], dict):
        labels = [lbl["name"] for lbl in labels]
    return {
        "id": int(raw["id"]),
        "repo": repo,
        "number": int(raw["number"]),
        "title": str(raw["title"]),
        "state": str(raw["state"]),
        "user_login": user["login"] if isinstance(user, dict) else str(user),
        "labels": list(labels),
        "created_at": pd.Timestamp(raw["created_at"]),
        "updated_at": pd.Timestamp(raw["updated_at"]),
        "closed_at": pd.Timestamp(raw["closed_at"]) if raw.get("closed_at") else None,
        "body": raw.get("body"),
        "html_url": str(raw["html_url"]),
    }


def transform(raw_dir: Path, parquet_dir: Path, repo: str) -> Path:
    """Прочитать raw, нормализовать, записать Parquet partitioned by event_date."""
    rows = [r for r in (_normalize(raw, repo) for raw in _iter_raw(raw_dir)) if r is not None]
    if not rows:
        log.warning("transform_empty", raw_dir=str(raw_dir))
        return parquet_dir

    df = pd.DataFrame(rows)
    df["updated_at"] = pd.to_datetime(df["updated_at"], utc=True)
    df["created_at"] = pd.to_datetime(df["created_at"], utc=True)
    df["closed_at"] = pd.to_datetime(df["closed_at"], utc=True)
    df["event_date"] = df["updated_at"].dt.date.astype("string")

    # пишем в tmp-dir, потом replace, чтобы partial writes не светились
    tmp_dir = parquet_dir.with_suffix(".tmp")
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_to_dataset(
        table,
        root_path=str(tmp_dir),
        partition_cols=["event_date"],
        existing_data_behavior="overwrite_or_ignore",
    )

    if parquet_dir.exists():
        shutil.rmtree(parquet_dir)
    os.replace(tmp_dir, parquet_dir)

    log.info(
        "transform_done", rows=len(df), parquet_dir=str(parquet_dir),
        partitions=df["event_date"].nunique(),
    )
    return parquet_dir
