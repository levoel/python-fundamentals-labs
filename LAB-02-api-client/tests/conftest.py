"""Общие фикстуры."""
from __future__ import annotations

from datetime import datetime, timezone

import httpx
import pytest


def make_issue(num: int, *, is_pr: bool = False) -> dict:
    raw = {
        "id": 1000 + num,
        "number": num,
        "title": f"Issue #{num}",
        "state": "open",
        "user": {"id": 42, "login": "alice"},
        "labels": [],
        "created_at": datetime(2024, 3, 1, tzinfo=timezone.utc).isoformat(),
        "updated_at": datetime(2024, 3, 2, tzinfo=timezone.utc).isoformat(),
        "closed_at": None,
        "body": "hello",
        "html_url": f"https://github.com/o/r/issues/{num}",
    }
    if is_pr:
        raw["pull_request"] = {"url": "..."}
    return raw


@pytest.fixture
def make_issue_factory():
    return make_issue


def make_response(
    status: int,
    body: object = None,
    *,
    next_url: str | None = None,
    extra_headers: dict[str, str] | None = None,
) -> httpx.Response:
    headers: dict[str, str] = {}
    if next_url:
        headers["Link"] = f'<{next_url}>; rel="next"'
    if extra_headers:
        headers.update(extra_headers)
    return httpx.Response(status, json=body, headers=headers)


@pytest.fixture
def make_response_factory():
    return make_response
