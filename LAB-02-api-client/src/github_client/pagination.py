"""Парсер Link-header и обёртка-генератор над постраничным запросом.

TODO: реализуй parse_link_header(value: str) -> dict[str, str].
Пример входа:
    '<https://api.github.com/foo?page=2>; rel="next", <https://api.github.com/foo?page=5>; rel="last"'
Пример выхода:
    {'next': 'https://api.github.com/foo?page=2',
     'last': 'https://api.github.com/foo?page=5'}
"""
from __future__ import annotations


def parse_link_header(value: str | None) -> dict[str, str]:
    """Распарсить Link-header GitHub-style в словарь rel -> url."""
    raise NotImplementedError
