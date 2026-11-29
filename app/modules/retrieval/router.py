"""Retrieval module routes: knowledge base admin. Phase 0: answers come from the fixture chunks."""
from fastapi import APIRouter, Depends, HTTPException

from app.core.contract import guard
from app.core.fixtures import NOW, cursor_param, limit_param, load, paginate

router = APIRouter(tags=["kb"])


@router.get("/kb/documents", operation_id="listKbDocuments", dependencies=guard("listKbDocuments"))
def list_kb_documents(doc_type: str | None = None, limit: int = Depends(limit_param),
                      cursor: str | None = Depends(cursor_param)):
    docs: dict[str, dict] = {}
    for c in load("kb_chunks"):
        docs.setdefault(c["doc_id"], {"doc_id": c["doc_id"], "doc_type": c["doc_type"], "title": c["title"],
                                      "product_id": c["product_id"], "version": c["version"], "status": "active"})
    return paginate([d for d in docs.values() if doc_type is None or d["doc_type"] == doc_type], limit, cursor)


@router.get("/kb/sections/{chunk_id}", operation_id="getKbSection", dependencies=guard("getKbSection"))
def get_kb_section(chunk_id: str):
    found = next((c for c in load("kb_chunks") if c["chunk_id"] == chunk_id), None)
    if found is None:
        raise HTTPException(404, f"Section not found: {chunk_id}")
    return found


@router.get("/kb/retrieval-logs", operation_id="listRetrievalLogs", dependencies=guard("listRetrievalLogs"))
def list_retrieval_logs(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate([{"log_id": "rl-1", "query": "condenser not cooling", "tier": "hybrid", "hits": 3,
                      "latency_ms": 120, "at": NOW}], limit, cursor)
