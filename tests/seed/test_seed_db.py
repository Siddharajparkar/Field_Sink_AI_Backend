"""Seed a throwaway database built by the real migration (0001): counts match, a second run changes nothing."""

from __future__ import annotations

import psycopg
import pytest

from scripts.seed.loader import SeedError
from scripts.seed.run import run


def _count(url: str, table: str) -> int:
    with psycopg.connect(url) as conn:
        return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def _exists(url: str, table: str) -> bool:
    with psycopg.connect(url) as conn:
        return conn.execute("SELECT to_regclass(%s) IS NOT NULL", (table,)).fetchone()[0]


def test_seed_twice_is_idempotent(cfg, seed_db, monkeypatch):
    monkeypatch.setenv(cfg.raw["demo_users"]["password_env"], "test_only_password")
    url = seed_db()

    first = run(cfg=cfg, url=url, quiet=True)
    for step in first.values():
        for r in step:
            assert r.skipped_table or (r.inserted == r.rows and r.updated == 0), r
    seeded = {t for s in cfg.steps for t in s.order}
    for table, expected in cfg.raw["expected_counts"].items():
        if table in seeded and _exists(url, table):  # optional detail tables are not in 0001 yet
            assert _count(url, table) == expected, table

    with psycopg.connect(url) as conn:
        hashes = dict(conn.execute("SELECT user_id, password_hash FROM app.users").fetchall())

    second = run(cfg=cfg, url=url, quiet=True)
    for step in second.values():
        for r in step:
            assert (r.inserted, r.updated) == (0, 0), r

    with psycopg.connect(url) as conn:
        assert dict(conn.execute("SELECT user_id, password_hash FROM app.users").fetchall()) == hashes
        staff = conn.execute("SELECT count(*) FROM app.users WHERE role <> 'customer' AND password_hash IS NULL")
        assert staff.fetchone()[0] == 0
        customers = conn.execute("SELECT count(*) FROM app.users WHERE role = 'customer' AND password_hash IS NOT NULL")
        assert customers.fetchone()[0] == 0


def test_every_required_table_is_in_the_migration(cfg, seed_db):
    url = seed_db()
    for step in cfg.steps:
        for table in step.required:
            assert _exists(url, table), f"{table} (step {step.name}) is not in the migration"


def test_rerun_repairs_a_changed_row(cfg, seed_db):
    url = seed_db()
    run(["catalogue"], cfg=cfg, url=url, quiet=True)
    with psycopg.connect(url) as conn:
        conn.execute("UPDATE svc.parts SET unit_cost = 0 WHERE part_id = (SELECT min(part_id) FROM svc.parts)")
    result = run(["catalogue"], cfg=cfg, url=url, quiet=True)["catalogue"]
    parts = next(r for r in result if r.table == "svc.parts")
    assert (parts.inserted, parts.updated) == (0, 1)


def test_missing_optional_table_and_column_are_skipped(cfg, seed_db):
    url = seed_db()
    with psycopg.connect(url) as conn:
        conn.execute("ALTER TABLE svc.parts DROP COLUMN name")
    result = {r.table: r for r in run(["catalogue"], cfg=cfg, url=url, quiet=True)["catalogue"]}
    assert result["svc.root_cause_procedures"].skipped_table  # optional, not in 0001
    assert "name" in result["svc.parts"].skipped_columns
    assert _count(url, "svc.parts") == cfg.raw["expected_counts"]["svc.parts"]


def test_strict_mode_and_missing_required_table_fail(cfg, seed_db):
    url = seed_db()
    strict_raw = {**cfg.raw, "database": {**cfg.raw["database"], "strict_columns": True}}
    strict_cfg = type(cfg)(strict_raw, cfg.root)
    with pytest.raises(SeedError, match="manufacturer"):  # 0001 has no svc.parts.manufacturer column
        run(["catalogue"], cfg=strict_cfg, url=url, quiet=True)
    assert _count(url, "svc.product_models") == 0  # the failed step rolled back

    empty = seed_db(migrate=False)
    with pytest.raises(SeedError, match="does not exist"):
        run(["catalogue"], cfg=cfg, url=empty, quiet=True)


def test_dry_run_writes_nothing(cfg, seed_db):
    url = seed_db()
    run(cfg=cfg, url=url, quiet=True, dry_run=True)
    assert _count(url, "svc.assets") == 0
