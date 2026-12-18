"""kb_admin logic (task 727): accept a knowledge document, keep the file in Blob, queue its ingestion.

The API never writes kb.* (the app login only reads it, decision D-053). It stores the file with the BlobStore port and
queues an `ingest_run` job that carries the document's details; the ingestion worker (the `ingest` login, task 545)
registers the document row and its chunks. Other modules call these functions, never this module's tables.
"""
import base64
import binascii
import hashlib
import json
import re
from pathlib import PurePosixPath

from sqlalchemy import Engine, create_engine, text

from app.core.audit import AuditEntry
from app.core.deps import get_audit_writer, get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.jobs.runner import enqueue
from app.providers.blobstore.interface import BlobStorePort

# Only documents that are files. Learned cases and lessons are written by the learning module, not uploaded.
DOC_TYPES = ("manual", "sop", "bulletin")
ACL_ROLES = ("public", "engineer", "restricted", "lead")
DEFAULT_ACL_ROLE = "engineer"  # fail closed: an upload is staff-only until someone says it is public
MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # unless config kb.max_upload_mb says otherwise
ALLOWED_SUFFIXES = {".pdf": "application/pdf", ".md": "text/markdown", ".txt": "text/plain", ".html": "text/html"}
VERSION = "1"


class UploadError(ValueError):
    """The upload is refused; the message is safe to show to the person who sent it."""


class RetryError(ValueError):
    """A retry that is not possible (unknown run, or the run did not fail)."""


class DocumentError(ValueError):
    """Remove, restore or replace is not possible for this document (wrong state or kind)."""


def find_document(engine: Engine, doc_id: str) -> dict | None:
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text(
            "SELECT doc_id, doc_type, coalesce(title, doc_id) AS title, coalesce(product_id, '') AS product_id, "
            "coalesce(version, '') AS version, status, coalesce(acl_role, 'engineer') AS acl_role, "
            "coalesce(required_certs, '') AS required_certs FROM kb.documents WHERE doc_id = :d"),
            {"d": doc_id}).first()
    if row is None:
        return None
    document = dict(row._mapping)
    document["required_certs"] = [c for c in document["required_certs"].split(";") if c]
    return document


def next_version(version: str) -> str:
    """'3' -> '4'. Anything else (a date, 'rev B') gets '-2' added, so the old and new are told apart."""
    return str(int(version) + 1) if version.isdigit() else f"{version or '1'}-2"


