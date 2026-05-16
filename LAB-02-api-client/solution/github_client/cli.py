"""CLI: github-fetch owner/repo --out file.jsonl --state open."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import structlog

from solution.github_client.client import GitHubClient, NotFoundError
from solution.github_client.settings import Settings


def _configure_logging(level: str) -> None:
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO))
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="github-fetch")
    parser.add_argument("repo", help="owner/repo")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--state", choices=("open", "closed", "all"), default="open")
    args = parser.parse_args(argv)

    settings = Settings()
    _configure_logging(settings.log_level)
    log = structlog.get_logger("cli")

    try:
        owner, repo = args.repo.split("/", 1)
    except ValueError:
        print(f"repo must be in 'owner/repo' format, got {args.repo!r}", file=sys.stderr)
        return 2

    args.out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    try:
        with GitHubClient(
            token=settings.github_token,
            base_url=settings.github_base_url,
            per_page=settings.per_page,
            retry_max_attempts=settings.retry_max_attempts,
            retry_backoff_base=settings.retry_backoff_base,
        ) as gh, args.out.open("w", encoding="utf-8") as fo:
            for issue in gh.list_issues(owner, repo, state=args.state):
                json.dump(issue.model_dump(mode="json"), fo, ensure_ascii=False, default=str)
                fo.write("\n")
                count += 1
    except NotFoundError:
        log.error("repo_not_found", repo=args.repo)
        return 1

    log.info("done", repo=args.repo, state=args.state, written=count, out=str(args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
