"""Тест миграций."""
from __future__ import annotations

import pytest

from etl_postgres.migrate import apply_migrations

pytestmark = pytest.mark.integration


def test_migrate_idempotent(conn, settings):
    from pathlib import Path
    migrations = Path(__file__).parent.parent / "migrations"
    # повторный запуск миграций ничего не делает (всё уже применено в conftest)
    applied = apply_migrations(conn, migrations)
    assert applied == []
