"""GitHubClient — клиент к GitHub Issues API.

TODO:
- __init__ принимает token (опционально), base_url, httpx.Client (опционально для DI).
- list_issues(owner, repo, state='open') -> Iterator[Issue] — стримит все.
- внутри: retry на 5xx и network errors (tenacity).
- rate-limit (403 с X-RateLimit-Remaining: 0 или 429): прочитать Retry-After, поспать, повторить.
- support context manager (__enter__/__exit__).
"""
from __future__ import annotations


class GitHubClient:
    """Клиент для пагинированного чтения issues."""

    def __init__(self, token: str | None = None, base_url: str = "https://api.github.com") -> None:
        raise NotImplementedError
