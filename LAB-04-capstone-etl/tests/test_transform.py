"""Тесты transform: JSONL.gz → Parquet partitioned."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

import pyarrow.parquet as pq

from etl.transform import transform


def _write_raw(raw_dir: Path, pages: list[list[dict]]) -> None:
    raw_dir.mkdir(parents=True, exist_ok=True)
    for i, page in enumerate(pages, start=1):
        path = raw_dir / f"page_{i:04d}.jsonl.gz"
        with gzip.open(path, "wt", encoding="utf-8") as f:
            for row in page:
                f.write(json.dumps(row) + "\n")


def test_transform_creates_partitioned_parquet(
    tmp_path: Path, make_issue_factory
):
    raw_dir = tmp_path / "raw"
    parquet_dir = tmp_path / "parquet"
    _write_raw(raw_dir, [[make_issue_factory(1), make_issue_factory(2), make_issue_factory(3)]])

    transform(raw_dir, parquet_dir, "o/r")

    table = pq.read_table(str(parquet_dir))
    assert table.num_rows == 3
    assert "event_date" in table.column_names


def test_transform_filters_pr(tmp_path: Path, make_issue_factory):
    raw_dir = tmp_path / "raw"
    parquet_dir = tmp_path / "parquet"
    _write_raw(
        raw_dir,
        [[
            make_issue_factory(1),
            make_issue_factory(2, is_pr=True),
            make_issue_factory(3),
        ]],
    )

    transform(raw_dir, parquet_dir, "o/r")

    table = pq.read_table(str(parquet_dir))
    assert table.num_rows == 2
