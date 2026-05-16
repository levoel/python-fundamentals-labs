"""Парсер экспорта от партнёра."""
from __future__ import annotations

import csv
from collections.abc import Iterator
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from dateutil import parser as du_parser
from pydantic import ValidationError

from solution.models import RejectedRow, SaleRecord


def _parse_partner_date(raw: str) -> datetime:
    raw = raw.strip()
    if not raw:
        raise ValueError("empty date")
    # dayfirst=True помогает с '15/03/2024'
    dt = du_parser.parse(raw, dayfirst=True)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def iter_records(path: Path) -> Iterator[SaleRecord | RejectedRow]:
    seen: set[str] = set()
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                txid = row["id"].strip()
                if not txid:
                    raise ValueError("empty id")
                if txid in seen:
                    # дубль — тихо пропускаем, не reject
                    continue
                seen.add(txid)

                amount = Decimal(row["amount"].strip().replace(" ", ""))
                direction = "out" if amount < 0 else "in"

                yield SaleRecord(
                    transaction_id=txid,
                    occurred_at=_parse_partner_date(row["date"]),
                    source="partner",
                    counterparty=row["party"],
                    amount=abs(amount),
                    currency=row["ccy"],
                    direction=direction,  # type: ignore[arg-type]
                    description=(row.get("note") or "").strip() or None,
                )
            except (KeyError, ValueError, InvalidOperation, ValidationError) as exc:
                yield RejectedRow(reason=f"{type(exc).__name__}: {exc}", raw_row=dict(row))
