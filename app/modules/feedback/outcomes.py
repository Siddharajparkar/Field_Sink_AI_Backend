"""What was recommended for a ticket, and whether it worked: the inputs of the self-healing loop.

Attribution rule (task 610): a result counts for or against a recommendation only when the engineer followed it.
"""
import json
import logging
import re

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction
from app.modules.feedback.service import score_outcome
from app.modules.learning.service import promote_due
from app.modules.retrieval.cases import case_advice
from app.modules.retrieval.fastpath import service as fastpath
from app.modules.retrieval.service import search, similar_cases

log = logging.getLogger(__name__)
SYSTEM = RlsContext.system()


def recommend(engine: Engine, ticket_id: str, fault_id: str, said: str, embedder) -> str | None:
    """Triage's search of what is known: earlier repairs and knowledge passages. The best repair becomes the
    recommendation of the ticket. Returns its id, or None when nothing is known."""
    with rls_transaction(engine, SYSTEM) as conn:
        asset = conn.execute(text("SELECT a.model_id, a.asset_id FROM svc.tickets t JOIN svc.assets a "
                                  "USING (asset_id) WHERE t.ticket_id = :t"), {"t": ticket_id}).first()
        model = asset.model_id if asset else None
        typical = conn.execute(text("SELECT typical_fix FROM svc.root_causes WHERE fault_id = :f "
                                    "AND typical_fix IS NOT NULL ORDER BY root_cause_id LIMIT 1"),
                               {"f": fault_id}).scalar()
    cases = similar_cases(engine, SYSTEM, fault_id, model, 3)
    try:
        passages = search(engine, SYSTEM, said, embedder, top_k=3)
    except Exception:  # triage goes on with the job records alone
        log.exception("knowledge search failed")
        passages = []
    advice = case_advice(engine, SYSTEM, fault_id, model, ticket_id)
    tried_ids = {t["case_id"] for t in advice["already_tried"]}
    tried_fixes = {t["fix"] for t in advice["already_tried"]}
    cases = [c for c in cases if c["case_id"] not in tried_ids and c["fix"] not in tried_fixes]
    best, tier = (cases[0] if cases else None), "full"
    hit = fastpath.lookup(engine, SYSTEM, get_config_service(), question=said, embedder=embedder, model_id=model,
                          fault_id=fault_id, asset_id=asset.asset_id if asset else None)
    if hit and hit.case.case_id not in tried_ids:  # a proven case answers first (630, 631)
        best, tier = {"case_id": hit.case.case_id, "fix": hit.case.fix}, hit.tier
        fastpath.shadow_in_background(engine, SYSTEM, hit, said, embedder, ticket_id)
    fix = best["fix"] if best else (typical if typical not in tried_fixes else None)
    rec_id = f"rec-{ticket_id}"
    with rls_transaction(engine, SYSTEM) as conn:
        case_id = conn.execute(text("SELECT case_id FROM app.resolved_cases WHERE case_id = :c"),
                               {"c": best["case_id"]}).scalar() if best else None
        if fix:
            conn.execute(text("INSERT INTO app.recommendations (rec_id, ticket_id, kb_ref, tier, fix, resolved_case_id) "
                              "VALUES (:r, :t, :k, :tier, :x, :c) ON CONFLICT (rec_id) DO NOTHING"),
                         {"r": rec_id, "t": ticket_id, "k": passages[0].chunk_id if passages else None, "x": fix, "tier": tier,
                          "c": case_id})
        conn.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES "
                          "(:e, :t, 'triage.evidence', CAST(:p AS jsonb), now())"),
                     {"e": sortable_id("ev"), "t": ticket_id,
                      "p": json.dumps({"past_repairs": [c["case_id"] for c in cases],
                                       "passages": [p.chunk_id for p in passages], "suggested_fix": fix,
                                       "known_pitfalls": [p["text"] for p in advice["pitfalls"]]})})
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
    config = get_config_service()
    score = score_outcome(engine, outcome_id, attributed=followed,
                          demote_after=config.get("learning.demote_after_failures") or 3,
                          demote_rate=config.get("learning.demote_failure_rate") or 0.5)
    if score and worked:  # followed and it worked: maybe enough evidence now to end probation
        promote_due(engine, **learning_rules())
    if followed and not worked:  # a failed proven fix: maybe the fast path should stop for now (K12)
        from app.modules.retrieval.fastpath import breaker

        breaker.check(engine, config)
    return outcome_id


def learning_rules() -> dict:
    """When probation ends, from the configuration (the lead can change them on the settings screen)."""
    config = get_config_service()
    days = config.get("learning.probation_days")
    return {"min_successes": config.get("learning.min_successes_to_activate") or 2,
            "probation_days": 14 if days is None else days}


_REPEAT = text(
    "SELECT t.ticket_id FROM svc.tickets t JOIN svc.ticket_events e ON e.ticket_id = t.ticket_id "
    "AND e.type = 'status.closed' WHERE t.asset_id = (SELECT asset_id FROM svc.tickets WHERE ticket_id = :t) "
    "AND t.fault_id = :f AND t.ticket_id <> :t AND e.at >= now() - make_interval(days => :d) "
    "ORDER BY e.at DESC LIMIT 1")


def repeat_of(engine: Engine, ticket_id: str, fault_id: str) -> str | None:
    """The same fault on the same machine, soon after it was closed (623): the earlier fix did not hold. It is noted
    on the new ticket once and counted against the earlier suggestion (only if the engineer had followed it)."""
    days = get_config_service().get("learning.repeat_fault_days")
    with rls_transaction(engine, SYSTEM) as conn:
        earlier = conn.execute(_REPEAT, {"t": ticket_id, "f": fault_id, "d": days}).scalar()
        if not earlier or conn.execute(text("SELECT 1 FROM svc.ticket_events WHERE ticket_id = :t "
                                            "AND type = 'repeat_fault'"), {"t": ticket_id}).first():
            return None
        conn.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES "
                          "(:e, :t, 'repeat_fault', CAST(:p AS jsonb), now())"),
                     {"e": sortable_id("ev"), "t": ticket_id, "p": json.dumps({"earlier_ticket": earlier})})
    record(engine, earlier, worked=False)
    return earlier
