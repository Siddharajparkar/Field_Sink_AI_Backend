"""Audit writer that stores rows in app.audit_log."""
import json
import uuid

from sqlalchemy import Engine, text

from app.core.audit import AuditEntry


class PgAuditWriter:
    def __init__(self, engine: Engine):
        self.engine = engine

    def write(self, entry: AuditEntry) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text("INSERT INTO app.audit_log (audit_id, actor, action, entity, before, after, inverse_op) "
                     "VALUES (:id, :actor, :action, :entity, CAST(:before AS jsonb), CAST(:after AS jsonb), "
                     "CAST(:inverse AS jsonb))"),
                {"id": uuid.uuid4().hex, "actor": entry.actor, "action": entry.action, "entity": entry.entity,
                 "before": json.dumps(entry.before), "after": json.dumps(entry.after),
                 "inverse": json.dumps(entry.inverse_op)},
            )
