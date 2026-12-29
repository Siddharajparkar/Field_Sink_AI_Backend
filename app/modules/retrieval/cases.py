"""Advice from resolved cases: what worked, what failed, and the recommendation for a repeat fault (tasks 565, 628).

For staff and engineers only; a customer or an anonymous caller gets nothing. Candidates, quarantined and stale cases
are never shown. A candidate lesson is never shown either: failures shown here are recorded results.
"""
from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.modules.feedback.service import confidence
from app.modules.learning import recency
from app.modules.learning.pii import redact
from app.modules.learning.service import case_chunk_id, case_doc_id

READERS = ("engineer", "lead", "admin", "system")

_WORKED = text(
    "SELECT case_id, fix, hours::float8 AS hours, counts, success_count, failure_count, caution, summary, "
    "published_at, last_confirmed_at, superseded_by FROM app.resolved_cases WHERE fault_id = :f AND (CAST(:m AS text) IS NULL OR model_id IS NULL "
    "OR model_id = :m) AND status = 'active' AND NOT stale AND fix IS NOT NULL")
_FAILED_CASES = text(
    "SELECT c.case_id, c.fix, c.failure_count, c.status, "
    "(SELECT o.actual_fix FROM app.recommendations r JOIN app.recommendation_outcomes o ON o.rec_id = r.rec_id "
    " WHERE r.resolved_case_id = c.case_id AND o.worked = false ORDER BY o.at DESC LIMIT 1) AS instead "
    "FROM app.resolved_cases c WHERE c.fault_id = :f AND (CAST(:m AS text) IS NULL OR c.model_id IS NULL "
    "OR c.model_id = :m) AND (c.status = 'demoted' OR (c.status = 'active' AND c.failure_count > 0)) "
    "AND c.fix IS NOT NULL ORDER BY c.case_id")
# approved lessons for this fault: what was tried before and why it was not the fix
_PITFALLS = text(
    "SELECT l.lesson_id, l.body FROM app.lessons l JOIN svc.tickets t ON t.ticket_id = l.ticket_id "
    "WHERE l.status = 'active' AND t.fault_id = :f AND l.body IS NOT NULL ORDER BY l.created_at DESC LIMIT 3")
_TRIED = text(
    "SELECT r.rec_id, r.fix, r.resolved_case_id, o.actual_fix FROM app.recommendations r "
    "JOIN app.recommendation_outcomes o ON o.rec_id = r.rec_id "
    "WHERE r.ticket_id = :t AND o.worked = false AND o.followed IS NOT false ORDER BY o.at, r.rec_id")


def _worked_entry(row, window: int = 120, weight: float = 0.0) -> dict:
    summary = row.summary or {}
    entry = {"case_id": row.case_id, "fix": row.fix, "hours": row.hours, "parts": summary.get("parts", []),
             "occurrences": row.counts, "successes": row.success_count, "failures": row.failure_count,
             "caution": row.caution, "confidence": confidence(row.success_count, row.failure_count, row.caution),
             "citation": None, "recent": recency.is_recent(row.last_confirmed_at, row.success_count, window, weight),
             "superseded_by": row.superseded_by or None}
    if row.published_at:  # only a published case can be cited: its section can be opened
        entry["citation"] = {"chunk_id": case_chunk_id(row.case_id), "doc_id": case_doc_id(row.case_id),
                             "section_ref": "fix", "doc_type": "resolved_case"}
    return entry


