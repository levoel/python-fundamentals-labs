"""Общие фикстуры тестов."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
INPUT_DIR = ROOT / "data" / "input"
EXPECTED_DIR = ROOT / "data" / "expected"


def _read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


@pytest.fixture
def input_dir() -> Path:
    return INPUT_DIR


@pytest.fixture
def expected_dir() -> Path:
    return EXPECTED_DIR


@pytest.fixture
def read_jsonl():
    return _read_jsonl


@pytest.fixture
def sort_by_txid():
    def _sort(items: list[dict]) -> list[dict]:
        return sorted(items, key=lambda x: x["transaction_id"])
    return _sort
