"""Hybrid retrieval over kb.chunks (tasks 162 and 550, decision D-019, contract C2).

One SQL statement returns two ranked lists: full-text (tsv, GIN) and vector (embedding, HNSW, cosine). The access
rules are inside that statement: only active documents, only chunks the caller's role may read, and the optional
product and document-type filters. Row-level security (migration 0004) repeats the access rule as a second guard,
so run the search through `rls_transaction` (the `search` helper does).

The two lists are merged by reciprocal rank fusion (RRF) in plain Python (`fuse`), then cut to the top results.

    from app.core import prompts
from app.modules.retrieval.service import search
    hits = search(engine, ctx, "condenser not cooling", embedder, product_id="x100")
"""
import hashlib
import logging
import re
import time
import uuid
from dataclasses import dataclass, field

from sqlalchemy import Engine, bindparam, text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.types import Text

from app.core import prompts
from app.db.rls import RlsContext, rls_transaction
from app.modules.learning import recency
from app.providers.embedder.interface import EmbedderPort
from app.providers.llm.interface import LLMPort
from app.providers.reranker.fake import KeepOrder
from app.providers.vectorstore.pgvector import DIMENSIONS, vector_literal

log = logging.getLogger(__name__)

STAFF_ROLES = ("lead", "admin", "system")  # same list as the policies in migration 0004
RRF_K = 60  # the usual constant of reciprocal rank fusion; a rank counts 1 / (k + rank)
POOL = 50  # candidates taken from each list before fusion
DEFAULT_TOP_K = 8
PROMPT_FILE = "retrieval/query_rewrite.v1.txt"  # under prompts/, read through app.core.prompts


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
    acl_role: str | None = None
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
SELECT h.src, h.rnk, h.raw, c.chunk_id, c.doc_id, c.section_ref, c.chunk_text, c.product_id, c.acl_role,
       d.doc_type, d.title, d.version
FROM (SELECT * FROM kw UNION ALL SELECT * FROM vec) h
JOIN kb.chunks c ON c.chunk_id = h.chunk_id
JOIN kb.documents d ON d.doc_id = c.doc_id
"""

# The access rule. It is the same rule as migration 0004, written out so the query never depends on RLS alone.
_ACCESS = (
    "d.status = 'active' AND coalesce(c.index_status, 'indexed') = 'indexed' "
    "AND (:staff OR c.acl_role IS NULL OR c.acl_role = 'public' OR c.acl_role = :role "
    "OR (c.acl_role = 'restricted' AND app.holds_certificates(d.product_id, d.required_certs))) "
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


def role_may_read(role: str, acl_role: str | None) -> bool:
    """The access rule in Python (same as the SQL and as migration 0004). Used where there is no database (dev mode)."""
    return bool(role) and (_can_read_everything(role) or acl_role in (None, "public", role))


def cleared_documents(engine: Engine, ctx: RlsContext) -> set[str]:
    """Restricted documents this caller may read: all for staff, for an engineer those they are certified for."""
    with rls_transaction(engine, ctx) as conn:
        rows = conn.execute(text("SELECT doc_id FROM kb.documents WHERE acl_role = 'restricted' "
                                 "AND (:staff OR app.holds_certificates(product_id, required_certs))"),
                            {"staff": _can_read_everything(ctx.role)}).all()
    return {r.doc_id for r in rows}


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
                          keyword_rank=e["kw"], acl_role=r.acl_role))
    hits.sort(key=lambda h: (-h.score, h.chunk_id))  # equal scores keep a stable order
    return hits[:top_k]


_SECTION_SQL = """
SELECT c.chunk_id, c.doc_id, c.section_ref, c.chunk_text, c.product_id, c.acl_role, d.doc_type, d.title, d.version
FROM kb.chunks c JOIN kb.documents d ON d.doc_id = c.doc_id
WHERE c.chunk_id = :chunk_id AND {access}
"""


def get_section(engine: Engine, ctx: RlsContext, chunk_id: str) -> Chunk | None:
    """One chunk by id, if this caller may read it; None otherwise. None covers 'does not exist', 'document is not
    active' and 'your role may not read it' alike, so the API can answer 404 for all three and never reveal which."""
    if not ctx.role:
        raise ValueError("reading a section needs the caller's role")
    stmt = text(_SECTION_SQL.format(access=_ACCESS)).bindparams(bindparam("doc_types", type_=ARRAY(Text)))
    with rls_transaction(engine, ctx) as conn:
        r = conn.execute(stmt, {"chunk_id": chunk_id, "role": ctx.role, "staff": _can_read_everything(ctx.role),
                                "product": None, "doc_types": None}).first()
    if r is None:
        return None
    return Chunk(chunk_id=r.chunk_id, doc_id=r.doc_id, section_ref=r.section_ref, text=r.chunk_text,
                 doc_type=r.doc_type, title=r.title, product_id=r.product_id, version=r.version, score=1.0,
                 acl_role=r.acl_role)


