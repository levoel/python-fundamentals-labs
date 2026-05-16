"""CLI: etl <subcommand>."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg

from solution.etl.extract import extract_pages
from solution.etl.land import land, land_raw_dir
from solution.etl.load import load
from solution.etl.logging_config import configure, pipeline_logger
from solution.etl.migrate import apply_migrations
from solution.etl.pipeline import run_pipeline
from solution.etl.settings import Settings
from solution.etl.transform import transform

MIGRATIONS = Path(__file__).resolve().parent.parent.parent / "migrations"


def _connect(settings: Settings) -> psycopg.Connection:
    return psycopg.connect(settings.dsn())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="etl")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("migrate")

    p_run = sub.add_parser("run")
    p_run.add_argument("repo")
    p_run.add_argument("--state", choices=("open", "closed", "all"), default="open")

    p_ext = sub.add_parser("extract")
    p_ext.add_argument("repo")
    p_ext.add_argument("--state", choices=("open", "closed", "all"), default="open")

    p_land = sub.add_parser("land")
    p_land.add_argument("repo")
    p_land.add_argument("--state", choices=("open", "closed", "all"), default="open")

    p_tr = sub.add_parser("transform")
    p_tr.add_argument("repo")

    p_load = sub.add_parser("load")
    p_load.add_argument("repo")

    p_stats = sub.add_parser("stats")
    p_stats.add_argument("repo")

    args = parser.parse_args(argv)
    settings = Settings()
    configure(settings.log_level)

    if args.cmd == "migrate":
        with _connect(settings) as conn:
            applied = apply_migrations(conn, MIGRATIONS)
        print(f"applied: {applied}")
        return 0

    if args.cmd == "run":
        run_pipeline(args.repo, state=args.state, settings=settings)
        return 0

    if args.cmd in ("extract", "land"):
        # extract выводит данные не на stdout, потому extract+land — это одно действие
        pages = extract_pages(args.repo, args.state, settings)
        land(pages, settings.data_dir, args.repo)
        return 0

    if args.cmd == "transform":
        raw_dir = land_raw_dir(settings.data_dir, args.repo)
        parquet_dir = settings.data_dir / "parquet" / args.repo.replace("/", "__")
        transform(raw_dir, parquet_dir, args.repo)
        return 0

    if args.cmd == "load":
        parquet_dir = settings.data_dir / "parquet" / args.repo.replace("/", "__")
        with _connect(settings) as conn:
            load(conn, args.repo, parquet_dir)
        return 0

    if args.cmd == "stats":
        log = pipeline_logger(args.repo)
        with _connect(settings) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM issues WHERE repo = %s", (args.repo,))
            rows = cur.fetchone()[0]
            cur.execute(
                "SELECT last_updated_at, last_run_at FROM etl_watermark WHERE repo = %s",
                (args.repo,),
            )
            wm = cur.fetchone()
        if wm is None:
            log.info("stats", rows=rows, watermark=None)
            print(f"repo={args.repo} rows={rows} watermark=<none>")
        else:
            print(
                f"repo={args.repo} rows={rows} "
                f"last_updated_at={wm[0].isoformat()} "
                f"last_run_at={wm[1].isoformat()}"
            )
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
