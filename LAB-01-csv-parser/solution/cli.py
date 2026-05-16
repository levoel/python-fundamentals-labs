"""CLI entry point — эталон."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

from solution.detect import detect_source
from solution.models import RejectedRow, SaleRecord
from solution.parsers import bank, one_c, partner

log = logging.getLogger("csv_parser")

PARSERS = {
    "1c": one_c.iter_records,
    "bank": bank.iter_records,
    "partner": partner.iter_records,
}


def _default(o: Any) -> Any:
    if isinstance(o, Decimal):
        return str(o)
    raise TypeError(f"not serializable: {type(o)}")


def parse_file(input_path: Path, out_path: Path, reject_path: Path) -> dict[str, int]:
    src = detect_source(input_path)
    fn = PARSERS[src]
    ok = 0
    rejected = 0
    out_path.parent.mkdir(parents=True, exist_ok=True)
    reject_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8") as fo, reject_path.open(
        "w", encoding="utf-8"
    ) as fr:
        for rec in fn(input_path):
            if isinstance(rec, SaleRecord):
                json.dump(
                    rec.model_dump(mode="json"),
                    fo,
                    ensure_ascii=False,
                    default=_default,
                )
                fo.write("\n")
                ok += 1
            elif isinstance(rec, RejectedRow):
                json.dump(rec.model_dump(), fr, ensure_ascii=False, default=_default)
                fr.write("\n")
                rejected += 1

    return {"ok": ok, "rejected": rejected, "total": ok + rejected, "source": src}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="csv-parser")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("parse")
    p.add_argument("input", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--reject", type=Path, required=True)
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")

    stats = parse_file(args.input, args.out, args.reject)
    log.info(
        "file=%s source=%s rows_total=%d rows_ok=%d rows_rejected=%d",
        args.input,
        stats["source"],
        stats["total"],
        stats["ok"],
        stats["rejected"],
    )
    log.info("output=%s", args.out)
    log.info("rejects=%s", args.reject)
    return 0


if __name__ == "__main__":
    sys.exit(main())
