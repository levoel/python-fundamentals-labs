"""Тесты парсеров — сверяют выход с эталонным JSONL."""
from __future__ import annotations

import pytest

from csv_parser.cli import parse_file


@pytest.mark.parametrize(
    "fname",
    ["sales_1c.csv", "bank_statement.csv", "partner_export.csv"],
)
def test_parse_matches_expected(
    fname, input_dir, expected_dir, tmp_path, read_jsonl, sort_by_txid
):
    out = tmp_path / "out.jsonl"
    rej = tmp_path / "rej.jsonl"
    parse_file(input_dir / fname, out, rej)

    actual = sort_by_txid(read_jsonl(out))
    expected = sort_by_txid(read_jsonl(expected_dir / fname.replace(".csv", ".jsonl")))
    assert actual == expected


@pytest.mark.parametrize(
    ("fname", "expected_ok", "expected_rejected"),
    [
        ("sales_1c.csv", 5, 3),
        ("bank_statement.csv", 5, 2),
        ("partner_export.csv", 5, 3),
    ],
)
def test_counts(fname, expected_ok, expected_rejected, input_dir, tmp_path):
    out = tmp_path / "out.jsonl"
    rej = tmp_path / "rej.jsonl"
    stats = parse_file(input_dir / fname, out, rej)
    assert stats["ok"] == expected_ok
    assert stats["rejected"] == expected_rejected
