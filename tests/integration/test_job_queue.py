"""Job queue (FSA-116): no double claims, dead-letter after max retries, handlers, and the admin status API."""
import threading
from datetime import UTC, datetime, timedelta

import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from sqlalchemy import text

from app.core.contract import load_openapi
from app.core.deps import get_engine
from app.core.errors import install_error_handlers
from app.core.module_loader import API_PREFIX
from app.core.security import Claims, make_token
from app.core.settings import get_settings
from app.db.session import make_engine
from app.jobs import registry, runner
from app.modules.jobs.router import router
from tests.support import make_config, run_alembic, to_jsonschema


@pytest.fixture
def engine(scratch_db):
    with psycopg.connect(scratch_db, autocommit=True) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS app")
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    eng = make_engine(scratch_db)
    yield eng
    eng.dispose()


def row(engine, job_id):
    with engine.connect() as conn:
        return conn.execute(text("SELECT status, attempts, last_error FROM app.jobs WHERE job_id = :i"),
                            {"i": job_id}).one()


def make_due(engine, job_id):
    with engine.begin() as conn:
        conn.execute(text("UPDATE app.jobs SET run_after = now() - interval '1 second' WHERE job_id = :i"),
                     {"i": job_id})


def failing(payload):
    raise RuntimeError("still broken")


# ---------- handlers ----------

def test_every_job_type_in_the_contract_has_a_handler():
    for job_type in registry.job_types():
        assert callable(registry.handler_for(job_type)), job_type


@pytest.mark.parametrize("job_type, payload", [("ingest_run", {"doc_id": "d-1"}), ("review_deadline", {"wo_id": "wo-1"})])
def test_new_handler_stubs_accept_their_payload(engine, job_type, payload):
    job_id = runner.enqueue(engine, job_type, payload)
    assert runner.run_once(engine) is True
    assert row(engine, job_id).status == "done"


# ---------- two workers never take the same job ----------

def test_a_locked_job_is_skipped_by_a_second_worker(engine):
    first = runner.enqueue(engine, "retention", {})
    second = runner.enqueue(engine, "retention", {})
    with engine.connect() as a, engine.connect() as b, a.begin(), b.begin():
        got_a = runner._claim(a)
        got_b = runner._claim(b)
        assert {got_a.job_id, got_b.job_id} == {first, second}
        with engine.connect() as c, c.begin():
            assert runner._claim(c) is None  # both jobs are locked or taken


