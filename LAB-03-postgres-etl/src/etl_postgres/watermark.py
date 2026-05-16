"""Работа с таблицей etl_watermark.

TODO:
- get_watermark(conn, repo) -> datetime | None
- set_watermark(conn, repo, ts) -> None  (upsert)
"""
from __future__ import annotations
