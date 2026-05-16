"""Тесты Link-header parser."""
from __future__ import annotations

from github_client.pagination import parse_link_header


def test_empty_returns_empty_dict():
    assert parse_link_header(None) == {}
    assert parse_link_header("") == {}


def test_single_next():
    value = '<https://api.github.com/foo?page=2>; rel="next"'
    assert parse_link_header(value) == {"next": "https://api.github.com/foo?page=2"}


def test_next_and_last():
    value = (
        '<https://api.github.com/foo?page=2>; rel="next", '
        '<https://api.github.com/foo?page=42>; rel="last"'
    )
    assert parse_link_header(value) == {
        "next": "https://api.github.com/foo?page=2",
        "last": "https://api.github.com/foo?page=42",
    }


def test_with_prev_first_last():
    value = (
        '<https://api.github.com/foo?page=1>; rel="first", '
        '<https://api.github.com/foo?page=2>; rel="prev", '
        '<https://api.github.com/foo?page=4>; rel="next", '
        '<https://api.github.com/foo?page=42>; rel="last"'
    )
    parsed = parse_link_header(value)
    assert parsed["next"] == "https://api.github.com/foo?page=4"
    assert parsed["prev"] == "https://api.github.com/foo?page=2"
