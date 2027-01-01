"""The 120-day learning refresh on a real PostgreSQL: recent confirmed fixes first, older fixes kept, a daily job that
is safe to run twice and does nothing while it is switched off."""
import pytest

from app.modules.feedback import service as feedback
from app.modules.learning import refresh
from app.modules.learning import service as learning
from app.modules.retrieval import cases
from app.modules.retrieval.fastpath import service as fastpath
from app.modules.retrieval.service import similar_cases
from tests.integration.test_learning_loop import (
    EMBED,
    ENGINEER,
    VISIT,
    close_work_order,
    one,
    published_case,
    recommendation,
)
from tests.integration.test_learning_loop import db as _db_fixture
from tests.support import make_config

OTHER_FIX = {**VISIT, "root_cause": "Relay K2 burnt out", "fix_steps": ["Switch off the mains", "Replace relay K2"]}


def two_proven_cases(db):
    """An old, well-proven fix (5 successes, last confirmed 200 days ago) and a new one (1 success, confirmed today)."""
    _, _, admin = db
    old = published_case(db, 1)
    new = published_case(db, 2, OTHER_FIX)
    admin.execute("UPDATE app.resolved_cases SET success_count = 5, last_confirmed_at = now() - interval '200 days' "
                  "WHERE case_id = %s", (old,))
    admin.execute("UPDATE app.resolved_cases SET success_count = 1, last_confirmed_at = now() WHERE case_id = %s", (new,))
    return old, new


db = _db_fixture  # the same database fixture


def on(**extra):
    return make_config(flags__learning_enabled=True, learning__refresh_enabled=True, **extra)[0]


def test_the_migration_adds_the_dates_and_goes_back(scratch_db):
    import psycopg

    from tests.integration.test_database import init_roles
    from tests.support import run_alembic

    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "0020").returncode == 0
    admin = psycopg.connect(scratch_db, autocommit=True)
    admin.execute("INSERT INTO app.resolved_cases (case_id, fingerprint, status, published_at) "
                  "VALUES ('rc-old', 'fp1', 'active', now() - interval '30 days')")
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    row = admin.execute("SELECT last_confirmed_at = published_at, superseded_by FROM app.resolved_cases").fetchone()
    assert row == (True, None)  # an existing row got its date from the migration
    assert run_alembic(scratch_db, "downgrade", "0020").returncode == 0
    columns = admin.execute("SELECT column_name FROM information_schema.columns WHERE table_schema = 'app' "
                            "AND table_name IN ('resolved_cases', 'lessons') AND column_name = 'last_confirmed_at'").fetchall()
    assert columns == []
    admin.close()


def test_a_followed_success_resets_the_date_and_lifts_the_replaced_mark(db):
    engine, _, admin = db
    case_id = published_case(db)
    admin.execute("UPDATE app.resolved_cases SET last_confirmed_at = now() - interval '200 days', "
                  "superseded_by = 'rc-newer' WHERE case_id = %s", (case_id,))
    feedback.score_outcome(engine, recommendation(admin, case_id, 1, True), attributed=True)
    age, replaced = one(admin, "SELECT now() - last_confirmed_at, superseded_by FROM app.resolved_cases")
    assert age.days == 0 and replaced is None
    # a failure does not confirm anything
    admin.execute("UPDATE app.resolved_cases SET last_confirmed_at = now() - interval '200 days' WHERE case_id = %s", (case_id,))
    feedback.score_outcome(engine, recommendation(admin, case_id, 2, False), attributed=True)
    assert one(admin, "SELECT now() - last_confirmed_at FROM app.resolved_cases")[0].days >= 199


def test_a_recent_confirmed_fix_comes_first_and_the_older_one_is_still_returned(db):
    engine, _, _ = db
    old, new = two_proven_cases(db)
    worked = cases.case_advice(engine, ENGINEER, "f1", "m1")["worked"]
    assert [c["case_id"] for c in worked] == [new, old]  # recency beats the older fix's higher success count
    assert [c["recent"] for c in worked] == [True, False]
    assert [c["case_id"] for c in similar_cases(engine, ENGINEER, "f1", "m1", 5)][:2] == [new, old]
    hit = fastpath.tier1(engine, ENGINEER, "m1", "f1", "belt does not start")
    assert hit.case.case_id == new and [a.case_id for a in hit.alternatives] == [old]  # the older one is only the alternative


def test_a_recency_weight_of_zero_ignores_age(db, monkeypatch):
    engine, _, _ = db
    old, new = two_proven_cases(db)
    monkeypatch.setattr("app.modules.learning.recency.get_config_service", lambda: make_config(learning__recency_weight=0)[0])
    assert [c["case_id"] for c in cases.case_advice(engine, ENGINEER, "f1", "m1")["worked"]] == [old, new]


