"""Every change to a ticket or work order is logged and can be taken back, unless something newer would be lost."""
from datetime import timedelta

from sqlalchemy import text

from app.core.audit.pg import PgAuditWriter
from app.core.security import Claims, make_token
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)


def test_undo_restores_and_refuses_when_newer(api, monkeypatch):  # noqa: F811
    client, engine, _hdr = api
    monkeypatch.setattr("app.modules.tool_gateway.router.get_engine", lambda: engine)
    monkeypatch.setattr("app.modules.tool_gateway.changes.get_audit_writer", lambda: PgAuditWriter(engine))
    token = make_token(client.app.state.settings,
                       Claims(sub="u-lead", role="lead", name="L", customer_id=None, engineer_id=None),
                       "access", timedelta(minutes=5))
    head = {"Authorization": f"Bearer {token}"}

    def sql(statement):
        with engine.begin() as c:
            result = c.execute(text(statement))
            return result.scalar() if result.returns_rows else None

    def change(action):
        return sql(f"SELECT audit_id FROM app.audit_log WHERE action = '{action}' ORDER BY at DESC LIMIT 1")

    def undo(audit_id, key):
        return client.post(f"{API}/audit/{audit_id}/undo", headers={**head, "Idempotency-Key": key})

    sql("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, summary, status, priority) "
        "VALUES ('T-U', 'c-1', 'a1', 's', 'new', 'medium')")
    created = change("change.tickets.insert")
    sql("UPDATE svc.tickets SET priority = 'high' WHERE ticket_id = 'T-U'")
    first = change("change.tickets.update")
    sql("UPDATE svc.tickets SET priority = 'critical' WHERE ticket_id = 'T-U'")
    second = change("change.tickets.update")

    assert undo(first, "k1").status_code == 409  # a newer change would be lost
    assert undo(second, "k2").status_code == 200
    assert sql("SELECT priority FROM svc.tickets WHERE ticket_id = 'T-U'") == "high"
    assert undo(first, "k3").status_code == 200
    assert sql("SELECT priority FROM svc.tickets WHERE ticket_id = 'T-U'") == "medium"
    assert undo(created, "k4").status_code == 200
    assert sql("SELECT status FROM svc.tickets WHERE ticket_id = 'T-U'") == "cancelled"
    listed = client.get(f"{API}/audit?limit=100", headers=head).json()["items"]
    assert not next(a for a in listed if a["audit_id"] == str(second))["undoable"]
