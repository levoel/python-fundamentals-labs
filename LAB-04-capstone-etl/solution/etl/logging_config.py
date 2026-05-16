"""Настройка structlog с привязкой pipeline_id."""
from __future__ import annotations

import logging
import uuid

import structlog


def configure(level: str = "INFO", *, json: bool = False) -> None:
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO))
    renderer = (
        structlog.processors.JSONRenderer()
        if json
        else structlog.processors.KeyValueRenderer()
    )
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            renderer,
        ],
    )


def pipeline_logger(repo: str) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger("etl").bind(
        pipeline_id=uuid.uuid4().hex[:8],
        repo=repo,
    )
