"""KB admin routes: the upload page and ingestion status (decision D-022, tasks 727 and 168). Admin and lead only."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.contract import contract_roles, guard
from app.core.deps import get_engine
from app.core.fixtures import NOW, cursor_param, limit_param, paginate
from app.core.security import Claims
from app.modules.kb_admin import service
from app.providers import registry

CREATE_UPLOAD = contract_roles("createKbUpload")
router = APIRouter(tags=["kb"])


class KbUpload(BaseModel):
    """The contract fields are doc_type, title and product_id. `file_name` and `content_base64` carry the file and
    `acl_role` says who may read it (default: staff only). The three extra fields are proposed in CC-003."""
    doc_type: str
    title: str
    product_id: str
    acl_role: str | None = None
    file_name: str | None = None
    content_base64: str | None = None


@router.post("/kb/uploads", operation_id="createKbUpload", status_code=201)
def create_kb_upload(body: KbUpload, claims: Claims = Depends(CREATE_UPLOAD)):
    """Store the file in Blob and queue its ingestion. The answer is the document in status `pending`."""
    engine = get_engine()
    if engine is None and body.content_base64 is None:  # dev mode without a database: the Phase 0 answer
        return {"doc_id": "doc-new", "doc_type": body.doc_type, "title": body.title, "product_id": body.product_id,
                "version": "1", "status": "pending"}
    try:
        if body.content_base64 is None or not body.file_name:
            raise service.UploadError("A file is required: send file_name and content_base64")
        data = service.decode_base64(body.content_base64)
        if engine is None:
            raise service.UploadError("Uploads need a database (DATABASE_URL)")
        return service.register_upload(engine, registry.get_adapter("blobstore"), doc_type=body.doc_type,
                                       title=body.title, product_id=body.product_id, file_name=body.file_name,
                                       data=data, acl_role=body.acl_role, uploaded_by=claims.sub)
    except service.UploadError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/kb/ingestion-runs", operation_id="listIngestionRuns", dependencies=guard("listIngestionRuns"))
def list_ingestion_runs(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    engine = get_engine()
    if engine is None:
        return paginate([{"run_id": "run-1", "status": "done", "started_at": NOW, "finished_at": NOW,
                          "counts": {"documents": 3, "chunks": 3}}], limit, cursor)
    start = int(cursor) if cursor and cursor.isdigit() else 0
    rows = service.list_ingestion_runs(engine, limit + 1, start)
    more = len(rows) > limit
    return {"items": rows[:limit], "next_cursor": str(start + limit) if more else None}
