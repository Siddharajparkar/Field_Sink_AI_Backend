"""Intake -> Triage -> engineer -> Copilot on one real PostgreSQL: each step reads what the one before wrote."""
from sqlalchemy import text

from app.jobs.handlers import assign_engineer
from app.modules.agents import triage
from app.modules.tickets import service as tk
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)
from tests.support import make_config


def test_a_ticket_triage_cannot_decide_reaches_an_engineer_through_the_lead(api, monkeypatch):  # noqa: F811
    client, engine, hdr = api
    monkeypatch.setattr(assign_engineer, "get_engine", lambda: engine)
    tid = tk.create_ticket(engine, "c-1", "a1", "It makes a strange sound", "medium")["ticket_id"]
    config, _, _ = make_config()
    assert triage.run(engine, config, tid) == "needs_review"  # no fault code to go on
    assert client.post(f"{API}/tickets/{tid}/dispatch", headers=hdr("engineer")).status_code == 403
    done = client.post(f"{API}/tickets/{tid}/dispatch", headers=hdr("lead"))
    assert done.status_code == 200 and done.json()["status"] == "offered"
    assert client.post(f"{API}/tickets/{tid}/dispatch", headers=hdr("lead")).status_code == 409
    assign_engineer.handle({"ticket_id": tid})  # the queued job: the model chooses the engineer
    assign_engineer.handle({"ticket_id": tid})  # run twice, still one offer
    with engine.connect() as c:
        assert c.execute(text("SELECT count(*) FROM app.offers WHERE status = 'pending'")).scalar_one() == 1

    offer = client.get(f"{API}/engineer/jobs", headers=hdr("engineer")).json()["items"][0]
    accepted = client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("engineer"))
    assert accepted.json()["status"] == "accepted"
    pack = client.get(f"{API}/engineer/jobs/{offer['wo_id']}/visit-pack", headers=hdr("engineer"))
    assert pack.status_code == 200 and pack.json()["wo_id"] == offer["wo_id"]  # no fault known, still a pack
    with engine.connect() as c:
        assert c.execute(text("SELECT status FROM svc.tickets WHERE ticket_id = :t"), {"t": tid}).scalar_one() == "scheduled"


def test_a_triage_that_breaks_hands_the_ticket_to_the_lead_instead_of_leaving_it_unseen(api, monkeypatch):  # noqa: F811
    from app.jobs.handlers import triage_ticket

    _, engine, _ = api
    tid = tk.create_ticket(engine, "c-1", "a1", "The belt does not move", "medium")["ticket_id"]
    monkeypatch.setattr(triage_ticket, "get_engine", lambda: engine)

    def broken(*args, **kwargs):
        raise RuntimeError("the model and the database disagree")

    monkeypatch.setattr(triage, "run", broken)
    triage_ticket.handle({"ticket_id": tid})  # does not raise: the lead has it
    with engine.connect() as c:
        status = c.execute(text("SELECT status FROM svc.tickets WHERE ticket_id = :t"), {"t": tid}).scalar_one()
        reason = c.execute(text("SELECT payload->>'reason' FROM svc.ticket_events WHERE ticket_id = :t "
                                "AND type = 'status.escalated'"), {"t": tid}).scalar_one()
    assert status == "escalated" and "RuntimeError" in reason
    assert triage.hand_to_lead(engine, tid, "again") is False  # already with the lead: nothing to do
