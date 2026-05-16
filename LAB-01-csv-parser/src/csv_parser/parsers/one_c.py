"""Парсер выгрузки из 1С.

Формат:
- кодировка cp1251
- разделитель ';'
- десятичный разделитель ','
- даты: 'DD.MM.YYYY HH:MM:SS' в МСК (UTC+3)
- 'Тип': 'Поступление' -> 'in', 'Списание' -> 'out'

TODO: реализуй iter_records(path: Path) -> Iterator[SaleRecord | RejectedRow].
"""
from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path


def iter_records(path: Path) -> Iterator[object]:
    """Стримит распарсенные SaleRecord (или RejectedRow на битых строках)."""
    raise NotImplementedError
