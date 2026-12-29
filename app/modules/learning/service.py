"""The learning loop (tasks 560 to 564) and publishing to the knowledge base (task 194b).

closed work order -> one learn_case job -> structured case without personal data -> duplicate checks ->
link to the existing case, or a new CANDIDATE. A candidate is never searchable. The automatic gates (task 700)
move it to probation or active with `set_status`, and `publish_case` then puts it into kb.chunks.

Nothing is invented: without a root cause and a fix written by the engineer, no case is made.

The visit log is read from app.visit_logs.structured:
    {"symptoms": str, "root_cause": str, "fix_steps": [str] (or "fix": str), "parts": [str], "hours": number}
"""
import json
import logging
import math
import uuid
from dataclasses import dataclass

from pydantic import ValidationError
from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction
from app.jobs.runner import enqueue
from app.modules.learning.pii import redact
from app.modules.learning.summary import CaseSummary, fingerprint
from app.providers.embedder.interface import EmbedderPort
from app.providers.vectorstore.interface import VectorDoc
from app.providers.vectorstore.pgvector import PgVectorStore

log = logging.getLogger(__name__)

SYSTEM = RlsContext.system()
CLOSED = ("closed", "completed")
CASE_ACL = "engineer"  # repair knowledge is for staff and engineers, never for customers
STATUSES = ("candidate", "probation", "active", "demoted", "quarantined")
_ALLOWED = {
    "candidate": ("probation", "active", "quarantined"),
    "probation": ("active", "demoted", "quarantined"),
    "active": ("demoted", "quarantined"),
    "demoted": ("probation", "quarantined"),
    "quarantined": ("candidate",),
}


@dataclass(frozen=True)
class LearnResult:
    outcome: str  # "skipped", "linked_duplicate" or "candidate"
    case_id: str | None = None
    reason: str = ""


# ---------------- 560: the trigger ----------------
def on_work_order_closed(engine: Engine, wo_id: str) -> str | None:
    """Call this when a work order is closed (settle job, task 193). Enqueues learn_case exactly once for a work
    order; returns the job id, or None when the job already exists."""
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"learn_case:{wo_id}"})
        exists = conn.execute(text("SELECT 1 FROM app.jobs WHERE type = 'learn_case' AND payload->>'wo_id' = :w"),
                              {"w": wo_id}).first()
        if exists:
            return None
        return enqueue(engine, "learn_case", {"wo_id": wo_id})  # commits before the lock is released


# ---------------- 561: build the case ----------------
def _known_names(conn) -> list[str]:
    rows = conn.execute(text(
        "SELECT name FROM svc.customers UNION SELECT name FROM svc.customer_contacts "
        "UNION SELECT name FROM svc.engineers UNION SELECT name FROM app.users")).all()
    return [r.name for r in rows if r.name]


