"""Hybrid retrieval over kb.chunks (tasks 162 and 550, decision D-019, contract C2).

One SQL statement returns two ranked lists: full-text (tsv, GIN) and vector (embedding, HNSW, cosine). The access
rules are inside that statement: only active documents, only chunks the caller's role may read, and the optional
product and document-type filters. Row-level security (migration 0004) repeats the access rule as a second guard,
so run the search through `rls_transaction` (the `search` helper does).

The two lists are merged by reciprocal rank fusion (RRF) in plain Python (`fuse`), then cut to the top results.

    from app.modules.retrieval.service import search
    hits = search(engine, ctx, "condenser not cooling", embedder, product_id="x100")
"""
import logging
import re
import time
from dataclasses import dataclass, field

from sqlalchemy import Engine, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.types import Text

from app.db.rls import RlsContext, rls_transaction
from app.providers.embedder.interface import EmbedderPort
from app.providers.vectorstore.pgvector import DIMENSIONS, vector_literal

log = logging.getLogger(__name__)

STAFF_ROLES = ("lead", "admin", "system")  # same list as the policies in migration 0004
RRF_K = 60  # the usual constant of reciprocal rank fusion; a rank counts 1 / (k + rank)
POOL = 50  # candidates taken from each list before fusion
DEFAULT_TOP_K = 8


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    section_ref: str | None
    text: str
    doc_type: str | None
    title: str | None
    product_id: str | None
    version: str | None
    score: float  # fused (RRF) score; higher is better
    sources: tuple[str, ...] = ()  # which lists found it: "keyword", "vector"
    vector_similarity: float | None = None  # cosine similarity, when the vector list found it
    keyword_rank: float | None = None  # ts_rank, when the keyword list found it
    extra: dict = field(default_factory=dict)


_SQL = """
WITH q AS (SELECT CAST(:qvec AS public.vector) AS v, to_tsquery('simple', :qtext) AS t),
kw AS (
  SELECT 'keyword' AS src, c.chunk_id, ts_rank(c.tsv, q.t)::float8 AS raw,
         row_number() OVER (ORDER BY ts_rank(c.tsv, q.t) DESC, c.chunk_id) AS rnk
  FROM kb.chunks c JOIN kb.documents d ON d.doc_id = c.doc_id, q
  WHERE c.tsv @@ q.t AND {access}
  ORDER BY raw DESC, c.chunk_id LIMIT :pool
),
vec AS (
  SELECT 'vector' AS src, c.chunk_id, (1 - (c.embedding <=> q.v))::float8 AS raw,
         row_number() OVER (ORDER BY c.embedding <=> q.v, c.chunk_id) AS rnk
  FROM kb.chunks c JOIN kb.documents d ON d.doc_id = c.doc_id, q
  WHERE c.embedding IS NOT NULL AND {access}
  ORDER BY c.embedding <=> q.v, c.chunk_id LIMIT :pool
)
SELECT h.src, h.rnk, h.raw, c.chunk_id, c.doc_id, c.section_ref, c.chunk_text, c.product_id,
       d.doc_type, d.title, d.version
FROM (SELECT * FROM kw UNION ALL SELECT * FROM vec) h
JOIN kb.chunks c ON c.chunk_id = h.chunk_id
JOIN kb.documents d ON d.doc_id = c.doc_id
"""

# The access rule. It is the same rule as migration 0004, written out so the query never depends on RLS alone.
_ACCESS = (
    "d.status = 'active' AND coalesce(c.index_status, 'indexed') = 'indexed' "
    "AND (:staff OR c.acl_role IS NULL OR c.acl_role = 'public' OR c.acl_role = :role) "
    "AND (CAST(:product AS text) IS NULL OR c.product_id = :product) "
    "AND (CAST(:doc_types AS text[]) IS NULL OR d.doc_type = ANY(CAST(:doc_types AS text[])))"
)


_FILLER = frozenset((
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "do", "does", "for", "from", "how", "i",
    "if", "in", "is", "it", "its", "my", "no", "not", "of", "on", "or", "so", "that", "the", "then",
    "there", "this", "to", "was", "we", "what", "when", "where", "which", "why", "with", "you",
    "your",
))


def keyword_query(query: str) -> str:
    """The words of a question joined with OR, for `to_tsquery`. Any matching word counts (ts_rank then prefers chunks
    that match more of them); filler words and one-letter tokens are dropped. Only letters and digits survive, so the
    text can never be read as query syntax. An empty result means the keyword list finds nothing."""
    words = dict.fromkeys(w for w in re.findall(r"[^\W_]+", query.lower()) if len(w) > 1 and w not in _FILLER)
    return " | ".join(words)


