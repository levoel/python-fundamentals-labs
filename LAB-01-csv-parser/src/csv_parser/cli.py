"""CLI entry point.

Использование:
    uv run csv-parser parse <input.csv> --out <output.jsonl> --reject <reject.jsonl>

TODO: реализуй main() — должен:
1. Прочитать аргументы.
2. Определить источник через detect.detect_source.
3. Запустить соответствующий parser.iter_records.
4. Записать валидные записи в --out (по одному JSON на строку).
5. Записать битые строки в --reject.
6. Напечатать статистику.
"""
from __future__ import annotations


def main() -> int:
    raise NotImplementedError
