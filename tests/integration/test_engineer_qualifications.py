"""Engineer role, level and certificates are stored and loaded (migration 0009)."""
import psycopg
from sqlalchemy import create_engine, text

from scripts import db_init
from scripts.seed.run import backfill_qualifications, run
from tests.support import run_alembic

MISSING = "SELECT count(*) FROM svc.engineers WHERE role IS NULL OR level IS NULL OR years_experience IS NULL"
HELD = "SELECT count(*) FROM svc.engineer_certifications"


def _scalar(engine, sql: str):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar()


def test_seed_loads_qualifications_and_backfill_keeps_edits(scratch_db):
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for statement in db_init.statements({role: "test_only_x" for role in db_init.ROLES}):
            conn.execute(statement)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    plain = scratch_db
    run(["catalogue", "installed_base", "engineers_users"], url=plain, quiet=True)
    engine = create_engine(scratch_db.replace("postgresql://", "postgresql+psycopg://"))
    try:
        assert _scalar(engine, MISSING) == 0
        assert _scalar(engine, "SELECT count(*) FROM svc.certifications") == 5
        assert _scalar(engine, HELD) == 52
        # an expired certificate is marked as such, a valid one is not past its date
        assert _scalar(engine, HELD + " WHERE status = 'expired'") == 3
        assert _scalar(engine, HELD + " WHERE status = 'valid' AND expires_on < DATE '2026-12-17'") == 0

        with engine.begin() as conn:  # an older database: no certificates, one value edited by the lead
            conn.execute(text("DELETE FROM svc.engineer_certifications"))
            conn.execute(text("DELETE FROM svc.certifications"))
            conn.execute(text("UPDATE svc.engineers SET level = NULL"))
            conn.execute(text("UPDATE svc.engineers SET level = 9 WHERE engineer_id = 'ENG-002'"))
        assert backfill_qualifications(plain) == 52
        assert _scalar(engine, "SELECT level FROM svc.engineers WHERE engineer_id = 'ENG-002'") == 9
        assert _scalar(engine, MISSING) == 0
    finally:
        engine.dispose()


def test_backfill_names_the_engineer_of_each_earlier_repair(scratch_db):
    from scripts.seed.run import backfill_history_engineers

    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for statement in db_init.statements({role: "test_only_x" for role in db_init.ROLES}):
            conn.execute(statement)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    run(["catalogue", "installed_base", "engineers_users", "work_orders_history"], url=scratch_db, quiet=True)
    engine = create_engine(scratch_db.replace("postgresql://", "postgresql+psycopg://"))
    try:
        total = _scalar(engine, "SELECT count(*) FROM svc.work_orders_history")
        assert total == 300 and _scalar(engine, "SELECT count(*) FROM svc.work_orders_history WHERE engineer_id IS NULL") == 0
        with engine.begin() as conn:  # a database filled before migration 0020: no engineer on any repair
            conn.execute(text("UPDATE svc.work_orders_history SET engineer_id = NULL"))
            conn.execute(text("UPDATE svc.work_orders_history SET engineer_id = 'ENG-002' WHERE history_id = "
                              "(SELECT min(history_id) FROM svc.work_orders_history)"))  # one already set by hand
        assert backfill_history_engineers(scratch_db) == 300
        assert _scalar(engine, "SELECT count(*) FROM svc.work_orders_history h JOIN svc.engineers e "
                               "ON e.engineer_id = h.engineer_id WHERE btrim(e.name) <> ''") == 300
        assert _scalar(engine, "SELECT engineer_id FROM svc.work_orders_history WHERE history_id = "
                               "(SELECT min(history_id) FROM svc.work_orders_history)") == "ENG-002"  # kept
    finally:
        engine.dispose()


def test_the_backfill_option_of_the_seed_command_fills_an_older_database(scratch_db, monkeypatch, capsys):
    from scripts.seed.run import main

    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for statement in db_init.statements({role: "test_only_x" for role in db_init.ROLES}):
            conn.execute(statement)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    run(["catalogue", "installed_base", "engineers_users", "work_orders_history"], url=scratch_db, quiet=True)
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        conn.execute("UPDATE svc.work_orders_history SET engineer_id = NULL")
    monkeypatch.setenv("DATABASE_URL", scratch_db)  # what a deploy passes: the owner login
    main(["--backfill"])
    assert "earlier repairs with an engineer: 300" in capsys.readouterr().out
