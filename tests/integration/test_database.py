import os
import re
import subprocess
import sys

import psycopg
import pytest

from scripts import db_init
from tests.support import ROOT, database_url_for_role, run_alembic

PLAN = (ROOT / "docs" / "plan" / "FieldServe_Master_Plan.md").read_text(encoding="utf-8")


def init_roles(url):
    with psycopg.connect(url, autocommit=True) as conn:
        for stmt in db_init.statements({r: "x" for r in db_init.ROLES}):
            conn.execute(stmt)


def tables(url):
    with psycopg.connect(url) as conn:
        rows = conn.execute(
            "SELECT table_schema, table_name FROM information_schema.tables "
            "WHERE table_schema IN ('svc','app','kb') AND table_name <> 'alembic_version'").fetchall()
    return {f"{s}.{t}" for s, t in rows}


def plan_tables():
    """Table names listed in Part 3.2 of the plan (svc.x, app.x, kb.x written in backticks)."""
    part = PLAN.split("## 3.2")[1].split("## 3.3")[0]
    names = set()
    for cell in re.findall(r"`((?:svc|app|kb)\.[a-z_]+)`", part):
        names.add(cell)
    names -= {"app.otp_challenges"}  # dropped by migration 0003: sign-off no longer uses one-time codes (D-043)
    return names


def test_upgrade_creates_every_plan_table_and_downgrade_removes_them(scratch_db):
    init_roles(scratch_db)
    r = run_alembic(scratch_db, "upgrade", "head")
    assert r.returncode == 0, r.stderr
    have = tables(scratch_db)
    missing = plan_tables() - have
    assert not missing, f"tables in the plan but not in the migration: {sorted(missing)}"
    r = run_alembic(scratch_db, "downgrade", "base")
    assert r.returncode == 0, r.stderr
    assert tables(scratch_db) == set()
    # and up again, to prove the chain is repeatable
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0


