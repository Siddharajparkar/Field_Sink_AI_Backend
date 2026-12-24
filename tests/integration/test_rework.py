"""A customer who says "not fixed" opens the next round: a new work order, a brief of the earlier visit, a new offer, and
the engineer and the Copilot know what was done before. On a real PostgreSQL, through the API."""
import pytest
from sqlalchemy import text

from app.core import deps
from app.core.audit.pg import PgAuditWriter
from app.jobs import runner
from app.jobs.handlers import rework_ticket
from app.modules.agents import dispatch, facts, triage
from app.modules.tickets import service as tk
from app.modules.tool_gateway import service as gateway
from tests.integration.proof_helpers import give_proof
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)
from tests.support import make_config

SAID = "The beep came back after ten minutes"


def one(engine, sql, **params):
    with engine.connect() as conn:
        return conn.execute(text(sql), params).scalar()


@pytest.fixture
def reopened(api, monkeypatch):  # noqa: F811
    """A finished job that the customer sent back. Returns (client, engine, hdr, ticket, first work order)."""
    client, engine, hdr = api
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title, severity) "
                       "VALUES ('f1','m1','E202','Belt stopped','high')"))
        c.execute(text("INSERT INTO svc.root_causes (root_cause_id, fault_id, description, typical_fix, typical_hours) "
                       "VALUES ('rc1','f1','Worn conveyor belt motor','Replace the conveyor belt motor',1)"))
        c.execute(text("INSERT INTO svc.parts VALUES ('p1','MOTOR-1','Belt motor',120)"))
        c.execute(text("INSERT INTO svc.fault_parts VALUES ('f1','p1')"))
    config, _, _ = make_config(approval__cost_threshold=100000, approval__timer_minutes_by_priority={"high": 60, "medium": 240},
                               estimate__labour_rate_per_hour=1000)
    for target in (deps, tk, facts, dispatch, rework_ticket, gateway):
        monkeypatch.setattr(target, "get_config_service", lambda: config)
    for target in (deps, rework_ticket):
        monkeypatch.setattr(target, "get_engine", lambda: engine)
    monkeypatch.setattr(gateway, "get_audit_writer", lambda: PgAuditWriter(engine))  # the cached one belongs to another test's database
    with engine.begin() as c:  # the engineer has an account, so the notices reach them
        c.execute(text("INSERT INTO app.roles VALUES ('engineer','e') ON CONFLICT DO NOTHING"))
        c.execute(text("INSERT INTO app.users (user_id, role, name, engineer_id) VALUES ('u-eng','engineer','Dev Engineer','e-1')"))
    tid = tk.create_ticket(engine, "c-1", "a1", "Shows error E202", "medium")["ticket_id"]
    assert triage.run(engine, config, tid) == "offered"
    offer = client.get(f"{API}/engineer/jobs", headers=hdr("engineer")).json()["items"][0]
    client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("engineer"))
    wo = offer["wo_id"]
    client.post(f"{API}/engineer/jobs/{wo}/start", headers=hdr("engineer"))
    client.post(f"{API}/jobs/{wo}/notes", json={"text": "Replaced the belt motor. 1 hour."}, headers=hdr("engineer"))
    draft = client.post(f"{API}/jobs/{wo}/draft-log", headers=hdr("engineer")).json()
    client.post(f"{API}/jobs/{wo}/confirm-log", json={**draft, "root_cause": "Worn belt motor", "hours": 1},
                headers=hdr("engineer"))
    give_proof(wo, engine)
    client.post(f"{API}/jobs/{wo}/request-review", headers=hdr("engineer"))
    return client, engine, hdr, tid, wo, config


