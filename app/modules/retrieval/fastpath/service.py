"""Tier 1 (exact model and fault code), tier 2 (vector search over proven cases), staleness and shadow runs.

The gate, the same for both tiers: the case is ACTIVE, not stale, not under caution, and has no more failures than
successes. A case for another fault code is never returned. Off unless flags.fastpath_enabled is true.
"""
import logging
import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction
from app.modules.feedback.service import confidence
from app.modules.learning import recency
from app.modules.learning.service import case_chunk_id, case_doc_id, unpublish_case
from app.modules.retrieval.cases import READERS
from app.modules.retrieval.service import log_search, search
from app.providers.embedder.interface import EmbedderPort
from app.providers.vectorstore.pgvector import vector_literal

log = logging.getLogger(__name__)

SYSTEM = RlsContext.system()
ALTERNATIVES = 2
SHADOW_TOP = 4

_GATE = "c.status = 'active' AND NOT c.stale AND NOT c.caution AND c.failure_count <= c.success_count AND c.fix IS NOT NULL"
_COLUMNS = ("c.case_id, c.fix, c.hours::float8 AS hours, c.counts, c.success_count, c.failure_count, c.summary, "
            "c.fault_id, c.published_at, c.last_confirmed_at, c.superseded_by")


@dataclass(frozen=True)
class FastCase:
    case_id: str
    fix: str
    hours: float | None
    parts: list[str]
    occurrences: int
    successes: int
    failures: int
    success_rate: float | None  # None until a result was reported
    confidence: float
    citation: dict | None


@dataclass(frozen=True)
class FastHit:
    tier: str  # "fast1" or "fast2"
    case: FastCase
    alternatives: list[FastCase] = field(default_factory=list)
    similarity: float | None = None  # tier 2 only
    took_ms: int = 0


def _case(row) -> FastCase:
    tries = row.success_count + row.failure_count
    citation = None
    if row.published_at:
        citation = {"chunk_id": case_chunk_id(row.case_id), "doc_id": case_doc_id(row.case_id),
                    "section_ref": "fix", "doc_type": "resolved_case"}
    return FastCase(row.case_id, row.fix, row.hours, (row.summary or {}).get("parts", []), row.counts,
                    row.success_count, row.failure_count, row.success_count / tries if tries else None,
                    confidence(row.success_count, row.failure_count, False), citation)


def _words(value: str) -> set[str]:
    return {w for w in re.findall(r"[^\W_]+", (value or "").lower()) if len(w) > 2}


def symptom_match(case_symptoms: str, ticket_symptoms: str) -> float | None:
    """Share of the case's symptom words the ticket uses; None when one side has no symptoms (nothing to compare)."""
    case, ticket = _words(case_symptoms), _words(ticket_symptoms)
    return len(case & ticket) / len(case) if case and ticket else None


def tier1(engine: Engine, ctx: RlsContext, model_id: str, fault_id: str, symptoms: str = "",
          asset_id: str | None = None, min_overlap: float = 0.2) -> FastHit | None:
    """Exact match of model and fault code. Ranked by: seen on this asset before, symptom match, confidence,
    occurrences. A case whose symptoms clearly differ is left out."""
    started = time.perf_counter()
    if ctx.role not in READERS or not model_id or not fault_id:
        return None
    with rls_transaction(engine, ctx) as conn:
        rows = conn.execute(text(
            f"SELECT {_COLUMNS}, (CAST(:a AS text) IS NOT NULL AND (EXISTS (SELECT 1 FROM svc.tickets t "
            "WHERE t.ticket_id = c.ticket_id AND t.asset_id = :a) OR EXISTS (SELECT 1 FROM app.case_links l "
            "JOIN svc.tickets t ON t.ticket_id = l.duplicate_ticket_id WHERE l.case_id = c.case_id "
            "AND t.asset_id = :a))) AS same_asset "
            f"FROM app.resolved_cases c WHERE c.model_id = :m AND c.fault_id = :f AND {_GATE}"),
            {"m": model_id, "f": fault_id, "a": asset_id}).all()
    ranked = []
    window, weight = recency.settings()
    for row in rows:
        match = symptom_match((row.summary or {}).get("symptoms", ""), symptoms)
        if match is not None and match < min_overlap:
            continue
        case = _case(row)
        recent = recency.is_recent(row.last_confirmed_at, row.success_count, window, weight)
        # the newest confirmed fix for the fault and model wins; an older or replaced one only when nothing newer matches
        ranked.append(((not row.same_asset, *recency.rank_key(recent, row.superseded_by), -(match or 0.0),
                        -case.confidence, -case.occurrences, case.case_id), case))
    if not ranked:
        return None
    ordered = [case for _, case in sorted(ranked, key=lambda pair: pair[0])]
    return FastHit("fast1", ordered[0], ordered[1:1 + ALTERNATIVES], took_ms=int((time.perf_counter() - started) * 1000))


