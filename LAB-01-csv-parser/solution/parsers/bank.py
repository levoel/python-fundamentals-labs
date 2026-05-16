"""Парсер банковской выписки."""
from __future__ import annotations

import csv
from collections.abc import Iterator
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import ValidationError

from solution.models import RejectedRow, SaleRecord


def _parse_decimal(raw: str) -> Decimal | None:
    raw = raw.strip()
    if not raw:
        return None
    return Decimal(raw.replace(" ", ""))


def iter_records(path: Path) -> Iterator[SaleRecord | RejectedRow]:
    # utf-8-sig — снимает BOM прозрачно
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                debit = _parse_decimal(row.get("debit", ""))
                credit = _parse_decimal(row.get("credit", ""))
                if debit is not None and credit is not None:
                    raise ValueError("both debit and credit filled")
                if debit is None and credit is None:
                    raise ValueError("both debit and credit empty")
                if debit is not None:
                    amount, direction = debit, "out"
                else:
                    assert credit is not None
                    amount, direction = credit, "in"

                ts = datetime.fromisoformat(row["timestamp"].strip())
                if ts.tzinfo is None:
                    raise ValueError("timestamp must include timezone")
                ts = ts.astimezone(timezone.utc)

                yield SaleRecord(
                    transaction_id=row["tx_id"].strip(),
                    occurred_at=ts,
                    source="bank",
                    counterparty=row["counterparty"],
                    amount=amount,
                    currency=row["currency"],
                    direction=direction,  # type: ignore[arg-type]
                    description=(row.get("memo") or "").strip() or None,
                )
            except (KeyError, ValueError, InvalidOperation, ValidationError) as exc:
                yield RejectedRow(reason=f"{type(exc).__name__}: {exc}", raw_row=dict(row))
