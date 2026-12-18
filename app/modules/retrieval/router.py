"""Retrieval module routes: knowledge base admin. Phase 0: answers come from the fixture chunks."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.core.contract import contract_roles, guard
from app.core.deps import get_engine
from app.core.fixtures import NOW, cursor_param, limit_param, load, paginate
from app.core.security import Claims
from app.db.rls import RlsContext, rls_transaction
from app.modules.retrieval import service

GET_SECTION = contract_roles("getKbSection")

router = APIRouter(tags=["kb"])


@router.get("/kb/documents", operation_id="listKbDocuments", dependencies=guard("listKbDocuments"))
def list_kb_documents(doc_type: str | None = None, limit: int = Depends(limit_param),
                      cursor: str | None = Depends(cursor_param)):
    if engine := get_engine():
        with rls_transaction(engine, RlsContext.system()) as conn:  # the route is for the lead only
            rows = conn.execute(text(
                "SELECT doc_id, doc_type, coalesce(title, doc_id) AS title, coalesce(product_id, '') AS product_id, "
                "coalesce(version, '') AS version, status, coalesce(acl_role, 'engineer') AS acl_role, "
                "coalesce(required_certs, '') AS required_certs FROM kb.documents "
                "WHERE CAST(:t AS text) IS NULL OR doc_type = :t ORDER BY doc_id"), {"t": doc_type}).all()
        documents = []
        for row in rows:
            document = dict(row._mapping)
            document["required_certs"] = [c for c in document["required_certs"].split(";") if c]
            documents.append(document)
        return paginate(documents, limit, cursor)
    docs: dict[str, dict] = {}
    for c in load("kb_chunks"):
        docs.setdefault(c["doc_id"], {"doc_id": c["doc_id"], "doc_type": c["doc_type"], "title": c["title"],
                                      "product_id": c["product_id"], "version": c["version"], "status": "active"})
    return paginate([d for d in docs.values() if doc_type is None or d["doc_type"] == doc_type], limit, cursor)


@router.get("/kb/sections/{chunk_id}", operation_id="getKbSection")
def get_kb_section(chunk_id: str, claims: Claims = Depends(GET_SECTION)):
    """The page behind a citation chip (task 163). A section the caller may not read, an inactive document and a
    missing id all answer the same 404, so the answer never shows that a restricted section exists."""
    not_found = HTTPException(404, f"Section not found: {chunk_id}")
    engine = get_engine()
    if engine is None:  # dev mode without a database: the fixture chunks, with the same access rule
        found = next((c for c in load("kb_chunks") if c["chunk_id"] == chunk_id), None)
        if found is None or not service.role_may_read(claims.role, found.get("acl_role")):
            raise not_found
        return found
    chunk = service.get_section(engine, RlsContext.from_claims(claims), chunk_id)
    if chunk is None:
        raise not_found
    return {"chunk_id": chunk.chunk_id, "doc_id": chunk.doc_id, "section_ref": chunk.section_ref or "",
            "doc_type": chunk.doc_type or "", "product_id": chunk.product_id or "", "acl_role": chunk.acl_role or "public",
            "version": chunk.version or "", "title": chunk.title or "", "text": chunk.text}


@router.get("/kb/retrieval-logs", operation_id="listRetrievalLogs", dependencies=guard("listRetrievalLogs"))
def list_retrieval_logs(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    if engine := get_engine():
        with engine.connect() as conn:
            rows = conn.execute(text("SELECT * FROM app.retrieval_logs ORDER BY at DESC, log_id LIMIT 500")).all()
        return paginate([{"log_id": r.log_id, "query": r.query or "", "tier": r.tier or "", "hits": r.hits or 0,
                          "latency_ms": r.latency_ms or 0, "at": r.at.isoformat()} for r in rows], limit, cursor)
    return paginate([{"log_id": "rl-1", "query": "condenser not cooling", "tier": "hybrid", "hits": 3,
                      "latency_ms": 120, "at": NOW}], limit, cursor)