def clean_certificates(codes: list[str] | None) -> list[str]:
    """Certificate codes as the lead typed them: trimmed, no repeats, letters digits _ . - only."""
    cleaned = []
    for code in codes or []:
        code = code.strip()
        if not code:
            continue
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", code):
            raise UploadError(f"Certificate code {code!r} may hold only letters, digits, _ . -")
        if code not in cleaned:
            cleaned.append(code)
    return cleaned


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
    configured = get_config_service().get("kb.max_upload_mb")
    limit = configured * 1024 * 1024 if configured else MAX_UPLOAD_BYTES
    if len(data) > limit:
        raise UploadError(f"The file is larger than {limit // (1024 * 1024)} MB")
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
                    file_name: str, data: bytes, acl_role: str | None = None, uploaded_by: str | None = None,
                    required_certs: list[str] | None = None, replaces_doc_id: str | None = None) -> dict:
    """Validate, store the file, queue ingestion. Returns the KbDocument the API sends back (status `pending`)."""
    if doc_type not in DOC_TYPES:
        raise UploadError(f"doc_type must be one of: {', '.join(DOC_TYPES)}")
    acl = acl_role or DEFAULT_ACL_ROLE
    if acl not in ACL_ROLES:
        raise UploadError(f"acl_role must be one of: {', '.join(ACL_ROLES)}")
    if not title.strip() or not product_id.strip():
        raise UploadError("title and product_id are required")
    certs = clean_certificates(required_certs)
    if certs and acl != "restricted":
        raise UploadError("Certificates apply only to a document for certified engineers (acl_role restricted)")
    safe_name = safe_file_name(file_name)
    check_content(safe_name, data)
    content_hash = hashlib.sha256(data).hexdigest()
    doc_id, version = document_id(doc_type, content_hash), VERSION
    if replaces_doc_id:  # a new version of a document: same id, its passages are swapped in one step
        old = find_document(engine, replaces_doc_id)
        if old is None:
            raise UploadError(f"There is no document {replaces_doc_id} to replace")
        if old["doc_type"] not in DOC_TYPES or old["status"] != "active":
            raise UploadError("Only an active manual, SOP or bulletin can be replaced")
        doc_id, version = old["doc_id"], next_version(old["version"])
    document = {"doc_id": doc_id, "doc_type": doc_type, "title": title.strip(), "product_id": product_id.strip(),
                "version": version, "status": "pending"}
    with engine.connect() as conn:  # the same file already waiting or running: no second job
        waiting = conn.execute(text(
            "SELECT 1 FROM app.jobs WHERE type = 'ingest_run' AND payload->>'doc_id' = :id "
            "AND status IN ('queued', 'running') LIMIT 1"), {"id": doc_id}).first()
    if waiting:
        return document
    blob_path = f"kb/uploads/{doc_id}/{safe_name}" if not replaces_doc_id else f"kb/uploads/{doc_id}/v{version}/{safe_name}"
    blob.put(blob_path, data, ALLOWED_SUFFIXES[PurePosixPath(safe_name).suffix.lower()])
    enqueue(engine, "ingest_run", {"doc_id": doc_id, "doc_type": doc_type, "title": document["title"],
                                   "product_id": document["product_id"], "acl_role": acl, "version": version,
                                   "blob_path": blob_path, "file_name": safe_name, "content_hash": content_hash,
                                   "uploaded_by": uploaded_by or "", "required_certs": certs})
    return document


_RUN_STATUS = {"queued": "pending", "running": "running", "done": "done", "failed": "failed", "dead": "failed"}


def _pipeline_result(conn, doc_id: str, since) -> dict | None:
    """What the ingestion pipeline wrote about this document in its run record (kb.ingestion_runs.counts),
    for the newest run that started after the upload job was created."""
    row = conn.execute(text(
        "SELECT counts->'documents' AS documents FROM kb.ingestion_runs "
        "WHERE started_at >= :since AND counts->'documents' @> CAST(:match AS jsonb) "
        "ORDER BY started_at DESC LIMIT 1"),
        {"since": since, "match": json.dumps([{"doc_id": doc_id}])}).first()
    if row is None:
        return None
    for item in row.documents:
        if item.get("doc_id") == doc_id:
            return item
    return None


def _run_row(conn, job) -> dict:
    payload = job.payload or {}
    status = _RUN_STATUS.get(job.status, job.status)
    run = {"run_id": job.job_id, "status": status, "started_at": job.created_at.isoformat(),
           "finished_at": job.updated_at.isoformat() if status in ("done", "failed") else None,
           "doc_id": payload.get("doc_id", ""), "title": payload.get("title", ""),
           "file_name": payload.get("file_name", ""), "result": None, "failed_step": None, "reason": None,
           "empty_sections": [], "can_retry": status == "failed" and bool(payload.get("blob_path")),
           "counts": {"documents": 1}}
    result = _pipeline_result(conn, run["doc_id"], job.created_at) if status in ("done", "failed") else None
    if result:
        run["result"] = result["state"]
        run["counts"] = {"documents": 1, "chunks": result.get("chunks", 0), "removed": result.get("removed", 0)}
        run["empty_sections"] = result.get("empty_sections", [])
        if result["state"] == "failed":
            run["failed_step"], run["reason"] = result.get("stage"), result.get("reason")
    if status == "failed" and not run["reason"]:  # the pipeline did not start (not found, no uv, no database)
        run["result"], run["failed_step"] = "failed", "start"
        run["reason"] = (job.last_error or "unknown error").splitlines()[-1][:300]
    return run


