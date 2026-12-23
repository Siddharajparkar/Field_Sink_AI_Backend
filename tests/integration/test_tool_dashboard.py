"""The Tool Gateway dashboard API: registry, refusals, repeat keys and audit."""
from datetime import timedelta

from sqlalchemy import text

from app.core import deps
from app.core.audit.pg import PgAuditWriter
from app.core.security import Claims, make_token
from app.modules.tickets import service as tk
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)


def test_run_refuse_repeat_and_audit(api, monkeypatch):  # noqa: F811
    client, engine, _hdr = api
    monkeypatch.setattr("app.modules.tool_gateway.router.get_engine", lambda: engine)
    monkeypatch.setattr("app.modules.tool_gateway.service.get_engine", lambda: engine)
    writer = PgAuditWriter(engine)
    for module in ("dashboard", "service"):
        monkeypatch.setattr(f"app.modules.tool_gateway.{module}.get_audit_writer", lambda: writer)
    monkeypatch.setattr(deps, "get_engine", lambda: engine)
    monkeypatch.setattr("app.modules.tool_gateway.service.get_settings",
                        lambda: client.app.state.settings.model_copy(update={"database_url": "set"}))
    config = deps.get_config_service()
    config.set("approval.cost_threshold", 1000, "test", "test")
    config.set("approval.timer_minutes_by_priority", {"medium": 60}, "test", "test")
    count = [0]

    def call(role, tool, payload, key, engineer=None):
        claims = Claims(sub=f"u-{role}", role=role, name=role, customer_id=None, engineer_id=engineer)
        token = make_token(client.app.state.settings, claims, "access", timedelta(minutes=5))
        count[0] += 1
        return client.post(f"{API}/tool-gateway/execute",
                           json={"tool": tool, "input": payload, "idempotency_key": key},
                           headers={"Authorization": f"Bearer {token}", "Idempotency-Key": f"h-{count[0]}"})

    ticket = {"customer_id": "c-1", "asset_id": "a1", "summary": "Demo ticket"}
    first = call("lead", "create_ticket", ticket, "k-1")
    again = call("lead", "create_ticket", ticket, "k-1")
    assert first.status_code == 200, first.text
    assert (first.json()["replayed"], again.json()["replayed"]) == (False, True)
    assert again.json()["result"] == first.json()["result"]
    assert call("lead", "create_ticket", {**ticket, "summary": "Other"}, "k-1").status_code == 409
    assert call("lead", "create_ticket", {"customer_id": "c-1"}, "k-2").status_code == 422
    assert call("engineer", "create_ticket", ticket, "k-3", "e-1").status_code == 403

    tid = first.json()["result"]["ticket_id"]
    with engine.connect() as c:  # the ticket is queued for triage once, not again for the repeated call
        queued = c.execute(text("SELECT count(*) FROM app.jobs WHERE type = 'triage_ticket' AND payload->>'ticket_id' = :t"),
                           {"t": tid}).scalar_one()
    assert queued == 1
    tk.triage(engine, tid)
    wo = call("lead", "create_work_order", {"ticket_id": tid, "est_cost": 10}, "k-4").json()["result"]["wo_id"]
    status = {"wo_id": wo, "status": "cancelled"}
    assert call("engineer", "update_work_order_status", status, "k-5", "e-1").status_code == 403  # not their job
    assert call("lead", "update_work_order_status", {**status, "status": "banana"}, "k-6").status_code == 422
    made_up = {"ticket_id": tid, "est_cost": 10_000_000, "approval_ref": "trust-me"}
    assert call("lead", "create_work_order", made_up, "k-7").status_code == 422
    with engine.connect() as c:
        actions = [r[0] for r in c.execute(text("SELECT action FROM app.audit_log"))]
    assert "tool_gateway.create_ticket" in actions
    assert "tool_gateway.refused.create_ticket" in actions
    monkeypatch.undo()
    deps.reset_deps()
