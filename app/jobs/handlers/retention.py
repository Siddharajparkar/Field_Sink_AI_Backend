"""Job handler for retention: deletes what is older than `retention.months` (3 by default), once a day.

What is deleted, and only when it is older than the cut-off:
- a ticket that is closed or cancelled, with its work orders, visits, offers, approvals, reopenings, photos (the files
  in the blob store too), photo readings, AI runs, chats and FIXORA conversations about it, and its timeline;
- chats and FIXORA conversations that never became a ticket (or whose ticket is gone);
- notifications, AI runs, expired sign-in tokens and finished background jobs.
What is never deleted: open tickets, the audit log (only the change-log copies of the deleted records go), the knowledge base, the learned cases and lessons, the job history
the learning reads, users, passkeys and consents.
Without a database it only logs.
"""
import logging
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from app.core.deps import get_config_service, get_engine
from app.db.rls import RlsContext, rls_transaction

log = logging.getLogger(__name__)

# a ticket is old when it is finished and nothing happened on it since the cut-off
_OLD_TICKETS = ("SELECT t.ticket_id FROM svc.tickets t WHERE t.status IN ('closed', 'cancelled') AND t.created_at < :cut "
                "AND NOT EXISTS (SELECT 1 FROM svc.ticket_events e WHERE e.ticket_id = t.ticket_id AND e.at >= :cut)")


def cutoff(months: int, now: datetime | None = None) -> datetime:
    """The same day `months` calendar months ago (the last day of that month when it has no such day)."""
    now = now or datetime.now(UTC)
    index = now.year * 12 + now.month - 1 - months
    year, month = divmod(index, 12)
    month += 1
    for day in (now.day, 30, 29, 28):
        try:
            return now.replace(year=year, month=month, day=day)
        except ValueError:
            continue
    raise ValueError("no such date")