def build_summary(conn, wo_id: str) -> tuple[CaseSummary | None, str, str | None]:
    """(summary, reason when there is none, ticket id). `conn` acts as system."""
    wo = conn.execute(text(
        "SELECT w.wo_id, w.status, w.ticket_id, t.fault_id, t.summary AS ticket_text, a.model_id, f.code "
        "FROM svc.work_orders w JOIN svc.tickets t ON t.ticket_id = w.ticket_id "
        "LEFT JOIN svc.assets a ON a.asset_id = t.asset_id LEFT JOIN svc.fault_codes f ON f.fault_id = t.fault_id "
        "WHERE w.wo_id = :w"), {"w": wo_id}).first()
    if wo is None:
        return None, "work order not found", None
    if wo.status not in CLOSED:
        return None, "work order is not closed", wo.ticket_id
    if not wo.fault_id or not wo.model_id:
        return None, "the ticket has no fault code or no model", wo.ticket_id
    logs = conn.execute(text(
        "SELECT l.structured FROM app.visit_logs l JOIN app.visits v ON v.visit_id = l.visit_id "
        "WHERE v.wo_id = :w AND l.structured IS NOT NULL ORDER BY l.created_at, l.log_id"), {"w": wo_id}).all()
    facts: dict = {}
    for row in logs:  # a later log corrects an earlier one
        facts.update({k: v for k, v in row.structured.items() if v})
    steps = facts.get("fix_steps") or ([facts["fix"]] if facts.get("fix") else [])
    root_cause = facts.get("root_cause")
    if not root_cause or not steps:
        return None, "no root cause or fix written by the engineer", wo.ticket_id
    parts = [r.part_no for r in conn.execute(text(
        "SELECT p.part_no FROM svc.work_order_parts wp JOIN svc.parts p ON p.part_id = wp.part_id "
        "WHERE wp.wo_id = :w ORDER BY p.part_no"), {"w": wo_id})]
    names = _known_names(conn)
    try:
        summary = CaseSummary(
            model_id=wo.model_id, fault_id=wo.fault_id, fault_code=wo.code or "",
            symptoms=redact(str(facts.get("symptoms") or wo.ticket_text or ""), names),
            root_cause=redact(str(root_cause), names),
            fix_steps=[redact(str(s), names) for s in steps if str(s).strip()],
            parts=parts or [redact(str(p), names) for p in facts.get("parts") or []],
            hours=facts.get("hours"))
    except ValidationError as exc:
        return None, f"the visit log does not fit the case schema: {exc.errors()[0]['loc']}", wo.ticket_id
    return summary, "", wo.ticket_id


# ---------------- 562 to 564: duplicates ----------------
def cosine(a: list[float], b: list[float]) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b, strict=True)) / norm if norm else 0.0


def _link(conn, case_id: str, ticket_id: str, wo_id: str) -> None:
    conn.execute(text("INSERT INTO app.case_links (link_id, case_id, duplicate_ticket_id, wo_id) "
                      "VALUES (gen_random_uuid()::text, :c, :t, :w)"), {"c": case_id, "t": ticket_id, "w": wo_id})
    conn.execute(text("UPDATE app.resolved_cases SET counts = counts + 1 WHERE case_id = :c"), {"c": case_id})


def learn_from_work_order(engine: Engine, wo_id: str, embedder: EmbedderPort, threshold: float = 0.92) -> LearnResult:
    """Run the whole check for one closed work order, in one transaction. Safe to run twice."""
    with rls_transaction(engine, SYSTEM) as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"learn_wo:{wo_id}"})
        done = conn.execute(text(
            "SELECT case_id FROM app.resolved_cases WHERE wo_id = :w "
            "UNION SELECT case_id FROM app.case_links WHERE wo_id = :w"), {"w": wo_id}).first()
        if done:
            return LearnResult("skipped", done.case_id, "this work order was already learned")
        summary, reason, ticket_id = build_summary(conn, wo_id)
        if summary is None:
            log.info("learn_case %s skipped: %s", wo_id, reason)
            return LearnResult("skipped", None, reason)
        # one learner at a time for a model and fault, so two equal cases cannot both be new
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"),
                     {"k": f"learn:{summary.model_id}:{summary.fault_id}"})
        fp = fingerprint(summary.model_id, summary.fault_id, summary.root_cause, summary.fix_text())
        same = conn.execute(text("SELECT case_id FROM app.resolved_cases WHERE fingerprint = :f"), {"f": fp}).first()
        if same:
            _link(conn, same.case_id, ticket_id, wo_id)
            log.info("learn_case %s: exact duplicate of %s", wo_id, same.case_id)
            return LearnResult("linked_duplicate", same.case_id, "exact duplicate")
        others = conn.execute(text(
            "SELECT case_id, summary FROM app.resolved_cases WHERE model_id = :m AND fault_id = :f "
            "AND summary IS NOT NULL AND status IN ('candidate', 'probation', 'active') ORDER BY case_id"),
            {"m": summary.model_id, "f": summary.fault_id}).all()
        if others:
            texts = [_compared(summary)] + [_compared(CaseSummary(**r.summary)) for r in others]
            new, *old = embedder.embed(texts)
            score, case_id = max((cosine(new, v), r.case_id) for v, r in zip(old, others, strict=True))
            if score >= threshold:
                _link(conn, case_id, ticket_id, wo_id)
                log.info("learn_case %s: near duplicate of %s (similarity %.3f)", wo_id, case_id, score)
                return LearnResult("linked_duplicate", case_id, f"similarity {score:.3f}")
        case_id = f"rc-{uuid.uuid4().hex[:12]}"
        conn.execute(text(
            "INSERT INTO app.resolved_cases (case_id, ticket_id, wo_id, fingerprint, status, model_id, fault_id, fix, "
            "hours, summary, source_versions) VALUES (:id, :t, :w, :fp, 'candidate', :m, :f, :fix, :h, "
            "CAST(:s AS jsonb), CAST(:src AS jsonb))"),
            {"id": case_id, "t": ticket_id, "w": wo_id, "fp": fp, "m": summary.model_id, "f": summary.fault_id,
             "fix": summary.fix_text(), "h": summary.hours, "s": summary.model_dump_json(),
             "src": json.dumps(_cited_sources(conn, ticket_id))})
        log.info("learn_case %s: new candidate %s", wo_id, case_id)
        return LearnResult("candidate", case_id)


