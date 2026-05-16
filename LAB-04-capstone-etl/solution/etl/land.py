"""Land: пишет страницы в data/raw/{owner}__{repo}/{YYYY-MM-DD}/page_NNNN.jsonl.gz."""
from __future__ import annotations

import gzip
import json
import os
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import structlog

log = structlog.get_logger("etl.land")


def _repo_slug(repo: str) -> str:
    return repo.replace("/", "__")


def land_raw_dir(data_dir: Path, repo: str, *, today: datetime | None = None) -> Path:
    ts = (today or datetime.now(timezone.utc)).strftime("%Y-%m-%d")
    return data_dir / "raw" / _repo_slug(repo) / ts


def land(
    pages: Iterable[list[dict[str, Any]]],
    data_dir: Path,
    repo: str,
    *,
    today: datetime | None = None,
) -> Path:
    """Сохранить страницы в JSONL.gz. Возвращает директорию назначения."""
    target_dir = land_raw_dir(data_dir, repo, today=today)
    target_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for idx, page in enumerate(pages, start=1):
        final = target_dir / f"page_{idx:04d}.jsonl.gz"
        tmp = final.with_suffix(final.suffix + ".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            for item in page:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        os.replace(tmp, final)
        written += len(page)
        log.info("page_landed", file=str(final), items=len(page))

    log.info("land_done", dir=str(target_dir), total=written)
    return target_dir
