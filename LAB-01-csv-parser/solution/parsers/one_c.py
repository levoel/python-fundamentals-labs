"""Парсер 1С-выгрузки."""
from __future__ import annotations

import csv
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import ValidationError

from solution.models import RejectedRow, SaleRecord

MSK = timezone(timedelta(hours=3))
DIRECTION_MAP = {"поступление": "in", "списание": "out"}


def _parse_amount(raw: str) -> Decimal:
    cleaned = raw.replace("\xa0", "").replace(" ", "").replace(",", ".")
    return Decimal(cleaned)


def _parse_dt(raw: str) -> datetime:
    dt = datetime.strptime(raw.strip(), "%d.%m.%Y %H:%M:%S")
    return dt.replace(tzinfo=MSK).astimezone(timezone.utc)


def iter_records(path: Path) -> Iterator[SaleRecord | RejectedRow]:
    with path.open(encoding="cp1251", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            try:
                direction_raw = row["Тип"].strip().lower()
                direction = DIRECTION_MAP.get(direction_raw)
                if direction is None:
                    raise ValueError(f"unknown type: {row['Тип']!r}")
                yield SaleRecord(
                    transaction_id=row["Номер документа"].strip(),
                    occurred_at=_parse_dt(row["Дата"]),
                    source="1c",
                    counterparty=row["Контрагент"],
                    amount=_parse_amount(row["Сумма"]),
                    currency=row["Валюта"],
                    direction=direction,  # type: ignore[arg-type]
                    description=(row.get("Комментарий") or "").strip() or None,
                )
            except (KeyError, ValueError, InvalidOperation, ValidationError) as exc:
                yield RejectedRow(reason=f"{type(exc).__name__}: {exc}", raw_row=dict(row))
