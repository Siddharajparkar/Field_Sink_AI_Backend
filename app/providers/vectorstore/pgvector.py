"""PostgreSQL pgvector adapter for the VectorStore port (decision D-019, contract C2 version 2.0.0).

Chunks live in kb.chunks: chunk_text, embedding vector(1536) and a generated full-text column tsv.
Needs DATABASE_URL. Reading works with the app login; writing needs the ingest login (ingestion) or the migrator login.
"""
from sqlalchemy import Engine, text

from app.providers.vectorstore.interface import VectorDoc, VectorHit

IS_FAKE = False
DIMENSIONS = 1536
FILTER_COLUMNS = ("doc_id", "acl_role", "product_id")  # the only fields a caller may filter on


def vector_literal(vector: list[float]) -> str:
    if len(vector) != DIMENSIONS:
        raise ValueError(f"vector must have {DIMENSIONS} numbers, got {len(vector)}")
    return "[" + ",".join(repr(float(v)) for v in vector) + "]"


def _where(filters: dict | None) -> tuple[str, dict]:
    clauses, params = [], {}
    for key, value in (filters or {}).items():
        if key not in FILTER_COLUMNS:
            raise ValueError(f"cannot filter on {key}")
        clauses.append(f"{key} = :f_{key}")
        params[f"f_{key}"] = value
    return ("".join(f" AND {c}" for c in clauses), params)


class PgVectorStore:
    dimensions = DIMENSIONS

    def __init__(self, engine: Engine):
        self.engine = engine

    def upsert(self, docs: list[VectorDoc]) -> None:
        sql = text(
            "INSERT INTO kb.chunks (chunk_id, doc_id, section_ref, chunk_text, embedding, content_hash, "
            "acl_role, product_id, index_status) VALUES (:id, :doc_id, :section_ref, :chunk_text, "
            "CAST(:embedding AS public.vector), :content_hash, :acl_role, :product_id, :index_status) "
            "ON CONFLICT (chunk_id) DO UPDATE SET doc_id = EXCLUDED.doc_id, section_ref = EXCLUDED.section_ref, "
            "chunk_text = EXCLUDED.chunk_text, embedding = EXCLUDED.embedding, "
            "content_hash = EXCLUDED.content_hash, acl_role = EXCLUDED.acl_role, "
            "product_id = EXCLUDED.product_id, index_status = EXCLUDED.index_status")
        rows = [{"id": d.id, "doc_id": d.fields.get("doc_id"), "section_ref": d.fields.get("section_ref"),
                 "chunk_text": d.fields.get("text"), "embedding": vector_literal(d.vector),
                 "content_hash": d.fields.get("content_hash"), "acl_role": d.fields.get("acl_role"),
                 "product_id": d.fields.get("product_id"), "index_status": d.fields.get("index_status", "indexed")}
                for d in docs]
        with self.engine.begin() as conn:
            for row in rows:  # one id replaces itself: a re-run changes nothing
                conn.execute(sql, row)

    def _hits(self, rows) -> list[VectorHit]:
        return [VectorHit(r.chunk_id, float(r.score), {
            "text": r.chunk_text, "doc_id": r.doc_id, "section_ref": r.section_ref,
            "acl_role": r.acl_role, "product_id": r.product_id}) for r in rows]

    def search(self, vector: list[float], top_k: int = 5, filters: dict | None = None) -> list[VectorHit]:
        where, params = _where(filters)
        sql = text(
            "SELECT chunk_id, doc_id, section_ref, chunk_text, acl_role, product_id, "
            "1 - (embedding <=> CAST(:q AS public.vector)) AS score FROM kb.chunks "
            f"WHERE embedding IS NOT NULL{where} ORDER BY embedding <=> CAST(:q AS public.vector) LIMIT :k")
        with self.engine.connect() as conn:
            return self._hits(conn.execute(sql, {"q": vector_literal(vector), "k": top_k, **params}))

    def search_keyword(self, query: str, top_k: int = 5, filters: dict | None = None) -> list[VectorHit]:
        where, params = _where(filters)
        sql = text(
            "SELECT chunk_id, doc_id, section_ref, chunk_text, acl_role, product_id, "
            "ts_rank(tsv, plainto_tsquery('simple', :q)) AS score FROM kb.chunks "
            f"WHERE tsv @@ plainto_tsquery('simple', :q){where} ORDER BY score DESC LIMIT :k")
        with self.engine.connect() as conn:
            return self._hits(conn.execute(sql, {"q": query, "k": top_k, **params}))

    def delete(self, ids: list[str]) -> None:
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM kb.chunks WHERE chunk_id = ANY(:ids)"), {"ids": ids})


def create() -> PgVectorStore:
    from app.core.deps import get_engine

    engine = get_engine()
    if engine is None:
        raise RuntimeError("The pgvector adapter needs DATABASE_URL.")
    return PgVectorStore(engine)