def fuse(ranked_lists: list[list[str]], k: int = RRF_K) -> dict[str, float]:
    """Reciprocal rank fusion: each list gives 1 / (k + rank) to every id in it (rank starts at 1)."""
    scores: dict[str, float] = {}
    for ids in ranked_lists:
        for rank, chunk_id in enumerate(ids, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return scores


def _can_read_everything(role: str) -> bool:
    return role in STAFF_ROLES


def hybrid_search(conn, ctx: RlsContext, query: str, query_vector: list[float], *, top_k: int = DEFAULT_TOP_K,
                  min_score: float = 0.0, product_id: str | None = None,
                  doc_types: list[str] | None = None) -> list[Chunk]:
    """Run the one SQL on an open connection (already inside `rls_transaction`) and fuse the two ranked lists.

    `min_score` is a floor on the cosine similarity of vector matches: a chunk found only by the vector list with
    a lower similarity is dropped. A chunk the keyword list found is always kept (the words matched).
    """
    if not ctx.role:
        raise ValueError("a search needs the caller's role")
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    if len(query_vector) != DIMENSIONS:
        raise ValueError(f"query vector must have {DIMENSIONS} numbers, got {len(query_vector)}")
    stmt = text(_SQL.format(access=_ACCESS)).bindparams(bindparam("doc_types", type_=ARRAY(Text)))
    rows = conn.execute(stmt, {
        "qvec": vector_literal(query_vector), "qtext": keyword_query(query), "pool": POOL, "role": ctx.role,
        "staff": _can_read_everything(ctx.role), "product": product_id, "doc_types": doc_types or None,
    }).all()

    lists: dict[str, list[tuple[int, str]]] = {"keyword": [], "vector": []}
    info: dict[str, dict] = {}
    for r in rows:
        lists[r.src].append((r.rnk, r.chunk_id))
        entry = info.setdefault(r.chunk_id, {"row": r, "sources": [], "sim": None, "kw": None})
        entry["sources"].append(r.src)
        if r.src == "vector":
            entry["sim"] = r.raw
        else:
            entry["kw"] = r.raw
    ordered = [[cid for _, cid in sorted(lst)] for lst in lists.values()]
    scores = fuse(ordered)

    hits = []
    for chunk_id, score in scores.items():
        e = info[chunk_id]
        if "keyword" not in e["sources"] and (e["sim"] is None or e["sim"] < min_score):
            continue
        r = e["row"]
        hits.append(Chunk(chunk_id=chunk_id, doc_id=r.doc_id, section_ref=r.section_ref, text=r.chunk_text,
                          doc_type=r.doc_type, title=r.title, product_id=r.product_id, version=r.version,
                          score=score, sources=tuple(sorted(e["sources"])), vector_similarity=e["sim"],
                          keyword_rank=e["kw"]))
    hits.sort(key=lambda h: (-h.score, h.chunk_id))  # equal scores keep a stable order
    return hits[:top_k]


def log_search(engine: Engine, query: str, tier: str, hits: int, latency_ms: int) -> None:
    """One row in app.retrieval_logs for every search. A failure to log never breaks the search."""
    try:
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO app.retrieval_logs (log_id, query, tier, hits, latency_ms) "
                "VALUES (gen_random_uuid()::text, :q, :tier, :hits, :ms)"),
                {"q": query, "tier": tier, "hits": hits, "ms": latency_ms})
    except Exception:
        log.warning("could not write app.retrieval_logs (the login may lack the right)", exc_info=True)


def search(engine: Engine, ctx: RlsContext, query: str, embedder: EmbedderPort, *, top_k: int | None = None,
           min_score: float | None = None, product_id: str | None = None, doc_types: list[str] | None = None,
           config=None) -> list[Chunk]:
    """Embed the query, search with the caller's rights, log the search. `config` is the config service (optional):
    it supplies `retrieval.top_k` and `retrieval.min_score` when the caller does not pass them."""
    if top_k is None:
        top_k = int(config.get("retrieval.top_k")) if config is not None else DEFAULT_TOP_K
    if min_score is None:
        min_score = float(config.get("retrieval.min_score") or 0.0) if config is not None else 0.0
    started = time.perf_counter()
    vector = embedder.embed([query])[0]
    with rls_transaction(engine, ctx) as conn:
        hits = hybrid_search(conn, ctx, query, vector, top_k=top_k, min_score=min_score,
                             product_id=product_id, doc_types=doc_types)
    log_search(engine, query, "hybrid", len(hits), int((time.perf_counter() - started) * 1000))
    return hits
