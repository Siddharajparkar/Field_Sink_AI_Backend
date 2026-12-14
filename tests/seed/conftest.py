"""Shared helpers for the seed tests.

Fixture tests need nothing. Database tests use the throwaway PostgreSQL that the root tests/conftest.py starts
(pgserver, nothing to install), create their own `test_seed_*` database, apply the real migration and drop it.
They never touch the shared database.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import pytest

from scripts.seed.config import SeedConfig, load_config

REFERENCE_SCHEMA = Path(__file__).with_name("reference_schema.sql")


@pytest.fixture(scope="session")
def cfg() -> SeedConfig:
    return load_config()


@pytest.fixture(scope="session")
def fixtures(cfg: SeedConfig) -> dict[str, list[dict[str, Any]]]:
    """Every table of every fixture file, keyed by qualified table name."""
    out: dict[str, list[dict[str, Any]]] = {}
    for step in cfg.steps:
        data = json.loads((cfg.fixtures_dir / step.file).read_text(encoding="utf-8"))
        out.update({t: data[t] for t in step.order})
    return out


def need(fixtures: dict[str, list[dict[str, Any]]], *tables: str) -> None:
    """Skip a check until the seed step that brings these tables is in seed.toml (one pull request per task)."""
    missing = [t for t in tables if t not in fixtures]
    if missing:
        pytest.skip(f"not seeded yet (step not in seed.toml): {', '.join(missing)}")


@pytest.fixture(scope="session")
def ground_truth(cfg: SeedConfig) -> list[dict[str, Any]]:
    path = cfg.eval_dir / "ticket_ground_truth.json"
    if not path.exists():
        pytest.skip("eval/ticket_ground_truth.json comes with task 156")
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["eval.ticket_ground_truth"]


def reference_primary_keys() -> dict[str, list[str]]:
    sql = re.sub(r"--[^\n]*", "", REFERENCE_SCHEMA.read_text(encoding="utf-8"))
    out = {}
    for m in re.finditer(r"CREATE TABLE (\w+\.\w+) \((.*?)\n\);", sql, re.DOTALL):
        body = m.group(2)
        composite = re.search(r"PRIMARY KEY \(([^)]*)\)", body)
        if composite:
            out[m.group(1)] = [c.strip() for c in composite.group(1).split(",")]
        else:
            out[m.group(1)] = [re.search(r"(\w+) text PRIMARY KEY", body).group(1)]
    return out


def _phase0_schema(url: str) -> None:
    """The real schema: scripts/db_init.py, then the Alembic chain (what the shared database has)."""
    import psycopg

    from scripts import db_init
    from tests.support import run_alembic

    with psycopg.connect(url, autocommit=True) as conn:
        for stmt in db_init.statements({"app_rw": "test_only_x", "ingest_rw": "test_only_y"}):
            conn.execute(stmt)
    result = run_alembic(url, "upgrade", "head")
    assert result.returncode == 0, result.stderr


@pytest.fixture
def seed_db(admin_url) -> Iterator[Any]:
    """Factory: seed_db() -> URL of a new database with the real migration applied; dropped afterwards.

    Uses the throwaway PostgreSQL the root tests/conftest.py starts (pgserver, or TEST_DATABASE_URL).
    seed_db(migrate=False) gives an empty database.
    """
    import psycopg
    from psycopg import sql

    created: list[str] = []

    def create_db(migrate: bool = True) -> str:
        name = f"test_seed_{uuid.uuid4().hex[:10]}"
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        created.append(name)
        url = urlunsplit(urlsplit(admin_url)._replace(path=f"/{name}"))  # keeps ?host=... (socket) intact
        if migrate:
            _phase0_schema(url)
        return url

    yield create_db
    with psycopg.connect(admin_url, autocommit=True) as conn:
        for name in created:
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
