"""Job handler for review_deadline: closes the work order when the customer has not reviewed by the deadline,
flagged 'no review' (task 332). Without a database (development) it only logs."""
import logging

from app.core.deps import get_engine
from app.modules.tickets import service

log = logging.getLogger(__name__)


def _queue_settlement(engine, ticket_ids: list[str]) -> None:
    from sqlalchemy import text

    from app.db.rls import RlsContext, rls_transaction
    from app.jobs.runner import enqueue

    for ticket_id in ticket_ids:
        with rls_transaction(engine, RlsContext.system()) as conn:
            orders = [r.wo_id for r in conn.execute(
                text("SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t"), {"t": ticket_id})]
        for wo_id in orders:
            enqueue(engine, "settle_work_order", {"wo_id": wo_id})


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("review_deadline: no database, nothing to close for %s", payload)
        return
    closed = service.close_unreviewed(engine)
    _queue_settlement(engine, closed)
    log.info("review_deadline closed %d ticket(s) after the deadline (job for %s)", len(closed), payload.get("wo_id"))
