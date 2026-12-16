"""Job handler for review_deadline: closes the work order when the customer has not reviewed by the deadline,
flagged 'no review' (task 332). Without a database (development) it only logs."""
import logging

from app.core.deps import get_engine
from app.modules.tickets import service

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("review_deadline: no database, nothing to close for %s", payload)
        return
    closed = service.close_unreviewed(engine)
    log.info("review_deadline closed %d ticket(s) after the deadline (job for %s)", len(closed), payload.get("wo_id"))
