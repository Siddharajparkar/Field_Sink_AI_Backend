"""Advice from resolved cases: what worked, what failed, and the recommendation for a repeat fault (tasks 565, 628).

For staff and engineers only; a customer or an anonymous caller gets nothing. Candidates, quarantined and stale cases
are never shown. A candidate lesson is never shown either: failures shown here are recorded results.
"""
from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction
from app.modules.feedback.service import confidence
from app.modules.learning.pii import redact
from app.modules.learning.service import case_chunk_id, case_doc_id

READERS = ("engineer", "lead", "admin", "system")

_WORKED = text(
    "SELECT case_id, fix, hours::float8 AS hours, counts, success_count, failure_count, caution, summary, "
    "published_at FROM app.resolved_cases WHERE fault_id = :f AND (CAST(:m AS text) IS NULL OR model_id IS NULL "
    "OR model_id = :m) AND status = 'active' AND NOT stale AND fix IS NOT NULL")
_FAILED_CASES = text(
    "SELECT c.case_id, c.fix, c.failure_count, c.status, "
    "(SELECT o.actual_fix FROM app.recommendations r JOIN app.recommendation_outcomes o ON o.rec_id = r.rec_id "
    " WHERE r.resolved_case_id = c.case_id AND o.worked = false ORDER BY o.at DESC LIMIT 1) AS instead "
    "FROM app.resolved_cases c WHERE c.fault_id = :f AND (CAST(:m AS text) IS NULL OR c.model_id IS NULL "
    "OR c.model_id = :m) AND (c.status = 'demoted' OR (c.status = 'active' AND c.failure_count > 0)) "
    "AND c.fix IS NOT NULL ORDER BY c.case_id")
_TRIED = text(
    "SELECT r.rec_id, r.fix, r.resolved_case_id, o.actual_fix FROM app.recommendations r "
    "JOIN app.recommendation_outcomes o ON o.rec_id = r.rec_id "
    "WHERE r.ticket_id = :t AND o.worked = false AND o.followed IS NOT false ORDER BY o.at, r.rec_id")


def _worked_entry(row) -> dict:
    summary = row.summary or {}
    entry = {"case_id": row.case_id, "fix": row.fix, "hours": row.hours, "parts": summary.get("parts", []),
             "occurrences": row.counts, "successes": row.success_count, "failures": row.failure_count,
             "caution": row.caution, "confidence": confidence(row.success_count, row.failure_count, row.caution),
             "citation": None}
    if row.published_at:  # only a published case can be cited: its section can be opened
        entry["citation"] = {"chunk_id": case_chunk_id(row.case_id), "doc_id": case_doc_id(row.case_id),
                             "section_ref": "fix", "doc_type": "resolved_case"}
    return entry


def case_advice(engine: Engine, ctx: RlsContext, fault_id: str, model_id: str | None = None,
                ticket_id: str | None = None) -> dict:
    """{"worked": [...], "failed": [...], "already_tried": [...]} for a fault (and this ticket, when given)."""
    out: dict = {"worked": [], "failed": [], "already_tried": []}
    if ctx.role not in READERS or not fault_id:
        return out
    params = {"f": fault_id, "m": model_id}
    with rls_transaction(engine, ctx) as conn:
        worked = conn.execute(_WORKED, params).all()
        failed = conn.execute(_FAILED_CASES, params).all()
        tried = conn.execute(_TRIED, {"t": ticket_id}).all() if ticket_id else []
    out["worked"] = sorted((_worked_entry(r) for r in worked),
                           key=lambda c: (-c["confidence"], -c["occurrences"], c["case_id"]))
    out["failed"] = [{"case_id": r.case_id, "fix": r.fix, "failures": r.failure_count,
                      "note": (f"Failed {r.failure_count} time(s)" + (" and was withdrawn" if r.status == "demoted" else "")
                               + (f". What worked instead: {redact(r.instead)}" if r.instead else "."))} for r in failed]
    out["already_tried"] = [{"fix": r.fix, "case_id": r.resolved_case_id,
                             "note": "Already tried on this ticket, did not work."
                             + (f" Engineer's note: {redact(r.actual_fix)}" if r.actual_fix else "")} for r in tried]
    return out


def recommend(engine: Engine, ctx: RlsContext, fault_id: str, model_id: str | None = None,
              ticket_id: str | None = None) -> dict | None:
    """The best earlier fix for a repeat fault (565): never one already tried on this ticket, or under caution
    while an equally usable case without caution exists."""
    advice = case_advice(engine, ctx, fault_id, model_id, ticket_id)
    tried = {t["case_id"] for t in advice["already_tried"]}
    usable = [c for c in advice["worked"] if c["case_id"] not in tried]
    usable.sort(key=lambda c: c["caution"])  # stable: keeps the confidence order inside each group
    return usable[0] if usable else None
