"""Загрузка JSONL в Postgres.

TODO:
- iter_jsonl(path) — стримит словари по строке.
- load_file(conn, repo, path) -> dict со статистикой (read, kept, upserted, new_watermark):
    1. Прочитать текущий watermark.
    2. Открыть TEMP TABLE staging.
    3. COPY туда отфильтрованные строки (только updated_at > watermark).
    4. INSERT ... SELECT ... ON CONFLICT DO UPDATE WHERE issues.updated_at < EXCLUDED.updated_at.
    5. Обновить watermark.
    6. commit.
"""
from __future__ import annotations

from pathlib import Path


def load_file(conn: object, repo: str, path: Path) -> dict[str, object]:
    raise NotImplementedError
