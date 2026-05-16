"""TODO: load(parquet_dir, repo, conn) -> dict[stats].

Похоже на LAB-03 load_file, только источник — Parquet:
1. read_table(parquet_dir)
2. фильтр по watermark
3. COPY в TEMP staging
4. INSERT ... ON CONFLICT DO UPDATE WHERE issues.updated_at < EXCLUDED.updated_at
5. UPDATE watermark
"""
from __future__ import annotations
