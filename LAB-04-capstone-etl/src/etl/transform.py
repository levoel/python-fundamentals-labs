"""TODO: transform(raw_dir) -> Path (директория Parquet).

- читать все JSONL.gz из raw_dir.
- фильтровать PR (наличие поля 'pull_request').
- нормализовать labels (list[dict] -> list[str]).
- привести даты к UTC.
- посчитать event_date = updated_at.dt.date.
- pq.write_to_dataset(table, root_path=parquet_dir, partition_cols=['event_date']).
"""
from __future__ import annotations
