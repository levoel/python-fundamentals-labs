"""Один раз сгенерировать входные CSV и эталонные JSONL.

Этот скрипт не нужен студенту — он только инструмент для автора лабы.
Запускается один раз: python _make_data.py
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).parent
INPUT = ROOT / "data" / "input"
EXPECTED = ROOT / "data" / "expected"


def write_one_c() -> None:
    """1С-выгрузка: cp1251, ';', даты DD.MM.YYYY, числа с запятой."""
    INPUT.mkdir(parents=True, exist_ok=True)
    headers = ["Номер документа", "Дата", "Контрагент", "Сумма", "Валюта", "Тип", "Комментарий"]
    rows: list[list[str]] = [
        # обычные нормальные строки
        ["ДОК-0001", "15.03.2024 09:12:00", "ООО Ромашка", "1\xa0234,56", "RUB", "Поступление", "оплата по счёту"],
        ["ДОК-0002", "15.03.2024 11:45:30", "ИП Иванов И. И.", "500,00", "RUB", "Списание", "услуги"],
        ["ДОК-0003", "16.03.2024 08:00:00", "ООО  Лютик ", "12\xa0345,67", "RUB", "Поступление", ""],
        ["ДОК-0004", "16.03.2024 17:30:00", "ЗАО Северная Звезда", "999,99", "EUR", "Списание", "комиссия"],
        ["ДОК-0005", "17.03.2024 10:00:00", "ООО Гладиолус", "2\xa0500,00", "USD", "Поступление", "возврат"],
        # битая: неизвестный тип -> reject
        ["ДОК-0006", "17.03.2024 11:00:00", "ООО Битый", "100,00", "RUB", "Корректировка", ""],
        # битая: невалидная сумма -> reject
        ["ДОК-0007", "17.03.2024 12:00:00", "ООО Кривой", "не_число", "RUB", "Поступление", ""],
        # битая: пустой контрагент -> reject
        ["ДОК-0008", "17.03.2024 13:00:00", "", "100,00", "RUB", "Поступление", ""],
    ]
    path = INPUT / "sales_1c.csv"
    with path.open("w", encoding="cp1251", newline="") as f:
        writer = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(headers)
        writer.writerows(rows)


def write_bank() -> None:
    """Банк: UTF-8 с BOM, многострочные ячейки."""
    INPUT.mkdir(parents=True, exist_ok=True)
    headers = ["tx_id", "timestamp", "counterparty", "debit", "credit", "currency", "memo"]
    multiline_memo = 'Перевод на оплату:\nдоговор № 42\nот 01.03.2024'
    rows: list[list[str]] = [
        ["TX-1001", "2024-03-15T14:30:00+03:00", "ACME Corp", "", "5000.00", "USD", "transfer in"],
        ["TX-1002", "2024-03-15T15:00:00+03:00", "Beta LLC", "1200.50", "", "USD", multiline_memo],
        ["TX-1003", "2024-03-16T09:15:00+03:00", "Gamma Inc", "", "750.25", "EUR", ""],
        ["TX-1004", "2024-03-16T12:00:00+03:00", "Delta Co", "3300.00", "", "USD", "wire payment"],
        ["TX-1005", "2024-03-17T08:45:00+00:00", "Epsilon Ltd", "", "10000.00", "GBP", "settlement"],
        # битая: и debit, и credit заполнены -> reject
        ["TX-1006", "2024-03-17T09:00:00+03:00", "Bad Co", "100.00", "200.00", "USD", "wrong row"],
        # битая: нет таймзоны -> reject
        ["TX-1007", "2024-03-17 10:00:00", "No TZ", "", "50.00", "USD", "tz missing"],
    ]
    path = INPUT / "bank_statement.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(headers)
        writer.writerows(rows)


def write_partner() -> None:
    """Партнёр: смешанные даты, отрицательные суммы, дубли."""
    INPUT.mkdir(parents=True, exist_ok=True)
    headers = ["id", "date", "party", "amount", "ccy", "note"]
    rows: list[list[str]] = [
        ["P-001", "Mar 15, 2024", "Acme Corp", "1500.00", "USD", "invoice 42"],
        ["P-002", "15/03/2024", "Beta LLC", "-300.50", "USD", "refund"],
        ["P-003", "Mar 16, 2024", "Gamma Inc", "200.00", "EUR", ""],
        # дубль P-001 -> игнор
        ["P-001", "Mar 15, 2024", "Acme Corp", "1500.00", "USD", "duplicate"],
        ["P-004", "17/03/2024", "Delta Co", "-450.00", "USD", ""],
        ["P-005", "Mar 18, 2024", "Epsilon Ltd", "10000.00", "GBP", "settlement"],
        # битая: пустой id -> reject
        ["", "Mar 19, 2024", "Bad Co", "100.00", "USD", "no id"],
        # битая: битая дата -> reject
        ["P-006", "garbage-date", "Zeta Inc", "50.00", "USD", "bad date"],
        # битая: битая сумма -> reject
        ["P-007", "Mar 19, 2024", "Eta Co", "not-a-number", "USD", "bad amount"],
    ]
    path = INPUT / "partner_export.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        writer.writerow(headers)
        writer.writerows(rows)


def generate_expected() -> None:
    """Прогнать solution на каждом файле и записать эталонные JSONL."""
    EXPECTED.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT))
    from solution.cli import parse_file

    pairs = [
        ("sales_1c.csv", "sales_1c.jsonl", "sales_1c.reject.jsonl"),
        ("bank_statement.csv", "bank_statement.jsonl", "bank_statement.reject.jsonl"),
        ("partner_export.csv", "partner_export.jsonl", "partner_export.reject.jsonl"),
    ]
    for inp, out, rej in pairs:
        stats = parse_file(INPUT / inp, EXPECTED / out, EXPECTED / rej)
        print(f"{inp}: {stats}")


if __name__ == "__main__":
    write_one_c()
    write_bank()
    write_partner()
    generate_expected()
    print("done.")
