"""Парсер экспорта от партнёра.

Грязный формат:
- UTF-8, разделитель ','
- даты могут быть в формате 'Mar 15, 2024' или '15/03/2024' — миксованы
- пустые ячейки, дубли строк, отрицательные amount означают 'out'

TODO: реализуй iter_records(path: Path) -> Iterator[SaleRecord | RejectedRow].
Дубли можно либо вычистить тут, либо на уровне CLI.
"""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path


def iter_records(path: Path) -> Iterator[object]:
    raise NotImplementedError
