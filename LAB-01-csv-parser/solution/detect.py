"""Автодетект источника по заголовкам."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

Source = Literal["1c", "bank", "partner"]

_ONE_C_MARKERS = {"номер документа", "дата", "контрагент"}
_BANK_MARKERS = {"tx_id", "timestamp", "counterparty"}
_PARTNER_MARKERS = {"id", "date", "party"}


def _read_first_line(path: Path) -> str:
    raw = path.read_bytes()[:1024]
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"cannot decode header of {path}")
    return text.splitlines()[0]


def detect_source(path: Path) -> Source:
    """Определить источник по первой строке файла."""
    header = _read_first_line(path).lower()
    # делим по любому из вероятных разделителей
    parts = {p.strip().strip('"').lstrip("﻿") for p in _split_any(header)}

    if _ONE_C_MARKERS.issubset(parts):
        return "1c"
    if _BANK_MARKERS.issubset(parts):
        return "bank"
    if _PARTNER_MARKERS.issubset(parts):
        return "partner"
    raise ValueError(f"cannot detect source for {path}: header={header!r}")


def _split_any(line: str) -> list[str]:
    """Разделить по запятой ИЛИ по точке с запятой, в зависимости от того, чего больше."""
    if line.count(";") > line.count(","):
        return line.split(";")
    return line.split(",")
