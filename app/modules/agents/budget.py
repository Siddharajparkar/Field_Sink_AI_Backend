"""The spending limit on the AI model (task 670): config budget.per_ticket and budget.per_day.

Over the limit, calls go to `agents.mini_model` when it is set and are otherwise not made; every agent has a rule-based
answer for that case. The leads are told once a day.
"""
import logging

from sqlalchemy import text

from app.core.deps import get_config_service, get_engine
from app.db.rls import RlsContext, rls_transaction

log = logging.getLogger(__name__)
_DAY = "SELECT coalesce(sum(cost), 0) FROM app.agent_runs WHERE started_at >= date_trunc('day', now())"
_TICKET = "SELECT coalesce(sum(cost), 0) FROM app.agent_runs WHERE ticket_id = :t"
_ALERT = "The AI spending limit is reached ({which}). Until it resets the smaller model or the built-in rules are used."


def over_limit(ticket_id: str | None, graph: str | None = None) -> str | None:
    """Which limit is used up ("today", "this ticket" or "this task today"), else None. No limit set means no question
    to the database."""
    config = get_config_service()
    per_day, per_ticket = config.get("budget.per_day"), config.get("budget.per_ticket")
    per_task = (config.get("budget.per_day_by_task") or {}).get(graph)
    engine = get_engine()
    if engine is None or (per_day is None and per_ticket is None and per_task is None):
        return None
    with rls_transaction(engine, RlsContext.system()) as conn:
        if per_task is not None and conn.execute(text(_DAY + " AND graph = :g"), {"g": graph}).scalar() >= per_task:
            return "this task today"
        if per_day is not None and conn.execute(text(_DAY)).scalar() >= per_day:
            return "today"
        if per_ticket is not None and ticket_id and conn.execute(text(_TICKET), {"t": ticket_id}).scalar() >= per_ticket:
            return "this ticket"
    return None


def tell_leads(which: str) -> None:
    from app.modules.notifications.service import get_service
    from app.modules.tickets.service import tell_role

    message = _ALERT.format(which=which)
    log.warning(message)
    engine = get_engine()
    with rls_transaction(engine, RlsContext.system()) as conn:
        told = conn.execute(text("SELECT 1 FROM app.notifications WHERE kind = 'escalation' AND text = :m "
                                 "AND created_at >= date_trunc('day', now()) LIMIT 1"), {"m": message}).first()
    if not told:
        tell_role(engine, lambda user, kind, body: get_service().create(user, kind, body), "lead", "escalation", message)