def test_many_workers_run_each_job_exactly_once(engine, monkeypatch):
    seen, lock = [], threading.Lock()

    def record(payload):
        with lock:
            seen.append(payload["ticket_id"])

    monkeypatch.setattr(runner, "handler_for", lambda t: record)
    ids = [runner.enqueue(engine, "triage_ticket", {"ticket_id": f"t-{i}"}) for i in range(30)]

    def worker():
        while runner.run_once(engine):
            pass

    threads = [threading.Thread(target=worker) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(seen) == sorted(f"t-{i}" for i in range(30))
    assert all(row(engine, i).status == "done" and row(engine, i).attempts == 1 for i in ids)


# ---------- retries and dead-letter ----------

def test_a_job_is_dead_lettered_after_max_attempts(engine, monkeypatch):
    monkeypatch.setattr(runner, "handler_for", lambda t: failing)
    config, _, _ = make_config(retry__max_attempts=3, retry__backoff_base_seconds=60)
    job_id = runner.enqueue(engine, "retention", {})
    for attempt in (1, 2):
        runner.run_once(engine, config)
        assert tuple(row(engine, job_id)[:2]) == ("queued", attempt)
        make_due(engine, job_id)
    runner.run_once(engine, config)
    status, attempts, error = row(engine, job_id)
    assert (status, attempts) == ("dead", 3) and "still broken" in error
    assert runner.run_once(engine, config) is False  # a dead job is never picked up again


def test_max_attempts_one_dead_letters_on_the_first_failure(engine, monkeypatch):
    monkeypatch.setattr(runner, "handler_for", lambda t: failing)
    config, _, _ = make_config(retry__max_attempts=1, retry__backoff_base_seconds=60)
    job_id = runner.enqueue(engine, "retention", {})
    runner.run_once(engine, config)
    assert row(engine, job_id).status == "dead"


def test_a_job_that_succeeds_on_retry_is_done(engine, monkeypatch):
    calls = []

    def flaky(payload):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("once")

    monkeypatch.setattr(runner, "handler_for", lambda t: flaky)
    config, _, _ = make_config(retry__max_attempts=3, retry__backoff_base_seconds=60)
    job_id = runner.enqueue(engine, "retention", {})
    runner.run_once(engine, config)
    make_due(engine, job_id)
    runner.run_once(engine, config)
    assert tuple(row(engine, job_id)[:2]) == ("done", 2)


def test_without_retry_config_a_failure_is_failed_not_dead(engine, monkeypatch):
    monkeypatch.setattr(runner, "handler_for", lambda t: failing)
    job_id = runner.enqueue(engine, "retention", {})
    runner.run_once(engine, make_config()[0])  # retry keys are TODO-M1 (null)
    assert row(engine, job_id).status == "failed"


def test_a_missing_handler_is_failed_not_retried(engine, monkeypatch):
    monkeypatch.setattr(runner, "handler_for", lambda t: None)
    config, _, _ = make_config(retry__max_attempts=3, retry__backoff_base_seconds=60)
    job_id = runner.enqueue(engine, "retention", {})
    runner.run_once(engine, config)
    status, attempts, error = row(engine, job_id)
    assert (status, attempts) == ("failed", 1) and "no handler" in error


def test_backoff_doubles_and_is_capped():
    config, _, _ = make_config(retry__max_attempts=10, retry__backoff_base_seconds=10, retry__backoff_max_seconds=25)
    now = datetime.now(UTC)
    delays = [(runner._retry_time(config, n) - now).total_seconds() for n in (1, 2, 3)]
    assert delays[0] == pytest.approx(10, abs=2) and delays[1] == pytest.approx(20, abs=2)
    assert delays[2] == pytest.approx(25, abs=2)  # 40 capped at 25
    assert runner._retry_time(config, 10) is None
    assert runner._retry_time(None, 1) is None


# ---------- admin status API ----------

SCHEMAS = to_jsonschema(load_openapi()["components"])


def matches(instance, name):
    errors = list(Draft202012Validator({"$ref": f"#/components/schemas/{name}", "components": SCHEMAS})
                  .iter_errors(instance))
    assert not errors, errors[0].message


def auth(role):
    token = make_token(get_settings(), Claims(sub="u-1", role=role, name="Test"), "access", timedelta(minutes=5))
    return {"Authorization": f"Bearer {token}"}


def api(engine):
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(router, prefix=API_PREFIX)
    app.dependency_overrides[get_engine] = lambda: engine
    return TestClient(app)


def test_get_job_returns_its_status(engine):
    job_id = runner.enqueue(engine, "triage_ticket", {"ticket_id": "t-1"})
    r = api(engine).get(f"{API_PREFIX}/admin/jobs/{job_id}", headers=auth("admin"))
    assert r.status_code == 200
    matches(r.json(), "Job")
    assert r.json()["job_id"] == job_id and r.json()["status"] == "queued" and r.json()["attempts"] == 0


def test_get_job_shows_a_dead_job_with_its_error(engine, monkeypatch):
    monkeypatch.setattr(runner, "handler_for", lambda t: failing)
    job_id = runner.enqueue(engine, "retention", {})
    runner.run_once(engine, make_config(retry__max_attempts=1, retry__backoff_base_seconds=1)[0])
    body = api(engine).get(f"{API_PREFIX}/admin/jobs/{job_id}", headers=auth("admin")).json()
    assert body["status"] == "dead" and "still broken" in body["last_error"]


def test_unknown_job_is_404(engine):
    r = api(engine).get(f"{API_PREFIX}/admin/jobs/nope", headers=auth("admin"))
    assert r.status_code == 404 and r.headers["content-type"].startswith("application/problem+json")


def test_list_jobs_filters_by_status_and_pages(engine, monkeypatch):
    for i in range(3):
        runner.enqueue(engine, "triage_ticket", {"ticket_id": f"t-{i}"})
    monkeypatch.setattr(runner, "handler_for", lambda t: failing)
    dead_id = runner.enqueue(engine, "retention", {}, run_after=datetime.now(UTC) - timedelta(days=1))
    runner.run_once(engine, make_config(retry__max_attempts=1, retry__backoff_base_seconds=1)[0])
    client = api(engine)

    dead = client.get(f"{API_PREFIX}/admin/jobs", params={"status": "dead"}, headers=auth("admin")).json()
    matches(dead, "JobPage")
    assert [j["job_id"] for j in dead["items"]] == [dead_id] and dead["next_cursor"] is None

    first = client.get(f"{API_PREFIX}/admin/jobs", params={"limit": 3}, headers=auth("admin")).json()
    assert len(first["items"]) == 3 and first["next_cursor"] == "3"
    rest = client.get(f"{API_PREFIX}/admin/jobs", params={"limit": 3, "cursor": "3"}, headers=auth("admin")).json()
    assert len(rest["items"]) == 1 and rest["next_cursor"] is None
    assert client.get(f"{API_PREFIX}/admin/jobs", params={"status": "lost"}, headers=auth("admin")).status_code == 422


@pytest.mark.parametrize("path", ["/admin/jobs", "/admin/jobs/x-1"])
def test_only_admins_can_read_jobs(engine, path):
    client = api(engine)
    assert client.get(API_PREFIX + path).status_code == 401
    for role in ("customer", "engineer", "lead"):
        assert client.get(API_PREFIX + path, headers=auth(role)).status_code == 403


@pytest.mark.parametrize("path", ["/admin/jobs", "/admin/jobs/x-1"])
def test_without_a_database_the_api_answers_503(path):
    r = api(None).get(API_PREFIX + path, headers=auth("admin"))
    assert r.status_code == 503 and "DATABASE_URL" in r.json()["detail"]
