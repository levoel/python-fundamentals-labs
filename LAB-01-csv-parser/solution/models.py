"""Pydantic-модели нормализованной схемы."""
from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Source = Literal["1c", "bank", "partner"]
Direction = Literal["in", "out"]


class SaleRecord(BaseModel):
    """Нормализованная запись о транзакции."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    transaction_id: str = Field(min_length=1)
    occurred_at: datetime
    source: Source
    counterparty: str = Field(min_length=1)
    amount: Decimal = Field(gt=0)
    currency: str
    direction: Direction
    description: str | None = None

    @field_validator("currency")
    @classmethod
    def _validate_currency(cls, v: str) -> str:
        v = v.strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", v):
            raise ValueError(f"currency must be 3 uppercase letters, got {v!r}")
        return v

    @field_validator("occurred_at")
    @classmethod
    def _require_aware(cls, v: datetime) -> datetime:
        if v.tzinfo is None or v.tzinfo.utcoffset(v) is None:
            raise ValueError("occurred_at must be timezone-aware")
        return v

    @field_validator("counterparty")
    @classmethod
    def _normalize_counterparty(cls, v: str) -> str:
        v = v.replace("\xa0", " ")
        v = re.sub(r"\s+", " ", v).strip()
        if not v:
            raise ValueError("counterparty must not be empty")
        return v


class RejectedRow(BaseModel):
    """Битая строка — попадёт в reject-файл."""

    reason: str
    raw_row: dict[str, str] | list[str]
