"""Автодетект типа CSV по заголовкам.

TODO: реализуй detect_source(path: Path) -> Literal["1c", "bank", "partner"].

Подсказка: открой файл, прочитай первую строку, нормализуй (lower, strip,
убери BOM), сравни с известными наборами заголовков. Не забудь, что у 1С
файл в cp1251, а у банка — UTF-8 с BOM.
"""
from __future__ import annotations

from pathlib import Path


def detect_source(path: Path) -> str:
    """Вернуть один из: '1c', 'bank', 'partner'.

    Бросает ValueError, если не получилось определить.
    """
    raise NotImplementedError
