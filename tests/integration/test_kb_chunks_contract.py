"""Task 672: kb.chunks as the migrations build it against contract C2 (contracts/index_schema.json).

The ingestion repo has the matching test (tests/test_contract.py) on its pinned copy of the same block.
"""
import json
import re

import psycopg

from tests.integration.test_database import init_roles
from tests.support import ROOT, run_alembic

C2 = json.loads((ROOT / "contracts" / "index_schema.json").read_text(encoding="utf-8"))


def test_chunk_id_pattern_accepts_the_example_and_refuses_bad_ids():
    pattern = re.compile(C2["chunk_id"]["pattern"])
    assert pattern.match(C2["chunk_id"]["example"])
    for bad in ["a:b", "a:b:c", "a b:1:0", ":1:0", "a:1:0:1"]:
        assert not pattern.match(bad), bad


def test_migrated_chunks_table_has_the_contract_columns_and_indexes(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    with psycopg.connect(scratch_db) as conn:
        cols = dict(conn.execute("SELECT column_name, udt_name FROM information_schema.columns "
                                 "WHERE table_schema = 'kb' AND table_name = 'chunks'").fetchall())
        indexes = dict(conn.execute(
            "SELECT i.relname, am.amname FROM pg_class t JOIN pg_index x ON x.indrelid = t.oid "
            "JOIN pg_class i ON i.oid = x.indexrelid JOIN pg_am am ON am.oid = i.relam "
            "JOIN pg_namespace n ON n.oid = t.relnamespace "
            "WHERE n.nspname = 'kb' AND t.relname = 'chunks'").fetchall())
    assert set(cols) == set(C2["columns"])
    for name, spec in C2["columns"].items():
        assert cols[name] == spec["type"].split("(")[0], name
    for index in C2["indexes"]:
        assert indexes.get(index["name"]) == index["method"], index["name"]
    assert set(C2["ingestion_required_fields"]) <= set(cols)
