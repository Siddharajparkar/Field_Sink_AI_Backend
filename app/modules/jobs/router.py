"""jobs module routes: status of background jobs for admins."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException

from app.core.contract import guard
from app.core.deps import get_engine
from app.core.fixtures import cursor_param, limit_param
from app.modules.jobs import service

router = APIRouter(tags=["admin"])

JobStatus = Literal["queued", "running", "done", "failed", "dead"]


def _engine(engine=Depends(get_engine)):
    if engine is None:
        raise HTTPException(503, "The job queue needs DATABASE_URL")
    return engine


@router.get("/admin/jobs", operation_id="listJobs", dependencies=guard("listJobs"))
def list_jobs(status: JobStatus | None = None, limit: int = Depends(limit_param),
              cursor: str | None = Depends(cursor_param), engine=Depends(_engine)):
    start = int(cursor) if cursor and cursor.isdigit() else 0
    items, more = service.list_jobs(engine, status, limit, start)
    return {"items": items, "next_cursor": str(start + limit) if more else None}


@router.get("/admin/jobs/{id}", operation_id="getJob", dependencies=guard("getJob"))
def get_job(id: str, engine=Depends(_engine)):
    job = service.get_job(engine, id)
    if job is None:
        raise HTTPException(404, f"No job {id}")
    return job
