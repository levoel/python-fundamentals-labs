"""Интеграционные тесты: load_file + idempotency."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from etl_postgres.load import load_file

pytestmark = pytest.mark.integration


def _count(conn, repo: str) -> int:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM issues WHERE repo = %s", (repo,))
        return cur.fetchone()[0]


def _get_watermark(conn, repo: str):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT last_updated_at FROM etl_watermark WHERE repo = %s",
            (repo,),
        )
        row = cur.fetchone()
        return row[0] if row else None


def test_first_load_inserts_rows(conn, write_jsonl, make_issue):
    rows = [
        make_issue(1, updated=datetime(2024, 3, 10, tzinfo=timezone.utc)),
        make_issue(2, updated=datetime(2024, 3, 11, tzinfo=timezone.utc)),
    ]
    path = write_jsonl(rows)
    stats = load_file(conn, "o/r", path)
    assert stats["read"] == 2
    assert stats["upserted"] == 2
    assert _count(conn, "o/r") == 2


def test_idempotent_second_run_no_change(conn, write_jsonl, make_issue):
    rows = [
        make_issue(1, updated=datetime(2024, 3, 10, tzinfo=timezone.utc)),
        make_issue(2, updated=datetime(2024, 3, 11, tzinfo=timezone.utc)),
    ]
    path = write_jsonl(rows)

    load_file(conn, "o/r", path)
    wm1 = _get_watermark(conn, "o/r")

    stats2 = load_file(conn, "o/r", path)
    wm2 = _get_watermark(conn, "o/r")

    assert _count(conn, "o/r") == 2
    assert stats2["kept"] == 0
    assert stats2["upserted"] == 0
    assert wm1 == wm2


def test_update_newer_replaces(conn, write_jsonl, make_issue):
    # первый запуск
    old = make_issue(1, updated=datetime(2024, 3, 10, tzinfo=timezone.utc))
    old["title"] = "old title"
    path1 = write_jsonl([old])
    load_file(conn, "o/r", path1)

    # второй — тот же id, но title и updated_at новее
    new = make_issue(1, updated=datetime(2024, 3, 15, tzinfo=timezone.utc))
    new["title"] = "new title"
    path2 = write_jsonl([new])
    load_file(conn, "o/r", path2)

    with conn.cursor() as cur:
        cur.execute("SELECT title FROM issues WHERE id = %s", (1001,))
        title = cur.fetchone()[0]
    assert title == "new title"
    assert _count(conn, "o/r") == 1


def test_mixed_old_and_new(conn, write_jsonl, make_issue):
    # первый запуск: 2 issues
    batch1 = [
        make_issue(1, updated=datetime(2024, 3, 10, tzinfo=timezone.utc)),
        make_issue(2, updated=datetime(2024, 3, 11, tzinfo=timezone.utc)),
    ]
    load_file(conn, "o/r", write_jsonl(batch1))

    # второй: 1 старая (та же updated_at) + 1 новая
    batch2 = [
        make_issue(2, updated=datetime(2024, 3, 11, tzinfo=timezone.utc)),  # та же
        make_issue(3, updated=datetime(2024, 3, 12, tzinfo=timezone.utc)),  # новая
    ]
    stats2 = load_file(conn, "o/r", write_jsonl(batch2))

    assert _count(conn, "o/r") == 3
    # старая отсеяна watermark'ом, новая добавлена
    assert stats2["kept"] == 1
    assert stats2["upserted"] == 1
