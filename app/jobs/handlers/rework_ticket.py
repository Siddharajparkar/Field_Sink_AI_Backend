"""Job handler for rework_ticket: the customer said a finished job is not fixed. Writes the brief of what happened before,
triages the ticket again and offers the next round. Without a database (development) it only logs."""
import logging

from app.core.deps import get_config_service, get_engine
from app.modules.agents import rework, triage
from app.modules.notifications.service import NotificationService

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("rework_ticket: no database, nothing to do for %s", payload)
        return
    notices = NotificationService(engine=engine)

    def notify(user_id: str, kind: str, text: str) -> None:
        notices.create(user_id, kind, text)

    ticket_id = payload["ticket_id"]
    try:
        result = rework.run(engine, get_config_service(), ticket_id, payload["rework_id"], notify=notify)
    except Exception as exc:
        log.exception("rework_ticket %s failed", ticket_id)
        if not triage.hand_to_lead(engine, ticket_id, f"the new round could not be prepared ({type(exc).__name__})", notify):
            raise  # nothing could be done for it: the queue retries the job
        result = "needs_review"
    log.info("rework_ticket %s: %s", ticket_id, result)
