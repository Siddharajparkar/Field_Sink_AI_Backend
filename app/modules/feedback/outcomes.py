"""What was recommended for a ticket, and whether it worked: the inputs of the self-healing loop.

Attribution rule (task 610): a result counts for or against a recommendation only when the engineer followed it.
"""
import json
import logging
import re

from sqlalchemy import Engine, text

from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction
from app.modules.feedback.service import score_outcome
from app.modules.learning.service import set_status
from app.modules.retrieval.service import search, similar_cases

log = logging.getLogger(__name__)
SYSTEM = RlsContext.system()


def recommend(engine: Engine, ticket_id: str, fault_id: str, said: str, embedder) -> str | None:
    """Triage's search of what is known: earlier repairs and knowledge passages. The best repair becomes the
    recommendation of the ticket. Returns its id, or None when nothing is known."""
    with rls_transaction(engine, SYSTEM) as conn:
        model = conn.execute(text("SELECT a.model_id FROM svc.tickets t JOIN svc.assets a USING (asset_id) "
                                  "WHERE t.ticket_id = :t"), {"t": ticket_id}).scalar()
        typical = conn.execute(text("SELECT typical_fix FROM svc.root_causes WHERE fault_id = :f "
                                    "AND typical_fix IS NOT NULL ORDER BY root_cause_id LIMIT 1"),
                               {"f": fault_id}).scalar()
    cases = similar_cases(engine, SYSTEM, fault_id, model, 3)
    try:
        passages = search(engine, SYSTEM, said, embedder, top_k=3)
    except Exception:  # triage goes on with the job records alone
        log.exception("knowledge search failed")
        passages = []
    best = cases[0] if cases else None
    fix = best["fix"] if best else typical
    rec_id = f"rec-{ticket_id}"
    with rls_transaction(engine, SYSTEM) as conn:
        case_id = conn.execute(text("SELECT case_id FROM app.resolved_cases WHERE case_id = :c"),
                               {"c": best["case_id"]}).scalar() if best else None
        if fix:
            conn.execute(text("INSERT INTO app.recommendations (rec_id, ticket_id, kb_ref, tier, fix, resolved_case_id) "
                              "VALUES (:r, :t, :k, 'full', :x, :c) ON CONFLICT (rec_id) DO NOTHING"),
                         {"r": rec_id, "t": ticket_id, "k": passages[0].chunk_id if passages else None, "x": fix,
                          "c": case_id})
        conn.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES "
                          "(:e, :t, 'triage.evidence', CAST(:p AS jsonb), now())"),
                     {"e": sortable_id("ev"), "t": ticket_id,
                      "p": json.dumps({"past_repairs": [c["case_id"] for c in cases],
                                       "passages": [p.chunk_id for p in passages], "suggested_fix": fix})})
    return rec_id if fix else None


def _words(value: str) -> set[str]:
    return {w[:6] for w in re.findall(r"[a-z]{4,}", (value or "").lower())}


def record(engine: Engine, ticket_id: str, worked: bool, actual_fix: str | None = None) -> str | None:
    """Store the result of the ticket's recommendation and score it. Returns the outcome id."""
    with rls_transaction(engine, SYSTEM) as conn:
        rec = conn.execute(text("SELECT rec_id, fix, resolved_case_id FROM app.recommendations WHERE ticket_id = :t "
                                "ORDER BY created_at DESC LIMIT 1"), {"t": ticket_id}).first()
        if rec is None:
            return None
        done = conn.execute(text(
            "SELECT l.structured FROM app.visit_logs l JOIN app.visits v ON v.visit_id = l.visit_id "
            "JOIN svc.work_orders w ON w.wo_id = v.wo_id WHERE w.ticket_id = :t AND l.structured IS NOT NULL "
            "ORDER BY l.created_at DESC LIMIT 1"), {"t": ticket_id}).scalar() or {}
        did = actual_fix or " ".join([done.get("summary") or "", *[str(s) for s in done.get("fix_steps") or []]])
        followed = len(_words(rec.fix) & _words(did)) >= 2
        outcome_id = sortable_id("oc")
        conn.execute(text("INSERT INTO app.recommendation_outcomes (outcome_id, rec_id, followed, worked, actual_fix) "
                          "VALUES (:o, :r, :f, :w, :a)"),
                     {"o": outcome_id, "r": rec.rec_id, "f": followed, "w": worked, "a": actual_fix or did or None})
    score = score_outcome(engine, outcome_id, attributed=followed)
    if score and worked:
        set_status(engine, score.case_id, "active")  # followed and it worked: no longer on probation
    return outcome_id
