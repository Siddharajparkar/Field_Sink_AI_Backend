"""The Postgres versions of the stores, on a migrated scratch database."""
import psycopg
import pytest
from sqlalchemy import text

from app.core.audit.pg import PgAuditWriter
from app.core.config_service import PgConfigStore, build_config_service
from app.core.otp import OtpResult, OtpService, PgOtpStore
from app.db.session import make_engine
from app.providers.otp_delivery.fake import FakeOtpDelivery
from tests.support import ROOT, Clock, run_alembic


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
    svc.set("otp.max_attempts", 3, "admin", "test")
    svc.set("otp.max_attempts", 4, "admin")
    other = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(engine), PgAuditWriter(engine))
    assert other.get("otp.max_attempts") == 4 and other.version("otp.max_attempts") == 2  # second process
    with engine.connect() as conn:
        history = conn.execute(text("SELECT version FROM app.config_history ORDER BY version")).scalars().all()
        audit = conn.execute(text("SELECT action, actor FROM app.audit_log")).all()
    assert history == [1, 2]
    assert len(audit) == 2 and audit[0].action == "config.set"


def test_otp_on_postgres_stores_only_hash(engine):
    clock = Clock()
    config = build_config_service(str(ROOT / "config" / "registry.yaml"), PgConfigStore(engine),
                                  PgAuditWriter(engine), clock=clock.monotonic)
    config.set("otp.length", 6, "test")
    delivery = FakeOtpDelivery()
    svc = OtpService(PgOtpStore(engine), delivery, config, secret="s", now=clock.now)
    cid = svc.issue("+PLACEHOLDER-1", "signoff", wo_id="wo-1")
    code = delivery.last_code("+PLACEHOLDER-1")
    with engine.connect() as conn:
        row = conn.execute(text("SELECT code_hash, attempts FROM app.otp_challenges")).one()
    assert code not in row.code_hash and row.attempts == 0
    assert svc.verify(cid, "x" * 6) == OtpResult.WRONG
    assert svc.verify_latest("+PLACEHOLDER-1", "signoff", code, wo_id="wo-1") == OtpResult.OK
    assert svc.verify(cid, code) == OtpResult.ALREADY_USED
