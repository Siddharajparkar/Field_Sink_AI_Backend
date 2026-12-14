"""Rebuilding the fixtures from the dataset gives byte-identical files (deterministic, seeded source)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from scripts.seed.build_fixtures import build, parse_source_types
from scripts.seed.config import SeedConfig


def test_parse_source_types_handles_checks_and_multi_column_lines():
    sql = """CREATE TABLE svc.x (
      a text PRIMARY KEY, b int NOT NULL CHECK (b IN (1, 2)),
      c numeric(5,2), d boolean, e jsonb,
      PRIMARY KEY (a)
    );"""
    assert parse_source_types(sql) == {"svc.x": {"a": "text", "b": "int", "c": "numeric", "d": "boolean", "e": "jsonb"}}


def test_rebuild_is_identical(cfg, tmp_path):
    source = os.environ.get(cfg.raw["source"]["dir_env"])
    if not source:
        pytest.skip(f"{cfg.raw['source']['dir_env']} not set")
    tmp_cfg = SeedConfig(cfg.raw, tmp_path)
    roles = cfg.raw["demo_users"]["roles_fixture"]  # the Phase 0 role list the build reads
    (tmp_path / roles).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / roles).write_bytes((cfg.root / roles).read_bytes())
    build(tmp_cfg, Path(source))
    committed = sorted(p.relative_to(cfg.fixtures_dir) for p in cfg.fixtures_dir.rglob("*") if p.is_file())
    rebuilt = sorted(p.relative_to(tmp_cfg.fixtures_dir) for p in tmp_cfg.fixtures_dir.rglob("*") if p.is_file())
    assert committed == rebuilt
    for rel in committed:
        assert (cfg.fixtures_dir / rel).read_bytes() == (tmp_cfg.fixtures_dir / rel).read_bytes(), rel