def test_not_fixed_opens_the_next_round_and_offers_it_with_the_earlier_work(reopened):
    client, engine, hdr, tid, wo, _config = reopened
    done = client.post(f"{API}/jobs/{wo}/review", json={"stars": 2, "text": SAID, "fixed": False}, headers=hdr("customer"))
    assert done.status_code == 200 and done.json()["status"] == "reworked"
    assert one(engine, "SELECT status FROM svc.tickets WHERE ticket_id = :t", t=tid) == "triaged"
    assert one(engine, "SELECT count(*) FROM app.jobs WHERE type = 'rework_ticket'") == 1
    assert one(engine, "SELECT count(*) FROM app.notifications WHERE user_id = 'u-eng' AND kind = 'ticket_reopened'") == 1
    assert one(engine, "SELECT customer_text FROM app.rework_rounds WHERE ticket_id = :t", t=tid) == SAID

    while runner.run_once(engine):
        pass

    new = one(engine, "SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t AND round = 2", t=tid)
    assert one(engine, "SELECT reopened_from_wo_id FROM svc.work_orders WHERE wo_id = :w", w=new) == wo
    assert one(engine, "SELECT status FROM svc.tickets WHERE ticket_id = :t", t=tid) == "offered"
    with engine.connect() as conn:
        row = conn.execute(text("SELECT to_wo_id, brief, status FROM app.rework_rounds")).first()
    assert row.to_wo_id == new and row.status == "triaged"
    assert set(row.brief) == {"what_was_done", "still_wrong", "suspected_causes", "parts_to_check", "advice"}
    assert "belt motor" in row.brief["what_was_done"].lower()  # from the earlier visit's own notes
    assert one(engine, "SELECT count(*) FROM svc.ticket_events WHERE type = 'rework.brief'") == 1
    # the earlier engineer is offered the job again (nobody else is eligible); the offer is on the new work order
    assert one(engine, "SELECT engineer_id FROM app.offers WHERE wo_id = :w AND status = 'pending'", w=new) == "e-1"

    job = next(j for j in client.get(f"{API}/engineer/jobs", headers=hdr("engineer")).json()["items"] if j["wo_id"] == new)
    assert job["round"] == 2 and job["rework"]["customer_said"] == SAID
    assert job["rework"]["previous"]["engineer_name"] == "Dev Engineer"
    assert "belt motor" in job["rework"]["previous"]["summary"].lower()
    assert "belt motor" in facts.job_facts(engine, new, "e-1")["earlier_work"].lower()
    assert SAID in facts.job_facts(engine, new, "e-1")["earlier_work"]
    solved = client.get(f"{API}/engineer/jobs?scope=open", headers=hdr("engineer")).json()["items"]
    assert wo not in [j["wo_id"] for j in solved]  # the answered work order is finished


def test_a_ticket_reopened_too_often_goes_to_the_lead(reopened):
    client, engine, hdr, tid, wo, config = reopened
    config.set("rework.max_rounds", 0, "test", "test")
    assert client.post(f"{API}/jobs/{wo}/review", json={"stars": 1, "text": SAID, "fixed": False},
                       headers=hdr("customer")).status_code == 200
    assert one(engine, "SELECT status FROM svc.tickets WHERE ticket_id = :t", t=tid) == "escalated"
    assert one(engine, "SELECT count(*) FROM app.rework_rounds") == 0
    assert one(engine, "SELECT count(*) FROM app.jobs WHERE type = 'rework_ticket'") == 0
    reasons = [e["reason"] for e in client.get(f"{API}/lead/exceptions", headers=hdr("lead")).json()["items"]]
    assert any("not satisfied" in r.lower() for r in reasons)


def test_the_brief_keeps_only_what_can_be_checked():
    from app.modules.agents.graphs.rework.graph import from_records, read_brief
    reply = ('{"what_was_done": "Replaced the belt motor", "still_wrong": "beep again", '
             '"suspected_causes": ["a", "b", "c", "d"], "parts_to_check": ["MOTOR-1", "MADE-UP-9"], "advice": "Check the wiring"}')
    brief, problem = read_brief(reply, {"MOTOR-1"})
    assert problem is None and brief["parts_to_check"] == ["MOTOR-1"] and len(brief["suspected_causes"]) == 3
    assert read_brief("no json here", {"MOTOR-1"})[1] is not None
    assert read_brief('{"advice": "x"}', set())[0] is None  # says nothing about the work
    assert from_records({"earlier": [{"summary": "Cleaned the coil", "customer_said": "still hot"}]})["still_wrong"] == "still hot"
