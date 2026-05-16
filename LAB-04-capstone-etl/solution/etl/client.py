"""GitHub Issues API client (как в LAB-02)."""
from __future__ import annotations

import re
import time
from collections.abc import Iterator
from types import TracebackType
from typing import Any, Literal, Self

import httpx
import structlog
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

log = structlog.get_logger("etl.client")

_LINK_RE = re.compile(r'<(?P<url>[^>]+)>\s*;\s*rel="(?P<rel>[^"]+)"')


def parse_link_header(value: str | None) -> dict[str, str]:
    if not value:
        return {}
    return {m.group("rel"): m.group("url") for m in _LINK_RE.finditer(value)}


class GitHubError(Exception):
    pass


class TransientHTTPError(GitHubError):
    pass


class NotFoundError(GitHubError):
    pass


class GitHubClient:
    def __init__(
        self,
        token: str | None = None,
        base_url: str = "https://api.github.com",
        per_page: int = 100,
        retry_max_attempts: int = 5,
        retry_backoff_base: float = 2.0,
        retry_wait_min: float = 1.0,
        retry_wait_max: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "python01-lab04/0.1",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = client or httpx.Client(base_url=base_url, headers=headers, timeout=30.0)
        self._per_page = per_page
        self._retry = Retrying(
            retry=retry_if_exception_type((httpx.TransportError, TransientHTTPError)),
            stop=stop_after_attempt(retry_max_attempts),
            wait=wait_exponential(
                multiplier=retry_backoff_base, min=retry_wait_min, max=retry_wait_max
            ),
            reraise=True,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._client.close()

    def _get(self, url: str, params: dict[str, object] | None) -> httpx.Response:
        while True:
            response = self._client.get(url, params=params)
            if response.status_code == 404:
                raise NotFoundError(f"404: {url}")
            if response.status_code == 429 or (
                response.status_code == 403
                and response.headers.get("X-RateLimit-Remaining") == "0"
            ):
                wait = self._rate_limit_wait(response)
                log.warning("rate_limited", sleep_seconds=wait, url=url)
                time.sleep(wait)
                continue
            if 500 <= response.status_code < 600:
                raise TransientHTTPError(f"{response.status_code} {url}")
            if response.status_code >= 400:
                raise GitHubError(f"{response.status_code} {url}: {response.text[:200]}")
            return response

    @staticmethod
    def _rate_limit_wait(response: httpx.Response) -> float:
        retry_after = response.headers.get("Retry-After")
        if retry_after is not None:
            try:
                return max(0.0, float(retry_after))
            except ValueError:
                pass
        reset = response.headers.get("X-RateLimit-Reset")
        if reset is not None:
            try:
                return max(0.0, float(reset) - time.time())
            except ValueError:
                pass
        return 1.0

    def iter_pages(
        self,
        owner: str,
        repo: str,
        state: Literal["open", "closed", "all"] = "open",
    ) -> Iterator[list[dict[str, Any]]]:
        """Стримит страницы целиком (для land-стадии)."""
        url: str | None = f"/repos/{owner}/{repo}/issues"
        params: dict[str, object] | None = {"state": state, "per_page": self._per_page}
        while url is not None:
            response = self._retry(self._get, url, params)
            items = response.json()
            if not isinstance(items, list):
                raise GitHubError(f"expected list, got {type(items).__name__}")
            yield items
            links = parse_link_header(response.headers.get("Link"))
            url = links.get("next")
            params = None
