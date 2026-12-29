"""The daily learning refresh (rolling window; old fixes kept).

1. Closed jobs of the last `learning.window_days` that never reached the learning loop are queued for it (the same
   `learn_case` job, so the gates, the duplicate check and the lead's approval stay exactly as they are). At most
   `learning.refresh_batch` per run, newest first.
2. A fix nobody confirmed inside the window, for a fault and model that now has a newer confirmed fix, is marked
   `superseded_by` it. It stays in the knowledge base and is still found; it is only ranked after the newer one. A fix
   that is confirmed again loses the mark.
Safe to run twice. Off unless `learning.refresh_enabled` and `flags.learning_enabled` are both on.
"""
import logging

from sqlalchemy import Engine, text

from app.core.audit import AuditEntry
from app.core.deps import get_audit_writer, get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.jobs.runner import enqueue  # noqa: F401  (on_work_order_closed queues through it)
from app.modules.learning import service
from app.modules.learning.recency import settings as recency_settings

log = logging.getLogger(__name__)
SYSTEM = RlsContext.system()

# closed jobs in the window with no case, no link to one and no learn_case job (the notes still exist: retention keeps 3 months)
_UNLEARNED = text(
    "SELECT w.wo_id FROM svc.work_orders w LEFT JOIN LATERAL (SELECT max(e.at) AS closed_at FROM svc.ticket_events e "
    "WHERE e.ticket_id = w.ticket_id AND e.type = 'status.closed') c ON true "
    "WHERE w.status = ANY(:closed) AND COALESCE(c.closed_at, w.created_at) >= now() - make_interval(days => :d) "
    "AND NOT EXISTS (SELECT 1 FROM app.resolved_cases r WHERE r.wo_id = w.wo_id) "
    "AND NOT EXISTS (SELECT 1 FROM app.case_links l WHERE l.wo_id = w.wo_id) "
    "AND NOT EXISTS (SELECT 1 FROM app.jobs j WHERE j.type = 'learn_case' AND j.payload->>'wo_id' = w.wo_id) "
    "ORDER BY COALESCE(c.closed_at, w.created_at) DESC, w.wo_id LIMIT :n")

_CLEAR = text("UPDATE app.resolved_cases SET superseded_by = NULL WHERE superseded_by IS NOT NULL "
              "AND last_confirmed_at >= now() - make_interval(days => :d)")
_SUPERSEDE = text(
    "WITH pick AS (SELECT old.case_id AS old_id, (SELECT n.case_id FROM app.resolved_cases n "
    " WHERE n.fault_id = old.fault_id AND n.model_id IS NOT DISTINCT FROM old.model_id AND n.case_id <> old.case_id "
    " AND n.status = 'active' AND NOT n.stale AND n.success_count >= 1 "
    " AND n.last_confirmed_at >= now() - make_interval(days => :d) "
    " ORDER BY n.last_confirmed_at DESC, n.case_id LIMIT 1) AS new_id "
    " FROM app.resolved_cases old WHERE old.status = 'active' AND old.superseded_by IS NULL AND old.fix IS NOT NULL "
    " AND (old.last_confirmed_at IS NULL OR old.last_confirmed_at < now() - make_interval(days => :d))) "
    "UPDATE app.resolved_cases c SET superseded_by = pick.new_id FROM pick "
    "WHERE c.case_id = pick.old_id AND pick.new_id IS NOT NULL")


def run(engine: Engine, config=None) -> dict:
    config = config or get_config_service()
    if not (config.get("learning.refresh_enabled") and config.get("flags.learning_enabled")):
        return {"skipped": "the refresh is off"}
    window, _ = recency_settings(config)
    batch = int(config.get("learning.refresh_batch") or 50)
    with rls_transaction(engine, SYSTEM) as conn:
        waiting = [r.wo_id for r in conn.execute(_UNLEARNED, {"closed": list(service.CLOSED), "d": window, "n": batch})]
    queued = sum(1 for wo in waiting if service.on_work_order_closed(engine, wo))
    with rls_transaction(engine, SYSTEM) as conn:
        cleared = conn.execute(_CLEAR, {"d": window}).rowcount
        superseded = conn.execute(_SUPERSEDE, {"d": window}).rowcount
    result = {"window_days": window, "queued": queued, "superseded": superseded, "cleared": cleared}
    get_audit_writer().write(AuditEntry(actor="system", action="learning.refresh", entity="learning", before=None,
                                        after=result, inverse_op=None))
    log.info("learning refresh: %s", result)
    return result
