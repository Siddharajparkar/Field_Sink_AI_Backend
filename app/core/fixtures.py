"""Shared helpers for answering from the fixtures (C7) and for paging."""
import json
from functools import lru_cache
from pathlib import Path

from fastapi import Query

FIXTURES_DIR = Path(__file__).resolve().parents[2] / "fixtures"
NOW = "2026-11-29T00:00:00Z"


@lru_cache
def _read(name: str) -> str:
    return (FIXTURES_DIR / f"{name}.json").read_text(encoding="utf-8")


def load(name: str) -> list[dict]:
    """A fresh copy every call, so a handler can change it safely."""
    return json.loads(_read(name))


def paginate(items: list, limit: int, cursor: str | None) -> dict:
    """Page = {items, next_cursor}. The cursor is just the next offset as text."""
    start = int(cursor) if cursor and cursor.isdigit() else 0
    chunk = items[start:start + limit]
    more = start + limit < len(items)
    return {"items": chunk, "next_cursor": str(start + limit) if more else None}


def limit_param(limit: int = Query(20, ge=1, le=100)) -> int:
    return limit


def cursor_param(cursor: str | None = Query(None)) -> str | None:
    return cursor
