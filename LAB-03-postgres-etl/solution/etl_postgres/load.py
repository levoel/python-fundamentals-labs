"""Загрузка JSONL → COPY → upsert."""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import psycopg
import structlog

from solution.etl_postgres.watermark import get_watermark, set_watermark

log = structlog.get_logger("etl_postgres.load")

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


def iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def _row_tuple(raw: dict[str, Any], repo: str) -> tuple[Any, ...]:
    labels = raw.get("labels") or []
    if labels and isinstance(labels[0], dict):
        labels = [lbl["name"] for lbl in labels]
    user = raw["user"]
    user_login = user["login"] if isinstance(user, dict) else str(user)
    return (
        int(raw["id"]),
        repo,
        int(raw["number"]),
        str(raw["title"]),
        str(raw["state"]),
        user_login,
        list(labels),
        datetime.fromisoformat(str(raw["created_at"]).replace("Z", "+00:00")),
        datetime.fromisoformat(str(raw["updated_at"]).replace("Z", "+00:00")),
        (
            datetime.fromisoformat(str(raw["closed_at"]).replace("Z", "+00:00"))
            if raw.get("closed_at")
            else None
        ),
        raw.get("body"),
        str(raw["html_url"]),
    )


_UPSERT_SQL = """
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


def load_file(conn: psycopg.Connection, repo: str, path: Path) -> dict[str, Any]:
    cols_csv = ", ".join(COLUMNS)
    upsert = _UPSERT_SQL.format(cols=cols_csv)

    read = 0
    kept = 0
    max_updated: datetime | None = None

    with conn.transaction():
        watermark = get_watermark(conn, repo)
        with conn.cursor() as cur:
            cur.execute(
                "CREATE TEMP TABLE staging_issues "
                "(LIKE issues INCLUDING DEFAULTS) ON COMMIT DROP"
            )

            with cur.copy(
                f"COPY staging_issues ({cols_csv}) FROM STDIN"
            ) as copy:
                for raw in iter_jsonl(path):
                    read += 1
                    row = _row_tuple(raw, repo)
                    updated_at = row[8]  # updated_at позиция
                    if watermark is not None and updated_at <= watermark:
                        continue
                    copy.write_row(row)
                    kept += 1
                    if max_updated is None or updated_at > max_updated:
                        max_updated = updated_at

            cur.execute(upsert)
            upserted = cur.rowcount

        if max_updated is not None:
            new_wm = (
                max_updated if watermark is None else max(watermark, max_updated)
            )
            set_watermark(conn, repo, new_wm)
        else:
            new_wm = watermark

    log.info(
        "loaded",
        repo=repo,
        read=read,
        kept_for_upsert=kept,
        upserted=upserted,
        new_watermark=str(new_wm) if new_wm else None,
    )
    return {
        "read": read,
        "kept": kept,
        "upserted": upserted,
        "new_watermark": new_wm,
    }
