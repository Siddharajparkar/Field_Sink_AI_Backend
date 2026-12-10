"""KB admin routes: the upload page and ingestion status (decision D-022, tasks 727 and 168). Admin and lead only."""
from fastapi import APIRouter, Depends

from app.core.contract import guard
from app.core.fixtures import NOW, cursor_param, limit_param, paginate

router = APIRouter(tags=["kb"])


@router.post("/kb/uploads", operation_id="createKbUpload", status_code=201, dependencies=guard("createKbUpload"))
def create_kb_upload(body: dict):
    """Phase 0 stub: answers a pending document record.

    Real flow (task 727): store the file with the BlobStore port, insert kb.documents (status pending),
    queue an `ingest_run` job (contracts/jobs.yaml) and return the record.
    """
    return {"doc_id": "doc-new", "doc_type": body.get("doc_type", "manual"), "title": body.get("title", ""),
            "product_id": body.get("product_id", ""), "version": "1", "status": "pending"}


@router.get("/kb/ingestion-runs", operation_id="listIngestionRuns", dependencies=guard("listIngestionRuns"))
def list_ingestion_runs(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate([{"run_id": "run-1", "status": "done", "started_at": NOW, "finished_at": NOW,
                      "counts": {"documents": 3, "chunks": 3}}], limit, cursor)
