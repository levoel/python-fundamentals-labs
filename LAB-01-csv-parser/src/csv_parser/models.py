"""Pydantic-модели нормализованной схемы.

TODO: реализуй SaleRecord согласно требованиям из README:
- transaction_id: str, не пустой
- occurred_at: datetime, aware (с tzinfo), в UTC
- source: Literal["1c", "bank", "partner"]
- counterparty: str, нормализованный (без двойных пробелов, trim)
- amount: Decimal, всегда положительный
- currency: str, ровно 3 заглавные буквы (ISO 4217)
- direction: Literal["in", "out"]
- description: str | None
"""
from __future__ import annotations

# TODO: импортируй pydantic.BaseModel, поля, валидаторы


class SaleRecord:  # TODO: наследуйся от BaseModel
    """Нормализованная запись о транзакции."""
    # TODO: реализуй поля и валидаторы.