def _compared(summary: CaseSummary) -> str:
    """What two cases are compared on: the content, without the ids (they are already equal)."""
    return f"{summary.root_cause}\n{summary.fix_text()}"


def _cited_sources(conn, ticket_id: str) -> dict[str, str]:
    """The knowledge documents recommended on this ticket, with the version they had now (used for staleness)."""
    rows = conn.execute(text(
        "SELECT DISTINCT d.doc_id, coalesce(d.content_hash, d.version, '') AS v FROM app.recommendations r "
        "JOIN kb.chunks c ON c.chunk_id = r.kb_ref JOIN kb.documents d ON d.doc_id = c.doc_id "
        "WHERE r.ticket_id = :t AND d.doc_type <> 'resolved_case'"), {"t": ticket_id}).all()
    return {r.doc_id: r.v for r in rows}


# ---------------- status, publishing (194b) ----------------
def set_status(engine: Engine, case_id: str, status: str) -> bool:
    """For the automatic gates (700) and the scoring (625). Only the moves listed in _ALLOWED happen."""
    if status not in STATUSES:
        raise ValueError(f"unknown status {status}")
    allowed_from = [s for s, to in _ALLOWED.items() if status in to]
    with rls_transaction(engine, SYSTEM) as conn:
        return conn.execute(text("UPDATE app.resolved_cases SET status = :s WHERE case_id = :c AND status = ANY(:f)"),
                            {"s": status, "c": case_id, "f": allowed_from}).rowcount == 1


def ready_to_activate(success: int, failure: int, days_on_probation: float | None, *, min_successes: int,
                      probation_days: int) -> bool:
    """Probation ends on evidence (S-4): enough followed successes, or enough quiet days with at least one success
    and no failure. One lucky fix is not enough any more."""
    if success >= max(min_successes, 1):
        return True
    return (probation_days > 0 and days_on_probation is not None and days_on_probation >= probation_days
            and success >= 1 and failure == 0)


def promote_due(engine: Engine, min_successes: int, probation_days: int) -> list[str]:
    """Move every probation case that is ready to active. Run by the periodic timer job and after each outcome."""
    with rls_transaction(engine, SYSTEM) as conn:
        cases = conn.execute(text(
            "SELECT case_id, success_count, failure_count, "
            "extract(epoch FROM now() - published_at) / 86400 AS days FROM app.resolved_cases "
            "WHERE status = 'probation' AND NOT stale")).all()
    promoted = []
    for case in cases:
        days = float(case.days) if case.days is not None else None
        if ready_to_activate(case.success_count, case.failure_count, days, min_successes=min_successes,
                             probation_days=probation_days) and set_status(engine, case.case_id, "active"):
            promoted.append(case.case_id)
    return promoted


def case_doc_id(case_id: str) -> str:
    return f"case-{case_id}"


