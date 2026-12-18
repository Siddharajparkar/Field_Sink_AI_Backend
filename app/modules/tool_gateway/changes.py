"""Undo of one logged row change. It refuses when the record has changed again since, so nothing newer is lost.

A created ticket or work order is cancelled rather than deleted: its history must stay. Approval decisions are
logged but not undoable, because work has already been started on them.
"""
import json
import logging

from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from app.core.audit import AuditEntry
from app.core.deps import get_audit_writer
from app.db.rls import RlsContext, rls_transaction
from app.modules.notifications import service as notifications

log = logging.getLogger(__name__)
# the only tables and keys an undo may touch; nothing from the log is put into SQL without matching this
TABLES = {"svc.tickets": "ticket_id", "svc.work_orders": "wo_id", "svc.engineer_availability": "availability_id",
          "svc.customer_contacts": "contact_id"}
CANCEL_INSTEAD = ("svc.tickets", "svc.work_orders")


class Conflict(ValueError):
    pass


def can_undo(op) -> bool:
    return isinstance(op, dict) and op.get("op") == "row" and TABLES.get(op.get("table")) == op.get("key")


def undo(engine: Engine, row, user_id: str) -> None:
    """`row` is the audit_log row. Raises Conflict when it cannot be put back safely."""
    op, before, after = row.inverse_op, row.before, row.after
    table, key = op["table"], TABLES[op["table"]]
    where = f"{key} = :id"
    try:
        with rls_transaction(engine, RlsContext(role="system", user_id=user_id)) as conn:
            now = conn.execute(text(f"SELECT to_jsonb(t) FROM {table} t WHERE {where} FOR UPDATE"),
                               {"id": op["id"]}).scalar()
            if now != after:
                raise Conflict("The record has changed since; undo the newer change first")
            if before is None:  # it was created
                sql = (f"UPDATE {table} SET status = 'cancelled' WHERE {where}" if table in CANCEL_INSTEAD
                       else f"DELETE FROM {table} WHERE {where}")
                conn.execute(text(sql), {"id": op["id"]})
            else:
                columns = ", ".join(f'"{c}"' for c in before if c.replace("_", "").isalnum())
                source = f"SELECT {columns} FROM jsonb_populate_record(NULL::{table}, CAST(:v AS jsonb))"
                sql = (f"INSERT INTO {table} ({columns}) {source}" if after is None  # it was deleted
                       else f"UPDATE {table} SET ({columns}) = ({source}) WHERE {where}")
                conn.execute(text(sql), {"id": op["id"], "v": json.dumps(before)})
    except IntegrityError as exc:
        raise Conflict("Other records depend on this one, so it cannot be put back") from exc
    get_audit_writer().write(AuditEntry(actor=user_id, action="undo", entity=str(row.audit_id), before=after,
                                        after=before, inverse_op=None))
    _correct(engine, before or after or {})


def _correct(engine: Engine, record: dict) -> None:
    """Tell the engineer and the customer of the record that a change was taken back."""
    try:
        with engine.connect() as conn:
            users = conn.execute(text("SELECT user_id FROM app.users WHERE engineer_id = :e OR customer_id = :c"),
                                 {"e": record.get("engineer_id"), "c": record.get("customer_id")}).all()
        ref = record.get("ticket_id") or record.get("wo_id") or "a record"
        for u in users:
            notifications.get_service().create(u.user_id, "escalation",
                                               f"Correction: a change to {ref} was undone by the service lead.")
    except Exception:
        log.exception("could not send the correction notice")
