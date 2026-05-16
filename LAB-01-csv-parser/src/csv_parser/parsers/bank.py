"""Парсер банковской выписки.

Формат:
- UTF-8 с BOM (используй encoding='utf-8-sig')
- разделитель ','
- многострочные ячейки в кавычках — csv.reader справляется сам
- даты в ISO 8601 с таймзоной
- debit/credit — одна из колонок пустая, вторая определяет direction

TODO: реализуй iter_records(path: Path) -> Iterator[SaleRecord | RejectedRow].
"""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path


def iter_records(path: Path) -> Iterator[object]:
    raise NotImplementedError
