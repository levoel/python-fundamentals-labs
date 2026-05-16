"""Тесты GitHubClient с httpx.MockTransport — без реальной сети."""
from __future__ import annotations

from collections.abc import Iterable

import httpx
import pytest

from github_client.client import GitHubClient, NotFoundError


def _make_client(responses: Iterable[httpx.Response]) -> GitHubClient:
    responses_iter = iter(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        return next(responses_iter)

    httpx_client = httpx.Client(
        transport=httpx.MockTransport(handler),
        base_url="https://api.github.com",
        headers={"Accept": "application/vnd.github+json"},
    )
    # быстрые retry — без задержек
    return GitHubClient(
        client=httpx_client,
        retry_max_attempts=3,
        retry_wait_min=0.0,
        retry_wait_max=0.0,
    )


def test_single_page(make_issue_factory, make_response_factory):
    resp = make_response_factory(200, [make_issue_factory(1), make_issue_factory(2)])
    client = _make_client([resp])
    issues = list(client.list_issues("o", "r"))
    assert [i.number for i in issues] == [1, 2]


def test_pagination_two_pages(make_issue_factory, make_response_factory):
    page1 = make_response_factory(
        200,
        [make_issue_factory(1), make_issue_factory(2)],
        next_url="https://api.github.com/repos/o/r/issues?page=2",
    )
    page2 = make_response_factory(200, [make_issue_factory(3)])
    client = _make_client([page1, page2])
    issues = list(client.list_issues("o", "r"))
    assert [i.number for i in issues] == [1, 2, 3]


def test_pr_filtered_out(make_issue_factory, make_response_factory):
    resp = make_response_factory(
        200,
        [
            make_issue_factory(1),
            make_issue_factory(2, is_pr=True),
            make_issue_factory(3),
        ],
    )
    client = _make_client([resp])
    issues = list(client.list_issues("o", "r"))
    assert [i.number for i in issues] == [1, 3]


def test_404_raises_not_found(make_response_factory):
    resp = make_response_factory(404, {"message": "Not Found"})
    client = _make_client([resp])
    with pytest.raises(NotFoundError):
        list(client.list_issues("o", "nope"))


def test_500_retries_then_succeeds(make_issue_factory, make_response_factory):
    fails = [make_response_factory(500, {"error": "boom"})] * 2
    ok = make_response_factory(200, [make_issue_factory(7)])
    client = _make_client([*fails, ok])
    issues = list(client.list_issues("o", "r"))
    assert [i.number for i in issues] == [7]


def test_rate_limit_then_succeeds(make_issue_factory, make_response_factory):
    rate_limited = make_response_factory(
        429,
        {"message": "API rate limit exceeded"},
        extra_headers={"Retry-After": "0"},
    )
    ok = make_response_factory(200, [make_issue_factory(1)])
    client = _make_client([rate_limited, ok])
    issues = list(client.list_issues("o", "r"))
    assert [i.number for i in issues] == [1]