# ---------------- similar closed work orders and resolved cases (task 164) ----------------
_SIMILAR_HISTORY_SQL = """
SELECT h.history_id AS case_id, h.fix, h.hours::float8 AS hours, (a.model_id IS NOT NULL AND a.model_id = :model) AS same_model
FROM svc.work_orders_history h LEFT JOIN svc.assets a ON a.asset_id = h.asset_id
WHERE h.fault_id = :fault AND h.fix IS NOT NULL
"""
_SIMILAR_CASES_SQL = """
SELECT case_id, fix, hours::float8 AS hours, last_confirmed_at, success_count, superseded_by FROM app.resolved_cases
WHERE fault_id = :fault AND status = 'active' AND NOT stale AND fix IS NOT NULL
"""
SCORE_SAME_FAULT_AND_MODEL = 1.0  # a closed work order for the same fault on the same model
SCORE_SAME_FAULT = 0.7  # same fault, another (or unknown) model
SCORE_RESOLVED_CASE = 0.9  # an approved resolved case for the fault (cases carry no model)


def similar_cases(engine: Engine, ctx: RlsContext, fault_id: str, model_id: str | None = None,
                  top_k: int = DEFAULT_TOP_K) -> list[dict]:
    """Closed work orders (svc.work_orders_history) and ACTIVE resolved cases (app.resolved_cases) for a fault.
    A candidate, probation-failed or demoted case is never returned. The fixed scores are explained above; ties
    are broken by id so the order is stable. Returns dicts: case_id, fix, hours, score, source."""
    if not ctx.role:
        raise ValueError("a search needs the caller's role")
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    with rls_transaction(engine, ctx) as conn:
        history = conn.execute(text(_SIMILAR_HISTORY_SQL), {"fault": fault_id, "model": model_id}).all()
        cases = conn.execute(text(_SIMILAR_CASES_SQL), {"fault": fault_id}).all()
    out = [{"case_id": r.case_id, "fix": r.fix, "hours": r.hours, "source": "work_order",
            "score": SCORE_SAME_FAULT_AND_MODEL if (model_id and r.same_model) else SCORE_SAME_FAULT} for r in history]
    window, weight = recency.settings()  # a recent confirmed fix a little ahead, a replaced one a little behind
    out += [{"case_id": r.case_id, "fix": r.fix, "hours": r.hours, "source": "resolved_case",
             "score": SCORE_RESOLVED_CASE + (0.1 * weight if recency.is_recent(r.last_confirmed_at, r.success_count, window, weight) else 0.0)
             - (0.05 if r.superseded_by else 0.0)} for r in cases]
    out.sort(key=lambda c: (-c["score"], c["case_id"]))
    return out[:top_k]


def propose_candidate(engine: Engine, ctx: RlsContext, title: str, body: str, ticket_id: str) -> dict:
    """Store a proposed knowledge entry as a CANDIDATE resolved case. It is never a chunk and never returned by
    search or by `similar_cases` until the automatic gates (tasks 700, 701) make it active. The same proposal twice
    gives the same case (the fingerprint is unique). The real duplicate rules are tasks 562 to 564."""
    if not ctx.role or ctx.role == "anonymous":
        raise PermissionError("proposing an entry needs a signed-in caller")
    fingerprint = "proposal:" + hashlib.sha256(f"{ticket_id}\n{title.strip()}\n{body.strip()}".encode()).hexdigest()[:40]
    case_id = f"cand-{uuid.uuid4().hex[:12]}"
    with rls_transaction(engine, ctx) as conn:
        conn.execute(text(
            "INSERT INTO app.resolved_cases (case_id, ticket_id, fingerprint, status, fix) "
            "VALUES (:id, :ticket, :fp, 'candidate', :fix) ON CONFLICT (fingerprint) DO NOTHING"),
            {"id": case_id, "ticket": ticket_id, "fp": fingerprint, "fix": f"{title.strip()}: {body.strip()}"})
        row = conn.execute(text("SELECT case_id, status FROM app.resolved_cases WHERE fingerprint = :fp"),
                           {"fp": fingerprint}).one()
    return {"case_id": row.case_id, "status": row.status}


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


@dataclass(frozen=True)
class RewriteResult:
    query: str  # the text to search with (the original question when the rewrite was not used)
    rewritten: bool
    reason: str  # "ok", or why the original question was kept: "empty", "error"
    tokens_in: int = 0
    tokens_out: int = 0


@dataclass(frozen=True)
class SearchResult:
    hits: list[Chunk]
    query_used: str
    rewrite: RewriteResult | None  # None when no rewrite was asked for


def load_prompt(name: str = PROMPT_FILE) -> str:
    return prompts.load(name)