def case_chunk_id(case_id: str) -> str:
    return f"{case_doc_id(case_id)}:fix:0"


def publish_case(engine: Engine, ingest_engine: Engine, case_id: str, embedder: EmbedderPort) -> str:
    """Put a gate-passed case (probation or active) into kb.documents and kb.chunks. `ingest_engine` is the ingest
    database login, the only one that may write kb. Safe to run again. On any error the case stays unpublished
    (published_at empty) and the call can be repeated."""
    with rls_transaction(engine, SYSTEM) as conn:
        row = conn.execute(text("SELECT status, stale, summary, fingerprint FROM app.resolved_cases "
                                "WHERE case_id = :c"), {"c": case_id}).first()
    if row is None:
        raise LookupError(f"case {case_id} not found")
    if row.status not in ("probation", "active") or row.stale or not row.summary:
        raise ValueError(f"case {case_id} may not be published (status {row.status}, stale {row.stale})")
    summary = CaseSummary(**row.summary)
    body = summary.as_text()
    vector = embedder.embed([body])[0]  # before any write: a failing model changes nothing
    doc_id = case_doc_id(case_id)
    with ingest_engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO kb.documents (doc_id, doc_type, title, product_id, version, content_hash, acl_role, status) "
            "VALUES (:d, 'resolved_case', :title, :p, '1', :h, :acl, 'active') ON CONFLICT (doc_id) DO UPDATE SET "
            "title = EXCLUDED.title, content_hash = EXCLUDED.content_hash, status = 'active'"),
            {"d": doc_id, "title": f"Resolved case: {summary.fault_code or summary.fault_id}", "p": summary.model_id,
             "h": row.fingerprint, "acl": CASE_ACL})
    PgVectorStore(ingest_engine).upsert([VectorDoc(case_chunk_id(case_id), vector, {
        "text": body, "doc_id": doc_id, "section_ref": "fix", "content_hash": row.fingerprint,
        "acl_role": CASE_ACL, "product_id": summary.model_id})])
    with rls_transaction(engine, SYSTEM) as conn:
        conn.execute(text("UPDATE app.resolved_cases SET published_at = now() WHERE case_id = :c"), {"c": case_id})
    from app.modules.learning.image_cases import (
        publish_image_case,  # it imports this module's neighbours
    )

    publish_image_case(engine, ingest_engine, case_id, embedder)  # nothing to do without usable photos
    return case_chunk_id(case_id)


def unpublish_case(engine: Engine, ingest_engine: Engine, case_id: str) -> None:
    """Take a demoted or stale case, and its photo entry, out of search (the documents become inactive)."""
    with ingest_engine.begin() as conn:
        conn.execute(text("UPDATE kb.documents SET status = 'inactive' WHERE doc_id = ANY(:d)"),
                     {"d": [case_doc_id(case_id), f"img-{case_id}"]})
    with rls_transaction(engine, SYSTEM) as conn:
        conn.execute(text("UPDATE app.resolved_cases SET published_at = NULL WHERE case_id = :c"), {"c": case_id})


def recent_cases(engine: Engine, limit: int = 20) -> list[dict]:
    """What the system has learned lately, for the lead to read (650)."""
    with rls_transaction(engine, SYSTEM) as conn:
        rows = conn.execute(text(
            "SELECT case_id, status, fix, success_count AS successes, failure_count AS failures, caution, "
            "last_confirmed_at, superseded_by "
            "FROM app.resolved_cases ORDER BY created_at DESC, case_id LIMIT :n"), {"n": limit}).all()
    from app.modules.learning import (
        recency,  # imported here: recency imports the configuration, this module must not at load
    )

    window, weight = recency.settings()
    return [{"case_id": r.case_id, "status": r.status, "fix": r.fix, "successes": r.successes, "failures": r.failures,
             "caution": r.caution, "superseded_by": r.superseded_by or None,
             "last_confirmed_at": r.last_confirmed_at.isoformat() if r.last_confirmed_at else None,
             "recent": recency.is_recent(r.last_confirmed_at, r.successes, window, weight)} for r in rows]
