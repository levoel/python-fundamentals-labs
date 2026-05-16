"""CLI: uv run github-fetch owner/repo --out file.jsonl --state open|closed|all.

TODO:
- argparse для аргументов.
- собрать settings.
- создать GitHubClient, итерировать issues, писать в JSONL.
- логировать прогресс через structlog.
"""
from __future__ import annotations


def main() -> int:
    raise NotImplementedError
