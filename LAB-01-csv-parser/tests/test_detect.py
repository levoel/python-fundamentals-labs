"""Тесты автодетекта источника."""
from __future__ import annotations

import pytest

from csv_parser.detect import detect_source


def test_detect_one_c(input_dir):
    assert detect_source(input_dir / "sales_1c.csv") == "1c"


def test_detect_bank(input_dir):
    assert detect_source(input_dir / "bank_statement.csv") == "bank"


def test_detect_partner(input_dir):
    assert detect_source(input_dir / "partner_export.csv") == "partner"


def test_detect_unknown(tmp_path):
    p = tmp_path / "weird.csv"
    p.write_text("foo,bar,baz\n1,2,3\n", encoding="utf-8")
    with pytest.raises(ValueError):
        detect_source(p)