def _clean(raw: str, max_chars: int) -> str:
    """One line of plain words: first non-empty line, labels, quotes and list marks removed, cut at a word end."""
    line = next((ln for ln in raw.splitlines() if ln.strip()), "")
    line = re.sub(r"^\s*(search query|query)\s*:\s*", "", line.strip(), flags=re.IGNORECASE)
    line = re.sub(r"^[\s\-*>\d.)]+", "", line).strip(" \t\"'`")
    line = re.sub(r"\s+", " ", line)
    if len(line) > max_chars:
        line = line[:max_chars].rsplit(" ", 1)[0]
    return line


def rewrite_query(llm: LLMPort, question: str, history: list[dict] | None = None, *, max_history_turns: int = 6,
                  max_chars: int = 300, model: str | None = None) -> RewriteResult:
    """Ask the LLM for a short standalone search query. Any problem keeps the original question, so a failing
    model can slow a search down but never stop it. The question and history go in as data, after the prompt."""
    turns = [m for m in (history or []) if m.get("role") in ("user", "assistant") and m.get("content")]
    context = "\n".join(f"{m['role']}: {m['content']}" for m in turns[-max_history_turns:])
    user = (f"Conversation so far:\n{context}\n\n" if context else "") + f"Question: {question}"
    try:
        result = llm.complete([{"role": "system", "content": load_prompt()}, {"role": "user", "content": user}],
                              model=model)
    except Exception:
        log.warning("query rewrite failed; the original question is used", exc_info=True)
        return RewriteResult(question, False, "error")
    query = _clean(result.text or "", max_chars)
    if not query:
        return RewriteResult(question, False, "empty", result.tokens_in, result.tokens_out)
    return RewriteResult(query, True, "ok", result.tokens_in, result.tokens_out)


def run_search(engine: Engine, ctx: RlsContext, question: str, embedder: EmbedderPort, *, llm: LLMPort | None = None,
               history: list[dict] | None = None, top_k: int | None = None, min_score: float | None = None,
               product_id: str | None = None, doc_types: list[str] | None = None, config=None,
               reranker=None, product_hint: str | None = None) -> SearchResult:
    """Optionally rewrite the question (when `llm` is given), embed it, search with the caller's rights, log it.
    `config` is the config service (optional): it supplies `retrieval.top_k` and `retrieval.min_score`.
    The keyword list uses the words of both the question and the rewrite, so a fault code the person typed is kept.
    `reranker` (K11): when given, or when one is selected (ADAPTERS__RERANKER), a wider pool is fetched and put in
    a better order; `product_hint` is the product being asked about (an order hint, not a filter)."""
    if top_k is None:
        top_k = int(config.get("retrieval.top_k")) if config is not None else DEFAULT_TOP_K
    if min_score is None:
        min_score = float(config.get("retrieval.min_score") or 0.0) if config is not None else 0.0
    started = time.perf_counter()
    rewrite = rewrite_query(llm, question, history) if llm is not None else None
    query_used = rewrite.query if rewrite else question
    keyword_text = f"{question} {rewrite.query}" if rewrite and rewrite.rewritten else question
    vector = embedder.embed([query_used])[0]
    if reranker is None:
        from app.providers import (
            registry,  # here: the registry is not needed by the plain search tests
        )

        reranker = registry.get_adapter("reranker")
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    reordering = not isinstance(reranker, KeepOrder)
    pool = min(max(top_k * 2, 10), POOL) if reordering else top_k
    with rls_transaction(engine, ctx) as conn:
        hits = hybrid_search(conn, ctx, keyword_text, vector, top_k=pool, min_score=min_score,
                             product_id=product_id, doc_types=doc_types)
        hits = recency.boost_hits(conn, hits, config)  # recent learned fixes a little higher; nothing removed
    if reordering:
        hits = reranker.rerank(question, hits, top_k, product_hint or product_id)
    hits = _without_orders(hits)
    tier = "hybrid+rewrite" if rewrite and rewrite.rewritten else "hybrid"
    log_search(engine, question, tier, len(hits), int((time.perf_counter() - started) * 1000))
    return SearchResult(hits, query_used, rewrite)


def _without_orders(hits: list[Chunk]) -> list[Chunk]:
    """A passage that tries to give the assistant orders is never used, whoever asked (B3)."""
    if not hits:
        return hits
    from app.providers import registry

    safe = registry.get_adapter("guard").check_documents([h.text for h in hits])
    for hit, ok in zip(hits, safe, strict=True):
        if not ok:
            log.warning("passage %s looks like hidden instructions; left out", hit.chunk_id)
    return [hit for hit, ok in zip(hits, safe, strict=True) if ok]


def search(engine: Engine, ctx: RlsContext, query: str, embedder: EmbedderPort, **kwargs) -> list[Chunk]:
    """Same as `run_search`, returning only the chunks."""
    return run_search(engine, ctx, query, embedder, **kwargs).hits
