"""End-to-end интеграционный тест: моки HTTP + реальный Postgres."""
from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from etl.client import GitHubClient
from etl.extract import extract_pages
from etl.land import land
from etl.load import load
from etl.settings import Settings
from etl.transform import transform

pytestmark = pytest.mark.integration


def test_full_pipeline(conn, tmp_path: Path, make_issue_factory, mock_pages):
    pages = [
        [make_issue_factory(1), make_issue_factory(2)],
        [make_issue_factory(3, is_pr=True), make_issue_factory(4)],
    ]
    transport = mock_pages(pages)
    httpx_client = httpx.Client(
        transport=transport, base_url="https://api.github.com"
    )
    gh = GitHubClient(client=httpx_client, retry_wait_min=0.0, retry_wait_max=0.0)
    settings = Settings(data_dir=tmp_path)

    # extract → land
    pages_iter = extract_pages("o/r", "open", settings, client=gh)
    raw_dir = land(pages_iter, settings.data_dir, "o/r")

    # transform
    parquet_dir = settings.data_dir / "parquet" / "o__r"
    transform(raw_dir, parquet_dir, "o/r")

    # load
    stats = load(conn, "o/r", parquet_dir)

    # Из 4 элементов один — PR. Должно остаться 3.
    assert stats["read"] == 3
    assert stats["upserted"] == 3

    # Повторим — идемпотентность
    stats2 = load(conn, "o/r", parquet_dir)
    assert stats2["upserted"] == 0
