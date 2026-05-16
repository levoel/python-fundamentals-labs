"""TODO: extract(repo, state) -> Iterator[list[dict]].

Стримит ответы клиента постранично — каждая страница как list[dict].
Это нужно, чтобы land мог сохранять файлы постранично, не загружая всё в память.
"""
from __future__ import annotations
