"""Job queue and the Postgres checkpointer, on a migrated scratch database."""
import psycopg
import pytest
from sqlalchemy import text

from app.db.session import make_engine
from app.jobs import registry as job_registry
from app.jobs import runner
from app.modules.agents import registry as graph_registry
from app.modules.agents.checkpointer import postgres_checkpointer
from app.providers.llm.fake import FakeLLM
from tests.support import make_config, run_alembic


@pytest.fixture
def migrated(scratch_db):
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS app")
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    return scratch_db


@pytest.fixture
def engine(migrated):
    eng = make_engine(migrated)
    yield eng
    eng.dispose()


def status_of(engine, job_id):
    with engine.connect() as conn:
        return conn.execute(text("SELECT status, attempts, last_error FROM app.jobs WHERE job_id = :i"),
                            {"i": job_id}).one()


def test_job_types_come_from_the_contract_file():
    assert {"triage_ticket", "settle_work_order", "learn_case", "reflect_failure", "retention"} <= set(job_registry.job_types())
    for job_type in job_registry.job_types():
        assert job_registry.handler_for(job_type) is not None


def test_enqueue_validates_type_and_payload(engine):
    with pytest.raises(job_registry.UnknownJobTypeError):
        runner.enqueue(engine, "not_a_job", {})
    with pytest.raises(job_registry.InvalidPayloadError):
        runner.enqueue(engine, "triage_ticket", {})  # ticket_id is required


def test_worker_runs_a_job_once_and_marks_it_done(engine):
    job_id = runner.enqueue(engine, "triage_ticket", {"ticket_id": "t-1"})
    assert runner.run_once(engine) is True
    assert status_of(engine, job_id).status == "done"
    assert runner.run_once(engine) is False  # nothing left


def test_a_failing_job_is_marked_failed_without_stopping_the_worker(engine, monkeypatch):
    def boom(payload):
        raise RuntimeError("broken")

    monkeypatch.setattr(runner, "handler_for", lambda t: boom)
    job_id = runner.enqueue(engine, "retention", {})
    assert runner.run_once(engine) is True
    row = status_of(engine, job_id)
    assert row.status == "failed" and "broken" in row.last_error


def test_retry_with_backoff_when_configured(engine, monkeypatch):
    monkeypatch.setattr(runner, "handler_for", lambda t: (lambda payload: 1 / 0))
    config, _, _ = make_config(retry__max_attempts=2, retry__backoff_base_seconds=3600)
    job_id = runner.enqueue(engine, "retention", {})
    runner.run_once(engine, config)
    row = status_of(engine, job_id)
    assert row.status == "queued" and row.attempts == 1  # waits an hour before the next try
    assert runner.run_once(engine, config) is False  # not due yet


def test_a_job_that_is_not_due_yet_is_skipped(engine):
    from datetime import UTC, datetime, timedelta

    runner.enqueue(engine, "retention", {}, run_after=datetime.now(UTC) + timedelta(hours=1))
    assert runner.run_once(engine) is False


def test_postgres_checkpointer_saves_progress_in_schema_app(migrated):
    with postgres_checkpointer(migrated, setup=True) as saver:
        graph = graph_registry.get_graph("finish_settle", llm=FakeLLM(), checkpointer=saver)
        config = {"configurable": {"thread_id": "pg-1"}}
        graph.invoke({"ticket_id": "t-1", "input": "not cooling"}, config=config)
    with postgres_checkpointer(migrated) as saver:  # a new connection still sees the saved run
        graph = graph_registry.get_graph("finish_settle", llm=FakeLLM(), checkpointer=saver)
        assert graph.get_state({"configurable": {"thread_id": "pg-1"}}).values["path"] == ["draft_log", "settle"]
    with psycopg.connect(migrated) as conn:
        schemas = {r[0] for r in conn.execute("SELECT table_schema FROM information_schema.tables "
                                              "WHERE table_name = 'checkpoints'")}
    assert schemas == {"app"}
