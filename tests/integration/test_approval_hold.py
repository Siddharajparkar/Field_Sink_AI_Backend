"""A job waiting for approval cannot be moved around it; hold keeps it pending; the lead sees the whole story."""
from sqlalchemy import text

from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_end_to_end import (  # noqa: F401  (world is a fixture)
    API,
    STAFF,
    auth,
    login,
    one,
    raise_ticket,
    work_the_queue,
    world,
)


def test_hold_and_no_way_around_the_approval(world):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    lead = auth(login(client, email="lead@example.invalid", password=STAFF["password"]))
    with admin.begin() as c:  # make this job one that waits for approval
        c.execute(text("UPDATE svc.tickets SET status = 'awaiting_approval' WHERE ticket_id = :t"), {"t": ticket})
        c.execute(text("UPDATE svc.work_orders SET status = 'draft' WHERE ticket_id = :t"), {"t": ticket})
        c.execute(text("INSERT INTO app.approvals (approval_id, ticket_id, kind, status, est_cost, due_at) "
                       "VALUES ('ap-hold', :t, 'cost', 'pending', 99999, now())"), {"t": ticket})
    wo = one(admin, "SELECT wo_id FROM svc.work_orders")

    moved = client.post(f"{API}/tool-gateway/execute", headers={**lead, "Idempotency-Key": "hold-test-1"},
                        json={"tool": "update_work_order_status", "input": {"wo_id": wo, "status": "open"}, "idempotency_key": "hold-test-1"})
    assert moved.status_code == 409, moved.text

    path = f"{API}/approvals/ap-hold/decide"
    assert client.post(path, headers=lead, json={"decision": "hold"}).status_code == 422
    held = client.post(path, headers=lead, json={"decision": "hold", "note": "waiting for the customer"})
    assert held.status_code == 200 and held.json()["status"] == "pending", held.text
    assert one(admin, "SELECT count(*) FROM app.approvals WHERE approval_id = 'ap-hold' "
                      "AND due_at > now() + interval '23 hours'") == 1

    kinds = [e["type"] for e in client.get(f"{API}/tickets/{ticket}/timeline?limit=100", headers=lead).json()["items"]]
    assert "approval.on_hold" in kinds and "agent.triage" in kinds
