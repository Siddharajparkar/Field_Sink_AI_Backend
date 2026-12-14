"""Photo cases (task 643, M1): make the photos of a gate-passed case findable by description.

What is indexed is TEXT: the photo captions plus the case. The picture and its location never enter the knowledge base.
Only photos with consent and an accepted status are used. `publish_case` calls `publish_image_case`; withdrawing a
case withdraws its photo entry too.

Who sees the photo itself: the database rule for app.uploads decides (an engineer: tickets assigned to them; lead and
admin: all). Others get the case and its captions without links.
"""
from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction
from app.modules.learning.pii import redact
from app.modules.learning.summary import CaseSummary
from app.modules.retrieval.service import search
from app.providers.blobstore.interface import BlobStorePort
from app.providers.embedder.interface import EmbedderPort
from app.providers.vectorstore.interface import VectorDoc
from app.providers.vectorstore.pgvector import PgVectorStore

SYSTEM = RlsContext.system()
USABLE_STATUSES = ("accepted", "verified")  # set by the upload checks (tasks 401, 641)
MAX_PHOTOS = 6
LINK_SECONDS = 300
READERS = ("engineer", "lead", "admin", "system")

_PHOTOS = (
    "SELECT u.upload_id, u.caption, u.extracted_code, u.blob_path FROM app.uploads u "
    "WHERE u.ticket_id = :t AND u.consent IS TRUE AND u.status = ANY(:s) AND u.caption IS NOT NULL "
    "ORDER BY u.created_at, u.upload_id LIMIT :n")


def image_doc_id(case_id: str) -> str:
    return f"img-{case_id}"


def publish_image_case(engine: Engine, ingest_engine: Engine, case_id: str, embedder: EmbedderPort) -> str | None:
    """Returns the chunk id, or None when the case has no usable photo. Safe to run again."""
    with rls_transaction(engine, SYSTEM) as conn:
        case = conn.execute(text("SELECT ticket_id, status, stale, summary, fingerprint FROM app.resolved_cases "
                                 "WHERE case_id = :c"), {"c": case_id}).first()
        if case is None or case.status not in ("probation", "active") or case.stale or not case.summary:
            raise ValueError(f"case {case_id} may not be published")
        photos = conn.execute(text(_PHOTOS), {"t": case.ticket_id, "s": list(USABLE_STATUSES), "n": MAX_PHOTOS}).all()
        names = [r.name for r in conn.execute(text(
            "SELECT name FROM svc.customers UNION SELECT name FROM svc.customer_contacts "
            "UNION SELECT name FROM svc.engineers UNION SELECT name FROM app.users")) if r.name]
    if not photos:
        return None
    summary = CaseSummary(**case.summary)
    lines = [f"Photo: {redact(p.caption, names)}" + (f" (code {p.extracted_code})" if p.extracted_code else "")
             for p in photos]
    body = "\n".join([*lines, summary.as_text()])
    vector = embedder.embed([body])[0]
    doc_id, chunk_id = image_doc_id(case_id), f"{image_doc_id(case_id)}:photo:0"
    with ingest_engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO kb.documents (doc_id, doc_type, title, product_id, version, content_hash, acl_role, status) "
            "VALUES (:d, 'image_case', :title, :p, '1', :h, 'engineer', 'active') ON CONFLICT (doc_id) DO UPDATE SET "
            "content_hash = EXCLUDED.content_hash, status = 'active'"),
            {"d": doc_id, "title": f"Photo case: {summary.fault_code or summary.fault_id}", "p": summary.model_id,
             "h": case.fingerprint})
    PgVectorStore(ingest_engine).upsert([VectorDoc(chunk_id, vector, {
        "text": body, "doc_id": doc_id, "section_ref": "photo", "content_hash": case.fingerprint,
        "acl_role": "engineer", "product_id": summary.model_id})])
    return chunk_id


def similar_photo_cases(engine: Engine, ctx: RlsContext, description: str, embedder: EmbedderPort,
                        blob: BlobStorePort, model_id: str | None = None, top_k: int = 3) -> list[dict]:
    """Earlier cases whose photos match a description (for example the words read from a new photo)."""
    if ctx.role not in READERS or not description.strip():
        return []
    hits = search(engine, ctx, description, embedder, product_id=model_id, doc_types=["image_case"], top_k=top_k)
    out = []
    for hit in hits:
        case_id = hit.doc_id.removeprefix("img-")
        with rls_transaction(engine, SYSTEM) as conn:
            case = conn.execute(text("SELECT ticket_id, fix FROM app.resolved_cases WHERE case_id = :c "
                                     "AND status IN ('probation', 'active') AND NOT stale"), {"c": case_id}).first()
        if case is None:
            continue
        with rls_transaction(engine, ctx) as conn:  # the caller's own rights decide which photos they may open
            photos = conn.execute(text(_PHOTOS), {"t": case.ticket_id, "s": list(USABLE_STATUSES),
                                                  "n": MAX_PHOTOS}).all()
        out.append({"case_id": case_id, "fix": case.fix, "description": hit.text.split("\nResolved case.")[0],
                    "chunk_id": hit.chunk_id,
                    "photos": [{"upload_id": p.upload_id, "url": blob.link(p.blob_path, LINK_SECONDS)}
                               for p in photos if p.blob_path]})
    return out
