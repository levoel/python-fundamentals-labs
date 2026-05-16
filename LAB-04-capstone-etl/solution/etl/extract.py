"""Extract: тонкая обёртка над client.iter_pages."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Literal

from solution.etl.client import GitHubClient
from solution.etl.settings import Settings


def extract_pages(
    repo: str,
    state: Literal["open", "closed", "all"],
    settings: Settings,
    client: GitHubClient | None = None,
) -> Iterator[list[dict[str, Any]]]:
    owner, repo_name = repo.split("/", 1)
    if client is None:
        with GitHubClient(
            token=settings.github_token,
            base_url=settings.github_base_url,
            per_page=settings.per_page,
            retry_max_attempts=settings.retry_max_attempts,
            retry_backoff_base=settings.retry_backoff_base,
        ) as gh:
            yield from gh.iter_pages(owner, repo_name, state=state)
    else:
        yield from client.iter_pages(owner, repo_name, state=state)
