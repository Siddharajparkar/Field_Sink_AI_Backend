"""The Postgres versions of the stores, on a migrated scratch database."""
import psycopg
import pytest
from sqlalchemy import text

from app.core.audit.pg import PgAuditWriter
from app.core.config_service import PgConfigStore, build_config_service
from app.db.session import make_engine
from tests.support import ROOT, run_alembic


@pytest.fixture
def engine(scratch_db):
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS app")
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    eng = make_engine(scratch_db)
    yield eng
    eng.dispose()


def test_config_service_on_postgres_versions_history_and_audit(engine):
    svc = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(engine), PgAuditWriter(engine))
    svc.set("auth.lockout_attempts", 3, "admin", "test")
    svc.set("auth.lockout_attempts", 4, "admin")
    other = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(engine), PgAuditWriter(engine))
    assert other.get("auth.lockout_attempts") == 4 and other.version("auth.lockout_attempts") == 2  # second process
    with engine.connect() as conn:
        history = conn.execute(text("SELECT version FROM app.config_history ORDER BY version")).scalars().all()
        audit = conn.execute(text("SELECT action, actor FROM app.audit_log")).all()
    assert history == [1, 2]
    assert len(audit) == 2 and audit[0].action == "config.set"
