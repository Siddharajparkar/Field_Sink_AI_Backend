"""The ticket routes on a real PostgreSQL, called through the API as each role (tasks 144, 323, 331, 332, 622)."""
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.settings import Settings
from app.db.session import make_engine
from app.main import create_app
from app.modules.tickets import router as tickets_router
from app.modules.tickets import service as tk
from tests.integration.proof_helpers import give_proof
from tests.integration.test_database import init_roles
from tests.support import make_config, run_alembic

API = "/api/v1"


@pytest.fixture
def api(scratch_db, monkeypatch):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    engine = make_engine(scratch_db)
    with engine.begin() as c:
        for sql in [
            "INSERT INTO svc.product_models VALUES ('m1','Chiller X','chiller')",
            "INSERT INTO svc.customers VALUES ('c-1','Acme'),('c-2','Beta')",
            "INSERT INTO svc.sites VALUES ('s1','c-1','Pune',18.52,73.85)",
            "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','SN1')",
            "INSERT INTO svc.depots VALUES ('d1','Pune',18.5,73.8)",
            "INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e-1','d1','Dev Engineer')",
            "INSERT INTO svc.engineer_skills VALUES ('e-1','m1','2099-12-31')",
        ]:
            c.execute(text(sql))
    config, _, _ = make_config(offer__expiry_minutes=30)
    from app.modules.notifications import service as notices
    monkeypatch.setattr(tickets_router, "get_engine", lambda: engine)
    monkeypatch.setattr(tickets_router, "get_config_service", lambda: config)
    monkeypatch.setattr(notices, "get_service", lambda: notices.NotificationService(engine=engine))
    from app.modules.notifications import router as notices_router
    monkeypatch.setattr(notices_router.service, "get_service", lambda: notices.NotificationService(engine=engine))
    client = TestClient(create_app(settings=Settings(app_profile="dev")))

    def hdr(role):
        token = client.post(f"{API}/auth/dev-login", json={"role": role}).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    yield client, engine, hdr
    engine.dispose()


def test_whole_job_through_the_api(api):
    client, engine, hdr = api
    tid = tk.create_ticket(engine, "c-1", "a1", "Chiller not cooling", "high")["ticket_id"]
    tk.triage(engine, tid)
    tk.route_by_cost(engine, tid, 100.0, 2.0, 500.0, {"high": 60})
    offer = tk.make_offer(engine, tid, 30)
    assert offer["engineer_id"] == "e-1"

    assert client.get(f"{API}/tickets/{tid}", headers=hdr("customer")).json()["status"] == "offered"
    assert client.get(f"{API}/tickets/{tid}", headers=hdr("lead")).status_code == 200
    assert client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("customer")).status_code == 403
    assert client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("engineer")).json()["status"] == "accepted"
    wo = client.get(f"{API}/engineer/jobs", headers=hdr("engineer")).json()["items"][0]["wo_id"]

    assert client.post(f"{API}/jobs/{wo}/draft-log", headers=hdr("engineer")).status_code == 409  # visit not started
    assert client.post(f"{API}/engineer/jobs/{wo}/start", headers=hdr("engineer")).json()["status"] == "in_progress"
    assert client.post(f"{API}/jobs/{wo}/notes", json={"text": " "}, headers=hdr("engineer")).status_code == 422
    assert client.post(f"{API}/jobs/{wo}/notes", json={"text": "Cleaned coil"}, headers=hdr("engineer")).status_code == 201
    draft = client.post(f"{API}/jobs/{wo}/draft-log", headers=hdr("engineer")).json()
    assert draft["summary"] == "Cleaned coil"
    assert client.post(f"{API}/jobs/{wo}/confirm-log", json={**draft, "hours": 1}, headers=hdr("engineer")).status_code == 200
    give_proof(wo, engine)
    review = client.post(f"{API}/jobs/{wo}/request-review", headers=hdr("engineer"))
    assert review.status_code == 202 and review.json()["deadline_at"]
    with engine.connect() as c:  # the deadline job is queued
        assert c.execute(text("SELECT count(*) FROM app.jobs WHERE type = 'review_deadline'")).scalar_one() == 1

    assert client.post(f"{API}/jobs/{wo}/review", json={"stars": 4, "fixed": True}, headers=hdr("customer")).status_code == 200
    assert client.get(f"{API}/tickets/{tid}", headers=hdr("lead")).json()["status"] == "closed"
    types = [e["type"] for e in client.get(f"{API}/tickets/{tid}/timeline", headers=hdr("lead")).json()["items"]]
    assert types[0] == "ticket.created" and types[-1] == "status.closed"
    board = client.get(f"{API}/lead/board", headers=hdr("lead")).json()
    assert [c["status"] for c in board["columns"]] == ["closed"]
    assert len(client.get(f"{API}/customer/tickets", headers=hdr("customer")).json()["items"]) == 1