_JOB_COLUMNS = "job_id, status, created_at, updated_at, payload, last_error"


def list_ingestion_runs(engine: Engine, limit: int, offset: int = 0) -> list[dict]:
    """Ingestion status for the upload page: the job queue joined with what the pipeline reported (newest first)."""
    with engine.connect() as conn:
        jobs = conn.execute(text(
            f"SELECT {_JOB_COLUMNS} FROM app.jobs WHERE type = 'ingest_run' "
            "ORDER BY created_at DESC, job_id LIMIT :limit OFFSET :offset"),
            {"limit": limit, "offset": offset}).all()
        return [_run_row(conn, job) for job in jobs]


def retry_ingestion_run(engine: Engine, run_id: str) -> dict:
    """Queue a failed upload again with the same file and details. The old run stays in the list."""
    with engine.connect() as conn:
        job = conn.execute(text(
            f"SELECT {_JOB_COLUMNS} FROM app.jobs WHERE job_id = :id AND type = 'ingest_run'"),
            {"id": run_id}).first()
    if job is None:
        raise LookupError(f"No ingestion run {run_id}")
    if _RUN_STATUS.get(job.status) != "failed":
        raise RetryError("Only a failed run can be retried")
    if not (job.payload or {}).get("blob_path"):
        raise RetryError("This run has no file to load again")
    new_id = enqueue(engine, "ingest_run", job.payload)
    with engine.connect() as conn:
        new_job = conn.execute(text(f"SELECT {_JOB_COLUMNS} FROM app.jobs WHERE job_id = :id"), {"id": new_id}).first()
        return _run_row(conn, new_job)


def refresh_stale_cases(engine: Engine, ingest_url: str | None) -> list[str]:
    """Learned cases whose documents changed, were removed or are gone become stale and leave the fast path
    (tiers 1 and 2); a published one also leaves search. Called after a load, a remove and a restore."""
    from app.modules.retrieval.fastpath.service import mark_stale

    ingest_engine = create_engine(ingest_url) if ingest_url else None
    try:
        return mark_stale(engine, ingest_engine)
    finally:
        if ingest_engine is not None:
            ingest_engine.dispose()


def set_removed(engine: Engine, ingest_url: str | None, doc_id: str, removed: bool, actor: str) -> dict:
    """Take a document out of search (`removed`) or put it back (`active`). Audited; restore is the undo."""
    if not ingest_url:
        raise DocumentError("Changing documents needs the ingest database login (DATABASE_URL_INGEST)")
    document = find_document(engine, doc_id)
    if document is None:
        raise LookupError(f"No document {doc_id}")
    if document["doc_type"] not in DOC_TYPES:
        raise DocumentError("Learned cases and fault records are managed by the learning loop, not here")
    old, new = ("active", "removed") if removed else ("removed", "active")
    if document["status"] != old:
        raise DocumentError(f"The document is {document['status']}, not {old}")
    ingest_engine = create_engine(ingest_url)  # only the ingest login may write kb.* (D-053)
    try:
        with ingest_engine.begin() as conn:
            conn.execute(text("UPDATE kb.documents SET status = :new WHERE doc_id = :d AND status = :old"),
                         {"new": new, "d": doc_id, "old": old})
    finally:
        ingest_engine.dispose()
    get_audit_writer().write(AuditEntry(
        actor=actor, action="kb.document_removed" if removed else "kb.document_restored", entity=doc_id,
        before={"status": old}, after={"status": new},
        inverse_op={"op": "kb.restore" if removed else "kb.remove", "doc_id": doc_id}))
    stale = refresh_stale_cases(engine, ingest_url)
    return {**document, "status": new, "stale_cases": stale}