def test_a_followed_success_is_needed_to_count_as_recent(db):
    engine, _, _ = db
    published_case(db)  # approved today but never followed
    assert cases.case_advice(engine, ENGINEER, "f1", "m1")["worked"][0]["recent"] is False


def test_the_refresh_marks_the_older_fix_as_replaced_but_never_removes_it_and_a_second_run_changes_nothing(db, monkeypatch):
    engine, _, admin = db
    monkeypatch.setattr(refresh, "get_audit_writer", lambda: type("W", (), {"write": lambda self, e: None})())
    old, new = two_proven_cases(db)
    first = refresh.run(engine, on())
    assert first["superseded"] == 1 and first["queued"] == 0
    assert one(admin, "SELECT superseded_by FROM app.resolved_cases WHERE case_id = %s", old)[0] == new
    assert one(admin, "SELECT superseded_by FROM app.resolved_cases WHERE case_id = %s", new)[0] is None
    assert one(admin, "SELECT count(*) FROM app.resolved_cases WHERE status = 'active'")[0] == 2  # nothing removed
    worked = cases.case_advice(engine, ENGINEER, "f1", "m1")["worked"]
    assert [(c["case_id"], c["superseded_by"]) for c in worked] == [(new, None), (old, new)]
    assert refresh.run(engine, on())["superseded"] == 0  # safe to run twice
    # the old fix proves itself again: the mark goes
    feedback.score_outcome(engine, recommendation(admin, old, 1, True), attributed=True)
    assert one(admin, "SELECT superseded_by FROM app.resolved_cases WHERE case_id = %s", old)[0] is None


def test_nothing_happens_while_the_refresh_is_off(db):
    engine, _, admin = db
    two_proven_cases(db)
    close_work_order(admin, 9)
    config, _, _ = make_config(flags__learning_enabled=True)  # learning.refresh_enabled stays false
    assert refresh.run(engine, config) == {"skipped": "the refresh is off"}
    assert one(admin, "SELECT count(*) FROM app.resolved_cases WHERE superseded_by IS NOT NULL")[0] == 0
    assert one(admin, "SELECT count(*) FROM app.jobs")[0] == 0
    config, _, _ = make_config(learning__refresh_enabled=True)  # learning itself off
    assert "skipped" in refresh.run(engine, config)


def test_a_recent_closed_job_without_a_case_is_queued_once_and_an_old_one_is_not(db, monkeypatch):
    engine, _, admin = db
    monkeypatch.setattr(refresh, "get_audit_writer", lambda: type("W", (), {"write": lambda self, e: None})())
    recent = close_work_order(admin, 1)
    old = close_work_order(admin, 2)
    admin.execute("UPDATE svc.work_orders SET created_at = now() - interval '200 days' WHERE wo_id = %s", (old,))
    done = close_work_order(admin, 3)
    learning.learn_from_work_order(engine, done, EMBED)  # already has a case
    result = refresh.run(engine, on())
    assert result["queued"] == 1
    assert [r[0] for r in admin.execute("SELECT payload->>'wo_id' FROM app.jobs WHERE type = 'learn_case'")] == [recent]
    assert refresh.run(engine, on())["queued"] == 0  # the second run adds nothing
    batch = refresh.run(engine, on(learning__refresh_batch=1))
    assert batch["queued"] == 0


def test_the_batch_limits_how_many_jobs_one_run_queues(db, monkeypatch):
    engine, _, admin = db
    monkeypatch.setattr(refresh, "get_audit_writer", lambda: type("W", (), {"write": lambda self, e: None})())
    for n in (1, 2, 3):
        close_work_order(admin, n)
    assert refresh.run(engine, on(learning__refresh_batch=2))["queued"] == 2
    assert refresh.run(engine, on(learning__refresh_batch=2))["queued"] == 1


def test_retention_still_never_touches_learned_cases(db):
    from datetime import UTC, datetime

    from app.jobs.handlers import retention

    engine, _, admin = db
    two_proven_cases(db)
    retention.run(engine, type("B", (), {"delete": lambda self, p: None})(), 3, now=datetime.now(UTC))
    assert one(admin, "SELECT count(*) FROM app.resolved_cases")[0] == 2


@pytest.mark.parametrize("name", ["learning.refresh_enabled", "learning.window_days", "learning.recency_weight", "learning.refresh_batch"])
def test_the_settings_exist_with_the_planned_defaults(name):
    config, _, _ = make_config()
    assert config.get(name) == {"learning.refresh_enabled": False, "learning.window_days": 120,
                                "learning.recency_weight": 0.25, "learning.refresh_batch": 50}[name]
