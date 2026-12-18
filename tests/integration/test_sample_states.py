"""The sample tickets are spread over the life cycle with certified, not double-booked engineers."""
import psycopg
from sqlalchemy import create_engine, text

from scripts import db_init
from scripts.seed import sample_states
from scripts.seed.run import run
from tests.support import run_alembic


def test_sample_tickets_get_states_engineers_and_no_overlaps(scratch_db):
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for statement in db_init.statements({role: "test_only_x" for role in db_init.ROLES}):
            conn.execute(statement)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    run(url=scratch_db, quiet=True)
    engine = create_engine(scratch_db.replace("postgresql://", "postgresql+psycopg://"))
    wanted = {"awaiting_approval": 6, "offered": 8, "scheduled": 10, "in_progress": 6, "awaiting_review": 4,
              "closed": 16, "escalated": 2}
    try:
        assert sample_states.apply(engine, 100_000) == wanted
        assert sample_states.apply(engine, 100_000) == {}  # a second run moves nothing
        with engine.connect() as conn:
            states = dict(conn.execute(text("SELECT status, count(*) FROM svc.tickets GROUP BY status")).all())
            assert states == {**wanted, "new": 8}
            overlaps = conn.execute(text(
                "SELECT count(*) FROM svc.work_orders a JOIN svc.work_orders b ON a.engineer_id = b.engineer_id "
                "AND a.wo_id < b.wo_id AND a.status IN ('scheduled', 'in_progress') "
                "AND b.status IN ('scheduled', 'in_progress') "
                "AND a.scheduled_at < b.scheduled_at + make_interval(secs => b.est_hours * 3600) "
                "AND b.scheduled_at < a.scheduled_at + make_interval(secs => a.est_hours * 3600)")).scalar()
            assert overlaps == 0
            uncertified = conn.execute(text(
                "SELECT count(*) FROM svc.work_orders w JOIN svc.tickets t USING (ticket_id) "
                "JOIN svc.assets a USING (asset_id) WHERE w.engineer_id IS NOT NULL AND NOT EXISTS "
                "(SELECT 1 FROM svc.engineer_skills k WHERE k.engineer_id = w.engineer_id AND k.model_id = a.model_id "
                "AND k.cert_expires_on >= CURRENT_DATE)")).scalar()
            assert uncertified == 0
    finally:
        engine.dispose()
