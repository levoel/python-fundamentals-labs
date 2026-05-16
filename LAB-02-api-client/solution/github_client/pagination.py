"""Парсер Link-header."""
from __future__ import annotations

import re

_LINK_RE = re.compile(r'<(?P<url>[^>]+)>\s*;\s*rel="(?P<rel>[^"]+)"')


def parse_link_header(value: str | None) -> dict[str, str]:
    """Распарсить Link-header GitHub-style в словарь rel -> url.

    Пример:
        '<.../foo?page=2>; rel="next", <.../foo?page=5>; rel="last"'
        -> {'next': '.../foo?page=2', 'last': '.../foo?page=5'}
    """
    if not value:
        return {}
    result: dict[str, str] = {}
    for match in _LINK_RE.finditer(value):
        result[match.group("rel")] = match.group("url")
    return result
