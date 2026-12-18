"""Job handler for triage_ticket: runs the Triage agent. Without a database (development) it only logs."""
import logging

from app.core.deps import get_config_service, get_engine
from app.modules.agents import triage
from app.modules.notifications.service import get_service

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("triage_ticket: no database, nothing to do for %s", payload)
        return

    def notify(user_id: str, kind: str, text: str) -> None:
        get_service().create(user_id, kind, text)

    result = triage.run(engine, get_config_service(), payload["ticket_id"], notify=notify)
    log.info("triage_ticket %s: %s", payload["ticket_id"], result)
