"""jobs module logic: read-only views of the background job queue (table app.jobs)."""
from sqlalchemy import Engine, text

_COLUMNS = "job_id, type, status, attempts, last_error, run_after, created_at, updated_at"


def _row(r) -> dict:
    out = dict(r._mapping)
    for key in ("run_after", "created_at", "updated_at"):
        out[key] = out[key].isoformat()
    return out


def get_job(engine: Engine, job_id: str) -> dict | None:
    with engine.connect() as conn:
        r = conn.execute(text(f"SELECT {_COLUMNS} FROM app.jobs WHERE job_id = :id"), {"id": job_id}).first()
    return _row(r) if r else None


def list_jobs(engine: Engine, status: str | None, limit: int, offset: int) -> tuple[list[dict], bool]:
    """Newest first. Returns (items, more)."""
    with engine.connect() as conn:
        rows = conn.execute(text(
            f"SELECT {_COLUMNS} FROM app.jobs WHERE (CAST(:s AS text) IS NULL OR status = :s) "
            "ORDER BY created_at DESC, job_id LIMIT :n OFFSET :o"),
            {"s": status, "n": limit + 1, "o": offset}).all()
    return [_row(r) for r in rows[:limit]], len(rows) > limit