def test_pgvector_extension_and_same_schema_foreign_keys(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    with psycopg.connect(scratch_db) as conn:
        types = conn.execute(
            "SELECT table_schema, table_name, column_name, udt_name FROM information_schema.columns "
            "WHERE table_schema IN ('svc','app','kb')").fetchall()
        vector_columns = [t for t in types if t[3].lower() == "vector"]  # tsvector is not a vector column
        assert vector_columns == [("kb", "chunks", "embedding", "vector")]
        ext = conn.execute("SELECT extname FROM pg_extension").fetchall()
        assert ("vector",) in ext
        indexes = conn.execute(
            "SELECT indexdef FROM pg_indexes WHERE schemaname = 'kb' AND tablename = 'chunks'"
        ).fetchall()
        index_definitions = [index[0].lower() for index in indexes]
        assert any("using hnsw" in definition and "vector_cosine_ops" in definition
                   for definition in index_definitions)
        assert any("using gin" in definition and "(tsv)" in definition
                   for definition in index_definitions)
        fks = conn.execute(
            "SELECT n1.nspname, c1.relname, n2.nspname, c2.relname FROM pg_constraint k "
            "JOIN pg_class c1 ON c1.oid = k.conrelid JOIN pg_namespace n1 ON n1.oid = c1.relnamespace "
            "JOIN pg_class c2 ON c2.oid = k.confrelid JOIN pg_namespace n2 ON n2.oid = c2.relnamespace "
            "WHERE k.contype = 'f' AND n1.nspname IN ('svc','app','kb')").fetchall()
    assert fks, "expected foreign keys inside schemas"
    cross = [f for f in fks if f[0] != f[2]]
    assert not cross, f"foreign key across schemas: {cross}"


def test_pgvector_and_keyword_search_return_the_inserted_chunk(scratch_db):
    init_roles(scratch_db)
    result = run_alembic(scratch_db, "upgrade", "head")
    assert result.returncode == 0, result.stderr

    vector = [1.0] + [0.0] * 1535
    vector_literal = "[" + ",".join(str(value) for value in vector) + "]"
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        conn.execute(
            "INSERT INTO kb.documents (doc_id, doc_type, status) "
            "VALUES ('doc-1', 'manual', 'active')"
        )
        conn.execute(
            "INSERT INTO kb.chunks "
            "(chunk_id, doc_id, section_ref, chunk_text, embedding, content_hash, acl_role, product_id) "
            "VALUES ('doc-1:1:0', 'doc-1', '1', 'pump failure repair', "
            "%s::public.vector, 'hash-1', 'engineer', 'model-1')",
            (vector_literal,),
        )
        vector_hit = conn.execute(
            "SELECT chunk_id FROM kb.chunks "
            "ORDER BY embedding <=> %s::public.vector LIMIT 1",
            (vector_literal,),
        ).fetchone()
        keyword_hit = conn.execute(
            "SELECT chunk_id FROM kb.chunks "
            "WHERE tsv @@ plainto_tsquery('simple', 'pump failure')"
        ).fetchone()

    assert vector_hit == ("doc-1:1:0",)
    assert keyword_hit == ("doc-1:1:0",)


def test_status_check_blocks_invented_values(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        conn.execute("INSERT INTO app.resolved_cases (case_id, fingerprint, status) VALUES ('c1','f1','active')")
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("INSERT INTO app.resolved_cases (case_id, fingerprint, status) VALUES ('c2','f2','approved')")


def test_role_grants(scratch_db):
    """P0.2 check: app cannot write kb.*; ingest can; ingest cannot touch svc or app; agent only reads and traces."""
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    def url(role):
        return database_url_for_role(scratch_db, role)

    ins_doc = "INSERT INTO kb.documents (doc_id, doc_type, status) VALUES ('d1','manual','active')"
    with psycopg.connect(url("app"), autocommit=True) as conn:
        conn.execute("SELECT set_config('app.role', 'system', false)")
        conn.execute("INSERT INTO svc.customers (customer_id, name) VALUES ('c1','x')")
        conn.execute("SELECT * FROM kb.documents")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(ins_doc)
    with psycopg.connect(url("ingest"), autocommit=True) as conn:
        conn.execute(ins_doc)
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SELECT * FROM svc.customers")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SELECT * FROM app.users")
    with psycopg.connect(url("agent"), autocommit=True) as conn:
        conn.execute("SELECT set_config('app.role', 'system', false)")
        conn.execute("SELECT * FROM svc.customers")
        conn.execute("INSERT INTO app.agent_runs (run_id, graph, status) VALUES ('r1', 'triage', 'running')")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("INSERT INTO svc.customers (customer_id, name) VALUES ('c2','y')")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SELECT * FROM app.users")


def test_migrator_login_runs_the_migrations(scratch_db):
    """The runbook runs Alembic as migrator, not as admin (docs/SETUP.md)."""
    init_roles(scratch_db)
    r = run_alembic(database_url_for_role(scratch_db, "migrator"), "upgrade", "head")
    assert r.returncode == 0, r.stderr
    assert "kb.chunks" in tables(scratch_db)


@pytest.mark.parametrize("role", ["app", "agent", "worker", "ingest"])
def test_only_migrator_may_create_schemas(scratch_db, role):
    init_roles(scratch_db)
    url = database_url_for_role(scratch_db, role)
    with psycopg.connect(url, autocommit=True) as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute("CREATE SCHEMA not_allowed")


def test_vector_extension_is_enabled_by_db_init(scratch_db):
    init_roles(scratch_db)
    with psycopg.connect(scratch_db) as conn:
        assert ("vector",) in conn.execute("SELECT extname FROM pg_extension").fetchall()


def test_db_init_refuses_to_run_without_environment():
    drop = {"ADMIN_DATABASE_URL", *(db_init.password_var(r) for r in db_init.ROLES)}
    env = {k: v for k, v in os.environ.items() if k not in drop}
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "db_init.py")], capture_output=True, text=True,
                       env=env, check=False)
    assert r.returncode == 1
    assert "ADMIN_DATABASE_URL" in r.stderr


def test_every_table_has_a_primary_key_and_link_tables_have_composite_keys(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    with psycopg.connect(scratch_db) as conn:
        no_pk = conn.execute(
            "SELECT t.table_schema, t.table_name FROM information_schema.tables t "
            "WHERE t.table_schema IN ('svc','app','kb') AND t.table_name <> 'alembic_version' AND NOT EXISTS ("
            "SELECT 1 FROM information_schema.table_constraints c WHERE c.table_schema = t.table_schema "
            "AND c.table_name = t.table_name AND c.constraint_type = 'PRIMARY KEY')").fetchall()
        assert not no_pk, f"tables without a primary key: {no_pk}"
        cols = conn.execute(
            "SELECT count(*) FROM information_schema.key_column_usage k JOIN information_schema.table_constraints c "
            "ON c.constraint_name = k.constraint_name AND c.table_schema = k.table_schema "
            "WHERE c.constraint_type = 'PRIMARY KEY' AND k.table_schema = 'svc' AND k.table_name = 'stock'").fetchone()[0]
    assert cols == 2
