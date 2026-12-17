"""The whole loop on one real PostgreSQL: triage searches and recommends, the Copilot proposes, the job closes,
the case passes the automatic gates, and the next outcome counts for or against it."""
from sqlalchemy import text

from app.core import deps
from app.core.settings import get_settings
from app.jobs import runner
from app.jobs.handlers import settle_work_order
from app.modules.agents import copilot, triage
from app.modules.feedback import outcomes
from app.modules.tickets import service as tk
from app.providers import registry
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)
from tests.support import make_config


def one(engine, sql, **params):
    with engine.connect() as conn:
        return conn.execute(text(sql), params).scalar()


def test_a_closed_job_becomes_a_case_that_outcomes_then_score(api, monkeypatch):  # noqa: F811
    client, engine, hdr = api
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title, severity) "
                       "VALUES ('f1','m1','E202','Belt stopped','high')"))
        c.execute(text("INSERT INTO svc.root_causes (root_cause_id, fault_id, description, typical_fix, typical_hours) "
                       "VALUES ('rc1','f1','Worn conveyor belt motor','Replace the conveyor belt motor',1)"))
    config, _, _ = make_config(offer__expiry_minutes=30, approval__cost_threshold=100000,
                               approval__timer_minutes_by_priority={"high": 60, "medium": 240},
                               estimate__labour_rate_per_hour=1000, flags__learning_enabled=True)
    for name, value in (("get_engine", lambda: engine), ("get_config_service", lambda: config)):
        monkeypatch.setattr(deps, name, value)
    monkeypatch.setattr(settle_work_order, "get_engine", lambda: engine)
    from app.modules.tool_gateway import service as gateway
    monkeypatch.setattr(gateway, "get_config_service", lambda: config)
    monkeypatch.setattr(get_settings(), "database_url_ingest", engine.url.render_as_string(hide_password=False))

    tid = tk.create_ticket(engine, "c-1", "a1", "Shows error E202", "medium")["ticket_id"]
    assert triage.run(engine, config, tid) == "offered"
    assert one(engine, "SELECT fix FROM app.recommendations WHERE ticket_id = :t", t=tid) == "Replace the conveyor belt motor"
    assert client.get(f"{API}/tickets/{tid}", headers=hdr("lead")).json()["engineer_name"] == "Dev Engineer"

    offer = client.get(f"{API}/engineer/jobs", headers=hdr("engineer")).json()["items"][0]
    client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("engineer"))
    wo = offer["wo_id"]
    claims = _engineer_claims(client)
    with engine.begin() as c:
        c.execute(text("INSERT INTO app.roles VALUES ('engineer','e') ON CONFLICT DO NOTHING"))
        c.execute(text("INSERT INTO app.users (user_id, role, name) VALUES ('u-engineer','engineer','Dev Engineer')"))
    session = copilot.create_session(engine, claims, wo)
    copilot.post_message(engine, claims, session["session_id"], "What should I do?")
    answer = copilot.last_answer(engine, claims, session["session_id"])
    assert [a["tool"] for a in answer["actions"]] == ["start_visit"]
    proposal = answer["actions"][0]["proposal_id"]
    from app.modules.agents import actions
    assert actions.confirm(engine, proposal, claims.sub, claims.engineer_id)["status"] == "confirmed"
    assert one(engine, "SELECT status FROM svc.work_orders WHERE wo_id = :w", w=wo) == "in_progress"

    notes = "Replaced the conveyor belt motor, it was worn. 1 hour."
    client.post(f"{API}/jobs/{wo}/notes", json={"text": notes}, headers=hdr("engineer"))
    draft = client.post(f"{API}/jobs/{wo}/draft-log", headers=hdr("engineer")).json()
    draft["root_cause"] = "Worn conveyor belt motor"
    assert client.post(f"{API}/jobs/{wo}/confirm-log", json=draft, headers=hdr("engineer")).status_code == 200
    client.post(f"{API}/jobs/{wo}/request-review", headers=hdr("engineer"))
    client.post(f"{API}/jobs/{wo}/review", json={"stars": 5, "fixed": True}, headers=hdr("customer"))
    while runner.run_once(engine):
        pass

    assert one(engine, "SELECT followed AND worked FROM app.recommendation_outcomes") is True
    case_id = one(engine, "SELECT case_id FROM app.resolved_cases WHERE wo_id = :w", w=wo)
    assert one(engine, "SELECT status FROM app.resolved_cases WHERE case_id = :c", c=case_id) == "probation"
    assert one(engine, "SELECT count(*) FROM kb.chunks WHERE doc_id = :d", d=f"case-{case_id}") == 1

    # the next ticket with this fault is recommended the case; followed and worked makes it active
    second = tk.create_ticket(engine, "c-1", "a1", "E202 again", "medium")["ticket_id"]
    with engine.begin() as c:
        c.execute(text("INSERT INTO app.recommendations (rec_id, ticket_id, tier, fix, resolved_case_id) "
                       "VALUES ('rec-x', :t, 'full', 'Replace the conveyor belt motor', :c)"), {"t": second, "c": case_id})
    outcomes.record(engine, second, True, "Replaced the conveyor belt motor")
    assert one(engine, "SELECT status FROM app.resolved_cases WHERE case_id = :c", c=case_id) == "active"
    # a failure counts only when the recommendation was followed
    outcomes.record(engine, second, False, "Changed a fuse in the control box")
    assert one(engine, "SELECT failure_count FROM app.resolved_cases WHERE case_id = :c", c=case_id) == 0
    outcomes.record(engine, second, False, "Replaced the conveyor belt motor")
    assert one(engine, "SELECT failure_count FROM app.resolved_cases WHERE case_id = :c", c=case_id) == 1
    assert registry.get_adapter("guard") is not None


def _engineer_claims(client):
    from app.core.security import read_token

    token = client.post(f"{API}/auth/dev-login", json={"role": "engineer"}).json()["access_token"]
    return read_token(client.app.state.settings, token, "access")
