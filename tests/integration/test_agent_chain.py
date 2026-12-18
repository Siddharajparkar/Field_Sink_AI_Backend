"""Intake -> Triage -> engineer -> Copilot on one real PostgreSQL: each step reads what the one before wrote."""
from sqlalchemy import text

from app.modules.agents import triage
from app.modules.tickets import service as tk
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)
from tests.support import make_config


def test_a_ticket_triage_cannot_decide_reaches_an_engineer_through_the_lead(api):  # noqa: F811
    client, engine, hdr = api
    tid = tk.create_ticket(engine, "c-1", "a1", "It makes a strange sound", "medium")["ticket_id"]
    config, _, _ = make_config(offer__expiry_minutes=30)
    assert triage.run(engine, config, tid) == "needs_review"  # no fault code to go on
    assert client.post(f"{API}/tickets/{tid}/dispatch", headers=hdr("engineer")).status_code == 403
    done = client.post(f"{API}/tickets/{tid}/dispatch", headers=hdr("lead"))
    assert done.status_code == 200 and done.json()["status"] == "offered"
    assert client.post(f"{API}/tickets/{tid}/dispatch", headers=hdr("lead")).status_code == 409

    offer = client.get(f"{API}/engineer/jobs", headers=hdr("engineer")).json()["items"][0]
    accepted = client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("engineer"))
    assert accepted.json()["status"] == "accepted"
    with engine.connect() as c:
        assert c.execute(text("SELECT status FROM svc.tickets WHERE ticket_id = :t"), {"t": tid}).scalar_one() == "scheduled"
