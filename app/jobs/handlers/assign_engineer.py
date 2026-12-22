"""Job handler for assign_engineer: the assignment model picks the next engineer for a ticket whose offer was
declined, ran out or was handed back, or that the lead sent out again. Running it twice offers the job once."""
import logging

from app.core.deps import get_engine
from app.db.rls import RlsContext
from app.modules.notifications.service import NotificationService
from app.modules.tickets import service as tk

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("assign_engineer: no database, nothing to do")
        return
    ticket_id = payload["ticket_id"]
    if tk.get_ticket(engine, RlsContext.system(), ticket_id)["status"] != "offered":
        log.info("assign_engineer %s: the ticket is no longer waiting for an engineer", ticket_id)
        return
    notices = NotificationService(engine=engine)
    offer = tk.make_offer(engine, ticket_id,
                          notify=lambda user, kind, message: notices.create(user, kind, message))
    log.info("assign_engineer %s: %s", ticket_id, "offered" if offer else "sent to the lead")
