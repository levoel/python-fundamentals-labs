"""Тест CLI: парсер можно запустить из shell и он создаёт оба файла."""
from __future__ import annotations

from csv_parser.cli import main


def test_cli_creates_files(input_dir, tmp_path):
    out = tmp_path / "out.jsonl"
    rej = tmp_path / "rej.jsonl"
    rc = main(
        [
            "parse",
            str(input_dir / "sales_1c.csv"),
            "--out",
            str(out),
            "--reject",
            str(rej),
        ]
    )
    assert rc == 0
    assert out.exists() and out.stat().st_size > 0
    assert rej.exists()
