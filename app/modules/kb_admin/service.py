"""kb_admin logic (task 727): accept a knowledge document, keep the file in Blob, queue its ingestion.

The API never writes kb.* (the app login only reads it, decision D-053). It stores the file with the BlobStore port and
queues an `ingest_run` job that carries the document's details; the ingestion worker (the `ingest` login, task 545)
registers the document row and its chunks. Other modules call these functions, never this module's tables.
"""
import base64
import binascii
import hashlib
import re
from pathlib import PurePosixPath

from sqlalchemy import Engine, text

from app.jobs.runner import enqueue
from app.providers.blobstore.interface import BlobStorePort

DOC_TYPES = ("manual", "sop", "bulletin", "resolved_case", "lesson", "image_case")
ACL_ROLES = ("public", "engineer", "lead")
DEFAULT_ACL_ROLE = "engineer"  # fail closed: an upload is staff-only until someone says it is public
MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # TODO: becomes a config key (kb.max_upload_mb) once M2 approves the new key (C5)
ALLOWED_SUFFIXES = {".pdf": "application/pdf", ".md": "text/markdown", ".txt": "text/plain", ".html": "text/html"}
VERSION = "1"


class UploadError(ValueError):
    """The upload is refused; the message is safe to show to the person who sent it."""


def safe_file_name(name: str) -> str:
    base = PurePosixPath(name.replace("\\", "/")).name  # no folders, whatever the sender's system uses
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")[:100]
    suffix = PurePosixPath(base).suffix.lower()
    if not base or suffix not in ALLOWED_SUFFIXES:
        raise UploadError("The file must be a .pdf, .md, .txt or .html file")
    return base


def check_content(file_name: str, data: bytes) -> None:
    if not data:
        raise UploadError("The file is empty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise UploadError(f"The file is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
    if file_name.lower().endswith(".pdf"):
        if not data.startswith(b"%PDF-"):
            raise UploadError("The file is not a PDF (its first bytes are wrong)")
        return
    try:
        decoded = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise UploadError("The text file must be UTF-8") from exc
    if "\x00" in decoded:
        raise UploadError("The text file contains binary data")


def decode_base64(content: str) -> bytes:
    try:
        return base64.b64decode(content, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise UploadError("The file content is not valid base64") from exc


def document_id(doc_type: str, content_hash: str) -> str:
    return f"{doc_type}-{content_hash[:12]}"  # the same file always gets the same id: a second upload changes nothing


def register_upload(engine: Engine, blob: BlobStorePort, *, doc_type: str, title: str, product_id: str,
                    file_name: str, data: bytes, acl_role: str | None = None, uploaded_by: str | None = None) -> dict:
    """Validate, store the file, queue ingestion. Returns the KbDocument the API sends back (status `pending`)."""
    if doc_type not in DOC_TYPES:
        raise UploadError(f"doc_type must be one of: {', '.join(DOC_TYPES)}")
    acl = acl_role or DEFAULT_ACL_ROLE
    if acl not in ACL_ROLES:
        raise UploadError(f"acl_role must be one of: {', '.join(ACL_ROLES)}")
    if not title.strip() or not product_id.strip():
        raise UploadError("title and product_id are required")
    safe_name = safe_file_name(file_name)
    check_content(safe_name, data)
    content_hash = hashlib.sha256(data).hexdigest()
    doc_id = document_id(doc_type, content_hash)
    document = {"doc_id": doc_id, "doc_type": doc_type, "title": title.strip(), "product_id": product_id.strip(),
                "version": VERSION, "status": "pending"}
    with engine.connect() as conn:  # the same file already waiting or running: no second job
        waiting = conn.execute(text(
            "SELECT 1 FROM app.jobs WHERE type = 'ingest_run' AND payload->>'doc_id' = :id "
            "AND status IN ('queued', 'running') LIMIT 1"), {"id": doc_id}).first()
    if waiting:
        return document
    blob_path = f"kb/uploads/{doc_id}/{safe_name}"
    blob.put(blob_path, data, ALLOWED_SUFFIXES[PurePosixPath(safe_name).suffix.lower()])
    enqueue(engine, "ingest_run", {"doc_id": doc_id, "doc_type": doc_type, "title": document["title"],
                                   "product_id": document["product_id"], "acl_role": acl, "version": VERSION,
                                   "blob_path": blob_path, "file_name": safe_name, "content_hash": content_hash,
                                   "uploaded_by": uploaded_by or ""})
    return document


_RUN_STATUS = {"queued": "pending", "running": "running", "done": "done", "failed": "failed"}


def list_ingestion_runs(engine: Engine, limit: int, offset: int = 0) -> list[dict]:
    """Ingestion status for the upload page, from the job queue (newest first)."""
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT job_id, status, created_at, updated_at, payload->>'doc_id' AS doc_id FROM app.jobs "
            "WHERE type = 'ingest_run' ORDER BY created_at DESC, job_id LIMIT :limit OFFSET :offset"),
            {"limit": limit, "offset": offset}).all()
    return [{"run_id": r.job_id, "status": _RUN_STATUS.get(r.status, r.status), "started_at": r.created_at.isoformat(),
             "finished_at": r.updated_at.isoformat() if r.status in ("done", "failed") else None,
             "counts": {"documents": 1}, "doc_id": r.doc_id} for r in rows]
