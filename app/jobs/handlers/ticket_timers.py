"""Job handler for ticket_timers: one sweep for everything that runs out of time (tasks 176b, 323, 332).

Approvals past their due time escalate, offers nobody answered expire (the next engineer gets them),
and jobs with no customer review by the deadline close, flagged 'no review'.
Without a database (development) it only logs.
"""
import logging

from app.core.deps import get_config_service, get_engine
from app.jobs.runner import enqueue
from app.modules.notifications.service import get_service
from app.modules.tickets import service

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("ticket_timers: no database, nothing to do")
        return
    def notify(user_id: str, kind: str, text: str) -> None:
        get_service().create(user_id, kind, text)

    escalated = service.escalate_overdue_approvals(engine, notify=notify)
    def assign(ticket_id: str) -> None:
        enqueue(engine, "assign_engineer", {"ticket_id": ticket_id})

    expired = service.expire_offers(engine, notify=notify, assign=assign)
    service.remind_offers(engine, int(get_config_service().require("offer.reminder_minutes_before")), notify=notify)
    closed = service.close_unreviewed(engine)
    log.info("ticket_timers: %d escalated, %d offers expired, %d closed without review", len(escalated), expired, len(closed))
    if get_config_service().get("flags.learning_enabled"):  # learned cases whose probation is over (K5)
        from app.modules.feedback.outcomes import learning_rules
        from app.modules.learning.service import promote_due

        promoted = promote_due(engine, **learning_rules())
        if promoted:
            log.info("ticket_timers: %d learned case(s) left probation", len(promoted))
    if get_config_service().get("flags.fastpath_enabled"):  # the circuit breaker (K12)
        from app.modules.retrieval.fastpath import breaker

        seen = breaker.check(engine, get_config_service())
        if seen["tripped"] or seen["cautioned"]:
            log.warning("ticket_timers: circuit breaker %s", seen)
