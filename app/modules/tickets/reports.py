"""Read models for the lead's screens: all numbers are counted from the database at the time of asking."""
from datetime import UTC, datetime, timedelta

from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction


def metrics(engine: Engine) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text(
            "WITH closed AS (SELECT t.ticket_id, t.created_at, "
            "  (SELECT max(e.at) FROM svc.ticket_events e WHERE e.ticket_id = t.ticket_id "
            "   AND e.type = 'status.closed') AS closed_at, "
            "  EXISTS (SELECT 1 FROM svc.ticket_events e WHERE e.ticket_id = t.ticket_id AND (e.type = 'fix.failed' "
            "   OR (e.type = 'status.in_progress' AND e.payload->>'fixed' = 'false'))) AS reopened "
            "  FROM svc.tickets t WHERE t.status = 'closed') "
            "SELECT count(*) FILTER (WHERE closed_at IS NOT NULL) AS closed, "
            "  count(*) FILTER (WHERE closed_at IS NOT NULL AND NOT reopened) AS first_time, "
            "  avg(extract(epoch FROM closed_at - created_at) / 3600) AS hours FROM closed")).first()
        rating = conn.execute(text(
            "SELECT count(*) AS n, avg((payload->>'stars')::numeric) AS stars FROM svc.ticket_events "
            "WHERE type IN ('status.closed', 'status.in_progress') AND payload->>'stars' IS NOT NULL")).first()
    return {"closed_jobs": row.closed,
            "first_time_fix_rate": round(row.first_time / row.closed, 3) if row.closed else None,
            "average_rating": round(float(rating.stars), 2) if rating.stars is not None else None,
            "ratings": rating.n,
            "average_hours_to_close": round(float(row.hours), 1) if row.hours is not None else None}


_WEEK = text(
    "SELECT (SELECT count(*) FROM svc.tickets WHERE created_at >= :s) AS raised, "
    "(SELECT count(*) FROM svc.ticket_events WHERE type = 'status.closed' AND at >= :s) AS closed, "
    "(SELECT count(*) FROM svc.ticket_events WHERE type = 'status.escalated' AND at >= :s) AS to_lead, "
    "(SELECT count(*) FROM app.resolved_cases WHERE published_at >= :s) AS learned, "
    "(SELECT count(*) FROM app.resolved_cases WHERE status = 'demoted') AS withdrawn, "
    "(SELECT count(*) FROM app.recommendations WHERE created_at >= :s) AS suggestions, "
    "(SELECT coalesce(sum(cost), 0) FROM app.agent_runs WHERE started_at >= :s) AS ai_cost")


def weekly(engine: Engine, days: int = 7) -> dict:
    """What the system did by itself lately (627). Read only."""
    since = datetime.now(UTC) - timedelta(days=days)
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(_WEEK, {"s": since}).first()
    return {"since": since.isoformat(), "tickets_raised": row.raised, "tickets_closed": row.closed,
            "sent_to_lead": row.to_lead, "cases_learned": row.learned, "cases_withdrawn": row.withdrawn,
            "suggestions_made": row.suggestions, "ai_cost": float(row.ai_cost)}