def tier2(engine: Engine, ctx: RlsContext, question: str, embedder: EmbedderPort, model_id: str | None = None,
          fault_id: str | None = None, threshold: float = 0.9) -> FastHit | None:
    """One vector search over the published chunks of gate-passed cases. With a known fault code only that code."""
    started = time.perf_counter()
    if ctx.role not in READERS or not question.strip():
        return None
    vector = vector_literal(embedder.embed([question])[0])
    with rls_transaction(engine, ctx) as conn:
        rows = conn.execute(text(
            f"SELECT {_COLUMNS}, (1 - (k.embedding <=> CAST(:q AS public.vector)))::float8 AS similarity "
            "FROM kb.chunks k JOIN kb.documents d ON d.doc_id = k.doc_id "
            "JOIN app.resolved_cases c ON d.doc_id = 'case-' || c.case_id "
            f"WHERE d.doc_type = 'resolved_case' AND d.status = 'active' AND {_GATE} "
            "AND (CAST(:m AS text) IS NULL OR c.model_id = :m) AND (CAST(:f AS text) IS NULL OR c.fault_id = :f) "
            "ORDER BY k.embedding <=> CAST(:q AS public.vector), c.case_id LIMIT :n"),
            {"q": vector, "m": model_id, "f": fault_id, "n": 1 + ALTERNATIVES}).all()
    rows = [r for r in rows if r.similarity >= threshold]
    if not rows:
        return None
    return FastHit("fast2", _case(rows[0]), [_case(r) for r in rows[1:]], similarity=rows[0].similarity,
                   took_ms=int((time.perf_counter() - started) * 1000))


def lookup(engine: Engine, ctx: RlsContext, config, *, question: str, embedder: EmbedderPort,
           model_id: str | None = None, fault_id: str | None = None, asset_id: str | None = None) -> FastHit | None:
    """Tier 1, then tier 2. None means: use the normal search. Every try is logged with its tier and time."""
    if not config.get("flags.fastpath_enabled"):
        return None
    started = time.perf_counter()
    hit = tier1(engine, ctx, model_id, fault_id, question, asset_id,
                float(config.get("learning.fastpath_symptom_overlap")))
    hit = hit or tier2(engine, ctx, question, embedder, model_id, fault_id,
                       float(config.get("learning.fastpath_gate_threshold")))
    log_search(engine, question, hit.tier if hit else "fast_miss", 1 + len(hit.alternatives) if hit else 0,
               int((time.perf_counter() - started) * 1000))
    return hit


# ---------------- 632: staleness ----------------
def mark_stale(engine: Engine, ingest_engine: Engine | None = None) -> list[str]:
    """Mark cases whose source documents changed, were switched off or are gone. One run is enough. With
    `ingest_engine` their chunks also leave the search. Re-validation is done by the automatic gates (700, 671)."""
    with rls_transaction(engine, SYSTEM) as conn:
        documents = {r.doc_id: (r.v, r.status) for r in conn.execute(text(
            "SELECT doc_id, coalesce(content_hash, version, '') AS v, status FROM kb.documents"))}
        cases = conn.execute(text(
            "SELECT case_id, source_versions, published_at FROM app.resolved_cases "
            "WHERE NOT stale AND source_versions IS NOT NULL AND source_versions <> '{}'::jsonb")).all()
        changed = []
        for case in cases:
            why = []
            for doc_id, version in case.source_versions.items():
                now = documents.get(doc_id)
                if now is None:
                    why.append(f"{doc_id} was removed")
                elif now[1] != "active":
                    why.append(f"{doc_id} is not active")
                elif now[0] != version:
                    why.append(f"{doc_id} changed")
            if why:
                conn.execute(text("UPDATE app.resolved_cases SET stale = true, stale_reason = :r WHERE case_id = :c"),
                             {"r": "; ".join(sorted(why)), "c": case.case_id})
                changed.append((case.case_id, case.published_at))
    for case_id, published in changed:
        if published and ingest_engine is not None:
            unpublish_case(engine, ingest_engine, case_id)
    return sorted(case_id for case_id, _ in changed)


# ---------------- 633: shadow mode ----------------
def shadow(engine: Engine, ctx: RlsContext, hit: FastHit, question: str, embedder: EmbedderPort,
           ticket_id: str | None = None) -> bool:
    """Run the normal search for a fast-path hit and record whether it agrees: the case itself, or a document it was
    learned from, is among the first results. Returns the agreement."""
    started = time.perf_counter()
    top = search(engine, ctx, question, embedder, top_k=SHADOW_TOP)
    full_ms = int((time.perf_counter() - started) * 1000)
    with rls_transaction(engine, SYSTEM) as conn:
        sources = conn.execute(text("SELECT source_versions FROM app.resolved_cases WHERE case_id = :c"),
                               {"c": hit.case.case_id}).scalar() or {}
        wanted = {case_doc_id(hit.case.case_id), *sources}
        agrees = any(chunk.doc_id in wanted for chunk in top)
        conn.execute(text(
            "INSERT INTO app.shadow_runs (run_id, ticket_id, tier, case_id, agrees, fast_ms, full_ms) "
            "VALUES (gen_random_uuid()::text, :t, :tier, :c, :a, :fast, :full)"),
            {"t": ticket_id, "tier": hit.tier, "c": hit.case.case_id, "a": agrees, "fast": hit.took_ms,
             "full": full_ms})
    return agrees


_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="shadow")


def shadow_in_background(*args, **kwargs):
    """Same as `shadow` without making the caller wait. A failure is logged and never reaches the caller."""
    def run():
        try:
            shadow(*args, **kwargs)
        except Exception:
            log.warning("shadow run failed", exc_info=True)

    return _pool.submit(run)


def shadow_report(engine: Engine) -> list[dict]:
    """Disagreement rate and latency per tier."""
    with rls_transaction(engine, SYSTEM) as conn:
        rows = conn.execute(text(
            "SELECT tier, count(*) AS runs, avg((NOT agrees)::int)::float8 AS disagreement, "
            "avg(fast_ms)::float8 AS fast_ms, avg(full_ms)::float8 AS full_ms "
            "FROM app.shadow_runs GROUP BY tier ORDER BY tier")).all()
    return [dict(r._mapping) for r in rows]
