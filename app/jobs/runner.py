"""Worker entry point and the Postgres job queue (table app.jobs).

Run the worker:   python -m app.jobs.runner            (loops)
                  python -m app.jobs.runner --once     (handle what is due, then stop)
Needs DATABASE_URL. A job is claimed with FOR UPDATE SKIP LOCKED, so two workers never take the same job.
Retry and backoff come from config (retry.max_attempts, retry.backoff_base_seconds). If they are not set,
a failed job is marked failed at once. When they are set, a job that still fails after max_attempts is
dead-lettered (status 'dead') and is never picked up again.
"""
import json
import logging
import sys
import time
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, text

from app.jobs.registry import handler_for, validate_payload

log = logging.getLogger(__name__)
POLL_SECONDS = 2


def enqueue(engine: Engine, job_type: str, payload: dict, run_after: datetime | None = None) -> str:
    """Add a job. The type and the payload are checked against contracts/jobs.yaml."""
    validate_payload(job_type, payload)
    job_id = uuid.uuid4().hex
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO app.jobs (job_id, type, payload, run_after) "
                 "VALUES (:id, :type, CAST(:payload AS jsonb), COALESCE(:run_after, now()))"),
            {"id": job_id, "type": job_type, "payload": json.dumps(payload), "run_after": run_after})
    return job_id


STALE_MINUTES = 30


def _claim(conn, stale_minutes: int = STALE_MINUTES):
    """A queued job that is due, or one left 'running' by a worker that stopped."""
    return conn.execute(text(
        "UPDATE app.jobs SET status = 'running', attempts = attempts + 1, updated_at = now() "
        "WHERE job_id = (SELECT job_id FROM app.jobs WHERE (status = 'queued' AND run_after <= now()) "
        "OR (status = 'running' AND updated_at < now() - make_interval(mins => :stale)) "
        "ORDER BY run_after FOR UPDATE SKIP LOCKED LIMIT 1) RETURNING job_id, type, payload, attempts"),
        {"stale": stale_minutes}).first()


def run_once(engine: Engine, config=None) -> bool:
    """Handle one due job. Returns False when there was nothing to do."""
    with engine.begin() as conn:
        job = _claim(conn, (config.get("jobs.stale_minutes") if config is not None else None) or STALE_MINUTES)
    if job is None:
        return False
    error = None
    handler = handler_for(job.type)
    if handler is None:
        error = f"no handler file for job type {job.type}"
    else:
        try:
            handler(job.payload)
        except Exception as exc:  # a failing job must never stop the worker
            log.exception("job %s failed", job.job_id)
            error = f"{type(exc).__name__}: {exc}"
    with engine.begin() as conn:
        if error is None:
            conn.execute(text("UPDATE app.jobs SET status = 'done', updated_at = now() WHERE job_id = :id"),
                         {"id": job.job_id})
            return True
        retry_at = _retry_time(config, job.attempts) if handler is not None else None
        if retry_at is None:
            status = "dead" if handler is not None and _retries_configured(config) else "failed"
            conn.execute(text("UPDATE app.jobs SET status = :s, last_error = :e, updated_at = now() "
                              "WHERE job_id = :id"), {"id": job.job_id, "e": error, "s": status})
        else:
            conn.execute(text("UPDATE app.jobs SET status = 'queued', last_error = :e, run_after = :at, "
                              "updated_at = now() WHERE job_id = :id"), {"id": job.job_id, "e": error, "at": retry_at})
    return True


def _retries_configured(config) -> bool:
    return (config is not None and config.get("retry.max_attempts") is not None
            and config.get("retry.backoff_base_seconds") is not None)


def _retry_time(config, attempts: int) -> datetime | None:
    if not _retries_configured(config):
        return None
    max_attempts = config.get("retry.max_attempts")
    base = config.get("retry.backoff_base_seconds")
    if attempts >= max_attempts:
        return None
    delay = base * (2 ** (attempts - 1))
    cap = config.get("retry.backoff_max_seconds")
    return datetime.now(UTC) + timedelta(seconds=min(delay, cap) if cap is not None else delay)


def main(argv: list[str]) -> int:
    from app.core.deps import get_config_service, get_engine
    from app.core.logging import setup_logging
    from app.core.settings import get_settings

    setup_logging(get_settings().log_level)
    engine = get_engine()
    if engine is None:
        print("Missing environment variable: DATABASE_URL", file=sys.stderr)
        return 1
    config = get_config_service()
    while True:
        did_work = run_once(engine, config)
        if "--once" in argv and not did_work:
            return 0
        if not did_work:
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
