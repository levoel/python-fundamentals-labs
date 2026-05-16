"""Тесты land: страницы → JSONL.gz."""
from __future__ import annotations

import gzip
import json
from datetime import datetime, timezone
from pathlib import Path

from etl.land import land


def test_land_writes_pages(tmp_path: Path, make_issue_factory):
    pages = [
        [make_issue_factory(1), make_issue_factory(2)],
        [make_issue_factory(3)],
    ]
    today = datetime(2024, 3, 20, tzinfo=timezone.utc)
    out_dir = land(iter(pages), tmp_path, "o/r", today=today)

    assert out_dir == tmp_path / "raw" / "o__r" / "2024-03-20"
    files = sorted(out_dir.glob("page_*.jsonl.gz"))
    assert len(files) == 2

    with gzip.open(files[0], "rt") as f:
        rows = [json.loads(line) for line in f]
    assert len(rows) == 2
    assert rows[0]["number"] == 1
