"""Job handler for triage_ticket: runs the Triage agent. Without a database (development) it only logs."""
import logging

from app.core.deps import get_config_service, get_engine
from app.modules.agents import triage
from app.modules.notifications.service import NotificationService

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("triage_ticket: no database, nothing to do for %s", payload)
        return

    notices = NotificationService(engine=engine)  # written to the database the ticket is in

    def notify(user_id: str, kind: str, text: str) -> None:
        notices.create(user_id, kind, text)

    try:
        result = triage.run(engine, get_config_service(), payload["ticket_id"], notify=notify)
    except Exception as exc:
        log.exception("triage_ticket %s failed", payload["ticket_id"])
        if not triage.hand_to_lead(engine, payload["ticket_id"], f"triage could not finish ({type(exc).__name__})", notify):
            raise  # nothing could be done for it: the queue retries the job
        result = "needs_review"
    log.info("triage_ticket %s: %s", payload["ticket_id"], result)
