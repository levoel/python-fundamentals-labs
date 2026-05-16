"""Простой раннер SQL-миграций.

TODO:
- создай таблицу schema_migrations (version TEXT PRIMARY KEY).
- читай migrations/*.sql в алфавитном порядке.
- применяй те, которых ещё нет в schema_migrations.
- в одной транзакции на файл.
"""
from __future__ import annotations

from pathlib import Path


def apply_migrations(conn: object, migrations_dir: Path) -> list[str]:
    """Применить все pending миграции. Вернуть список applied."""
    raise NotImplementedError
