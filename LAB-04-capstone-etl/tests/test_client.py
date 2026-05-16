"""Тесты GitHubClient — без сети."""
from __future__ import annotations

import httpx

from etl.client import GitHubClient, parse_link_header


def test_parse_link_header_basic():
    v = '<https://api.github.com/foo?page=2>; rel="next", <https://api.github.com/foo?page=3>; rel="last"'
    assert parse_link_header(v) == {
        "next": "https://api.github.com/foo?page=2",
        "last": "https://api.github.com/foo?page=3",
    }


def test_parse_link_header_empty():
    assert parse_link_header(None) == {}
    assert parse_link_header("") == {}


def test_iter_pages_two_pages(make_issue_factory, mock_pages):
    transport = mock_pages(
        [
            [make_issue_factory(1), make_issue_factory(2)],
            [make_issue_factory(3)],
        ]
    )
    client = httpx.Client(transport=transport, base_url="https://api.github.com")
    gh = GitHubClient(client=client, retry_wait_min=0.0, retry_wait_max=0.0)
    pages = list(gh.iter_pages("o", "r"))
    assert len(pages) == 2
    assert sum(len(p) for p in pages) == 3