def run(engine: Engine, blobs, months: int, now: datetime | None = None) -> dict[str, int]:
    """Deletes in one transaction per group and returns how many rows were removed from each table."""
    cut = cutoff(months, now)
    gone: dict[str, int] = {}

    def delete(conn, table: str, where: str, **args) -> None:
        gone[table] = gone.get(table, 0) + conn.execute(text(f"DELETE FROM {table} WHERE {where}"), {"cut": cut, **args}).rowcount

    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text(f"CREATE TEMP TABLE old_tickets ON COMMIT DROP AS {_OLD_TICKETS}"), {"cut": cut})
        conn.execute(text("CREATE TEMP TABLE old_wos ON COMMIT DROP AS SELECT wo_id FROM svc.work_orders "
                          "WHERE ticket_id IN (SELECT ticket_id FROM old_tickets)"))
        conn.execute(text("CREATE TEMP TABLE old_uploads ON COMMIT DROP AS SELECT upload_id, blob_path FROM app.uploads "
                          "WHERE ticket_id IN (SELECT ticket_id FROM old_tickets)"))
        paths = [r.blob_path for r in conn.execute(text("SELECT blob_path FROM old_uploads")) if r.blob_path]
        conn.execute(text("CREATE TEMP TABLE old_threads ON COMMIT DROP AS SELECT thread_id FROM app.chat_threads t "
                          "WHERE t.ticket_id IN (SELECT ticket_id FROM old_tickets) OR (NOT EXISTS (SELECT 1 FROM "
                          "app.chat_messages m WHERE m.thread_id = t.thread_id AND m.created_at >= :cut) "
                          "AND t.created_at < :cut AND (t.ticket_id IS NULL OR NOT EXISTS (SELECT 1 FROM svc.tickets x "
                          "WHERE x.ticket_id = t.ticket_id)))"), {"cut": cut})
        conn.execute(text("CREATE TEMP TABLE old_sessions ON COMMIT DROP AS SELECT session_id FROM app.copilot_sessions s "
                          "WHERE s.wo_id IN (SELECT wo_id FROM old_wos) OR (s.created_at < :cut AND NOT EXISTS (SELECT 1 "
                          "FROM app.copilot_messages m WHERE m.session_id = s.session_id AND m.created_at >= :cut))"),
                     {"cut": cut})
        delete(conn, "app.signoffs", "visit_id IN (SELECT visit_id FROM app.visits WHERE wo_id IN (SELECT wo_id FROM old_wos))")
        delete(conn, "app.visit_logs", "visit_id IN (SELECT visit_id FROM app.visits WHERE wo_id IN (SELECT wo_id FROM old_wos))")
        delete(conn, "app.visits", "wo_id IN (SELECT wo_id FROM old_wos)")
        delete(conn, "app.offers", "wo_id IN (SELECT wo_id FROM old_wos)")
        delete(conn, "app.location_access_log", "upload_id IN (SELECT upload_id FROM old_uploads)")
        delete(conn, "app.upload_analysis", "upload_id IN (SELECT upload_id FROM old_uploads)")
        delete(conn, "app.uploads", "upload_id IN (SELECT upload_id FROM old_uploads)")
        delete(conn, "app.chat_messages", "thread_id IN (SELECT thread_id FROM old_threads)")
        delete(conn, "app.chat_threads", "thread_id IN (SELECT thread_id FROM old_threads)")
        delete(conn, "app.copilot_messages", "session_id IN (SELECT session_id FROM old_sessions)")
        delete(conn, "app.copilot_sessions", "session_id IN (SELECT session_id FROM old_sessions)")
        delete(conn, "app.recommendation_outcomes", "rec_id IN (SELECT rec_id FROM app.recommendations WHERE ticket_id IN "
                                                    "(SELECT ticket_id FROM old_tickets))")
        delete(conn, "app.recommendations", "ticket_id IN (SELECT ticket_id FROM old_tickets)")
        # the database keeps a copy of every deleted ticket, work order and approval in the change log: those copies go too
        conn.execute(text("CREATE TEMP TABLE old_entities ON COMMIT DROP AS SELECT ticket_id AS id FROM old_tickets UNION "
                          "SELECT wo_id FROM old_wos UNION SELECT approval_id FROM app.approvals WHERE ticket_id IN "
                          "(SELECT ticket_id FROM old_tickets)"))
        delete(conn, "app.approvals", "ticket_id IN (SELECT ticket_id FROM old_tickets)")
        delete(conn, "app.rework_rounds", "ticket_id IN (SELECT ticket_id FROM old_tickets)")
        delete(conn, "app.shadow_runs", "ticket_id IN (SELECT ticket_id FROM old_tickets)")
        delete(conn, "app.agent_steps", "run_id IN (SELECT run_id FROM app.agent_runs WHERE started_at < :cut OR ticket_id IN "
                                        "(SELECT ticket_id FROM old_tickets))")
        delete(conn, "app.agent_runs", "started_at < :cut OR ticket_id IN (SELECT ticket_id FROM old_tickets)")
        delete(conn, "svc.work_order_parts", "wo_id IN (SELECT wo_id FROM old_wos)")
        delete(conn, "svc.work_orders", "wo_id IN (SELECT wo_id FROM old_wos)")
        delete(conn, "svc.ticket_events", "ticket_id IN (SELECT ticket_id FROM old_tickets)")
        delete(conn, "svc.tickets", "ticket_id IN (SELECT ticket_id FROM old_tickets)")
        delete(conn, "app.audit_log", "action LIKE 'change.%' AND entity IN (SELECT id FROM old_entities)")
        delete(conn, "app.notifications", "created_at < :cut")
        delete(conn, "app.refresh_tokens", "expires_at < :cut")
        delete(conn, "app.jobs", "status IN ('done', 'dead') AND updated_at < :cut")
    for path in paths:  # after the rows are gone: a file that cannot be removed is logged and tried again never, not blocking
        try:
            blobs.delete(path)
        except Exception:
            log.warning("retention: photo file %s could not be deleted", path, exc_info=True)
    gone["blobs"] = len(paths)
    return {k: v for k, v in gone.items() if v}


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("retention: no database, nothing to do")
        return
    from app.providers import registry

    months = int(get_config_service().require("retention.months"))
    removed = run(engine, registry.get_adapter("blobstore"), months)
    log.info("retention (older than %s months): removed %s", months, removed or "nothing")