def test_approval_route_and_missing_config_gives_503(api):
    client, engine, hdr = api
    tid = tk.create_ticket(engine, "c-1", "a1", "x", "high")["ticket_id"]
    tk.triage(engine, tid)
    out = tk.route_by_cost(engine, tid, 900.0, 2.0, 500.0, {"high": 60}, datetime.now(UTC) + timedelta(hours=1))
    listed = client.get(f"{API}/approvals?status=pending", headers=hdr("lead")).json()["items"]
    assert [a["approval_id"] for a in listed] == [out["approval_id"]]
    done = client.post(f"{API}/approvals/{out['approval_id']}/decide", json={"decision": "approve"}, headers=hdr("lead"))
    assert done.json()["status"] == "approved"
    assert client.post(f"{API}/approvals/{out['approval_id']}/decide", json={"decision": "approve"}, headers=hdr("lead")).status_code == 409
    assert client.post(f"{API}/approvals/nope/decide", json={"decision": "maybe"}, headers=hdr("lead")).status_code == 422
    assert client.get(f"{API}/tickets/none", headers=hdr("lead")).status_code == 404


def test_timer_job_escalates_a_late_approval_and_the_queue_script_queues_it(api, monkeypatch):
    from app.jobs import runner
    from app.jobs.handlers import ticket_timers
    from scripts import queue_timers

    _, engine, _ = api
    config, _, _ = make_config(offer__expiry_minutes=30)
    monkeypatch.setattr(ticket_timers, "get_engine", lambda: engine)
    monkeypatch.setattr(ticket_timers, "get_config_service", lambda: config)
    monkeypatch.setattr(queue_timers, "get_engine", lambda: engine)
    tid = tk.create_ticket(engine, "c-1", "a1", "x", "high")["ticket_id"]
    tk.triage(engine, tid)
    tk.route_by_cost(engine, tid, 900.0, 2.0, 500.0, {"high": 60}, datetime.now(UTC) - timedelta(hours=3))
    assert queue_timers.main() == 0
    assert runner.run_once(engine) is True
    with engine.connect() as c:
        assert c.execute(text("SELECT status FROM svc.tickets WHERE ticket_id = :t"), {"t": tid}).scalar_one() == "escalated"
        assert c.execute(text("SELECT status FROM app.jobs WHERE type = 'ticket_timers'")).scalar_one() == "done"


def test_notices_are_rows_in_the_database_and_the_customer_can_read_them(api):
    client, engine, hdr = api
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.customer_contacts (contact_id, customer_id, name) VALUES ('ct1','c-1','Ann')"))
        c.execute(text("INSERT INTO app.roles VALUES ('customer','c')"))
        c.execute(text("INSERT INTO app.users (user_id, role, name, contact_id) VALUES ('u-customer','customer','Ann','ct1')"))
    tid = tk.create_ticket(engine, "c-1", "a1", "x", "high")["ticket_id"]
    tk.triage(engine, tid)
    tk.route_by_cost(engine, tid, 100.0, 2.0, 500.0, {"high": 60})
    offer = tk.make_offer(engine, tid, 30)
    client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("engineer"))
    mine = client.get(f"{API}/notifications", headers=hdr("customer")).json()["items"]
    assert [n["kind"] for n in mine] == ["job_assigned"] and mine[0]["read"] is False
    read = client.post(f"{API}/notifications/{mine[0]['notification_id']}/read", headers=hdr("customer"))
    assert read.json()["read"] is True
    assert client.get(f"{API}/notifications?unread=true", headers=hdr("customer")).json()["items"] == []
    assert client.get(f"{API}/notifications", headers=hdr("lead")).json()["items"] == []  # not someone else's