def case_advice(engine: Engine, ctx: RlsContext, fault_id: str, model_id: str | None = None,
                ticket_id: str | None = None) -> dict:
    """{"worked": [...], "failed": [...], "already_tried": [...], "pitfalls": [...]} for a fault (and this ticket,
    when given). Pitfalls are lessons the lead approved (K6)."""
    out: dict = {"worked": [], "failed": [], "already_tried": [], "pitfalls": []}
    if ctx.role not in READERS or not fault_id:
        return out
    params = {"f": fault_id, "m": model_id}
    with rls_transaction(engine, ctx) as conn:
        worked = conn.execute(_WORKED, params).all()
        failed = conn.execute(_FAILED_CASES, params).all()
        tried = conn.execute(_TRIED, {"t": ticket_id}).all() if ticket_id else []
        pitfalls = conn.execute(_PITFALLS, params).all()
    window, weight = recency.settings()  # recent confirmed fixes first, older ones after them, none removed
    out["worked"] = sorted((_worked_entry(r, window, weight) for r in worked),
                           key=lambda c: (*recency.rank_key(c["recent"], c["superseded_by"]), -c["confidence"],
                                          -c["occurrences"], c["case_id"]))
    out["failed"] = [{"case_id": r.case_id, "fix": r.fix, "failures": r.failure_count,
                      "note": (f"Failed {r.failure_count} time(s)" + (" and was withdrawn" if r.status == "demoted" else "")
                               + (f". What worked instead: {redact(r.instead)}" if r.instead else "."))} for r in failed]
    out["already_tried"] = [{"fix": r.fix, "case_id": r.resolved_case_id,
                             "note": "Already tried on this ticket, did not work."
                             + (f" Engineer's note: {redact(r.actual_fix)}" if r.actual_fix else "")} for r in tried]
    out["pitfalls"] = [{"lesson_id": r.lesson_id, "text": r.body} for r in pitfalls]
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


# who did it and what: the work order behind each history row is "hist-<wo_id>" (settle.py)
_PAST_REPAIRS = """
SELECT h.fix, h.hours::float8 AS hours, h.closed_at, count(*) OVER () AS times, w.wo_id, w.ticket_id, t.summary AS problem,
       NULLIF(btrim(COALESCE(e.name, e2.name, e4.name)), '') AS engineer_name, rc.description AS root_cause, a.serial_no,
       (SELECT array_agg(p.name || ' x' || wp.qty ORDER BY p.name) FROM svc.work_order_parts wp
         JOIN svc.parts p ON p.part_id = wp.part_id WHERE wp.wo_id = w.wo_id) AS parts_used
FROM svc.work_orders_history h
LEFT JOIN svc.work_orders w ON w.wo_id = substr(h.history_id, 6) AND h.history_id LIKE 'hist-%'
LEFT JOIN svc.tickets t ON t.ticket_id = w.ticket_id
LEFT JOIN svc.engineers e ON e.engineer_id = COALESCE(h.engineer_id, w.engineer_id)
LEFT JOIN LATERAL (SELECT e3.name FROM svc.work_orders w2
       JOIN svc.engineers e3 ON e3.engineer_id = w2.engineer_id
       WHERE w2.ticket_id = t.ticket_id AND w2.engineer_id IS NOT NULL
       ORDER BY w2.created_at DESC LIMIT 1) e2 ON e.engineer_id IS NULL
LEFT JOIN LATERAL (SELECT e5.name FROM app.offers o JOIN svc.engineers e5 ON e5.engineer_id = o.engineer_id
       WHERE o.wo_id = w.wo_id AND o.status = 'accepted' ORDER BY o.created_at DESC LIMIT 1) e4 ON e.engineer_id IS NULL AND e2.name IS NULL
LEFT JOIN svc.root_causes rc ON rc.root_cause_id = h.root_cause_id
LEFT JOIN svc.assets a ON a.asset_id = h.asset_id
WHERE h.fault_id = :f AND h.fix IS NOT NULL
ORDER BY h.closed_at DESC NULLS LAST LIMIT :n
"""


def seen_before(engine: Engine, fault_id: str | None, model_id: str | None, ticket_id: str) -> dict:
    """What happened the other times this machine model had this fault (572). The caller's access to the ticket
    must already be checked."""
    if not fault_id:
        return {"times": 0, "past_repairs": [], "worked": [], "failed": [], "already_tried": []}
    with rls_transaction(engine, RlsContext.system()) as conn:
        past = conn.execute(text(_PAST_REPAIRS), {"f": fault_id, "n": int(get_config_service().require("history.shown"))}).all()
    advice = case_advice(engine, RlsContext.system(), fault_id, model_id, ticket_id)
    return {"times": past[0].times if past else 0,
            "past_repairs": [{"fix": r.fix, "hours": r.hours, "closed_at": r.closed_at.isoformat() if r.closed_at else None,
                              "ticket_id": r.ticket_id, "wo_id": r.wo_id, "problem": r.problem, "engineer_name": r.engineer_name,
                              "root_cause": r.root_cause, "serial_no": r.serial_no, "parts_used": r.parts_used or []}
                             for r in past],
            **advice}
