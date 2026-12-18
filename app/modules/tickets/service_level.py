"""Response time of a ticket, from the customer's contract: when it is due, and what that means for priority."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction


def response_due(engine: Engine, ticket_id: str) -> datetime | None:
    """Ticket creation plus the response hours of the asset's contract; None when there is no contract."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text(
            "SELECT t.created_at, min(c.response_hours) AS hours FROM svc.tickets t "
            "JOIN svc.contracts c ON c.asset_id = t.asset_id AND c.customer_id = t.customer_id "
            "WHERE t.ticket_id = :t GROUP BY t.created_at"), {"t": ticket_id}).first()
    if row is None or row.hours is None:
        return None
    return row.created_at + timedelta(hours=float(row.hours))


def pressure(engine: Engine, ticket_id: str, est_cost: float | None, threshold, now: datetime | None = None) -> str:
    """The priority that time and money alone call for: "critical", "high" or "" (no change)."""
    config = get_config_service()
    due = response_due(engine, ticket_id)
    if due is not None:
        left = (due - (now or datetime.now(UTC))).total_seconds() / 3600
        if left <= float(config.require("priority.urgent_hours_left")):
            return "critical"
        if left <= float(config.require("priority.high_hours_left")):
            return "high"
    return "high" if est_cost is not None and threshold is not None and est_cost >= threshold else ""
