"""Chat to engineer to lead, through the real job worker, with the restricted `app` login."""
import pytest
from sqlalchemy import text

from app.core import deps
from app.jobs.runner import run_once
from tests.integration.test_auth_db import API, CUSTOMER, STAFF, api, auth, login  # noqa: F401  (api is a fixture)


@pytest.fixture
def world(api):  # noqa: F811
    client, admin = api
    with admin.begin() as c:
        for sql in [
            "INSERT INTO svc.sites VALUES ('s1','c-1','Pune',18.5,73.8)",
            "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','SN-1')",
            "INSERT INTO svc.engineer_skills VALUES ('e-1','m1','2099-12-31')",
            "INSERT INTO svc.fault_codes VALUES ('f1','m1','E101','Unit not cooling','high')",
            "INSERT INTO svc.root_causes VALUES ('r1','f1','Fan','Replace',2)",
            "INSERT INTO svc.parts VALUES ('p1','FAN-1','Fan motor',120)",
            "INSERT INTO svc.fault_parts VALUES ('f1','p1')",
        ]:
            c.execute(text(sql))
    config = deps.get_config_service()
    for key, value in {"bot.rate_limit": {"per_minute": 1000, "per_day": 10000},  # several reports in one test
                       "approval.cost_threshold": 500, "estimate.labour_rate_per_hour": 40,
                       "approval.timer_minutes_by_priority": {"critical": 15, "high": 60, "medium": 240, "low": 480}
                       }.items():
        config.set(key, value, "test", "test")
    return client, admin


def raise_ticket(client, words):
    head = auth(login(client, **CUSTOMER))
    thread = client.post(f"{API}/chat/threads", headers=head, json={}).json()["thread_id"]
    def say(message):
        client.post(f"{API}/chat/threads/{thread}/messages", headers=head, json={"text": message})
        return client.get(f"{API}/chat/threads/{thread}", headers=head).json()["messages"][-1]["text"]

    reply = say(words)
    for _ in range(8):  # the follow-up questions
        if "Please confirm" in reply:
            break
        reply = say("skip")
    assert "Please confirm" in reply, reply
    say("yes")
    return client.get(f"{API}/chat/threads/{thread}", headers=head).json()["ticket_id"]


def work_the_queue():
    while run_once(deps.get_engine(), deps.get_config_service()):
        pass


def one(admin, sql):
    with admin.connect() as c:
        return c.execute(text(sql)).scalar_one()


def test_a_chat_reaches_an_engineer_with_no_manual_step(world):
    client, admin = world
    tid = raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    assert one(admin, "SELECT status FROM svc.tickets") == "offered"
    assert one(admin, "SELECT est_cost FROM svc.work_orders") == 200
    assert one(admin, "SELECT engineer_id FROM app.offers") == "e-1"
    assert one(admin, "SELECT count(*) FROM app.jobs WHERE status <> 'done'") == 0

    from app.modules.agents import triage  # running the job again changes nothing
    assert triage.run(deps.get_engine(), deps.get_config_service(), tid) == "skipped"
    assert one(admin, "SELECT count(*) FROM svc.work_orders") == 1


def test_an_expensive_job_waits_for_the_lead_and_is_offered_after_approval(world):
    client, admin = world
    deps.get_config_service().set("approval.cost_threshold", 100, "test", "test")
    raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    assert one(admin, "SELECT status FROM svc.tickets") == "awaiting_approval"
    assert one(admin, "SELECT count(*) FROM app.offers") == 0
    lead = auth(login(client, **STAFF))
    ap = one(admin, "SELECT approval_id FROM app.approvals")
    r = client.post(f"{API}/approvals/{ap}/decide", headers=lead, json={"decision": "approve"})
    assert r.status_code == 200, r.text
    assert one(admin, "SELECT status FROM svc.tickets") == "offered"
    work_the_queue()  # the assignment model chooses the engineer
    assert one(admin, "SELECT count(*) FROM app.offers") == 1


def test_an_unclear_fault_goes_to_the_lead(world):
    client, admin = world
    raise_ticket(client, "Something strange happens sometimes")
    work_the_queue()
    assert one(admin, "SELECT status FROM svc.tickets") == "escalated"
    assert one(admin, "SELECT count(*) FROM svc.work_orders") == 0
    assert one(admin, "SELECT count(*) FROM app.notifications WHERE user_id = 'u-l' AND kind = 'escalation'") == 1


def test_an_engineer_sees_an_offered_ticket_and_no_other(world):
    client, admin = world
    tid = raise_ticket(client, "The chiller is not cooling")
    with admin.begin() as c:
        c.execute(text("UPDATE app.users SET engineer_id = 'e-1', password_hash = "
                       "(SELECT password_hash FROM app.users WHERE user_id = 'u-l') WHERE user_id = 'u-e'"))
    eng = auth(login(client, email="eng@example.invalid", password=STAFF["password"]))
    assert client.get(f"{API}/tickets/{tid}", headers=eng).status_code == 404  # not offered yet
    work_the_queue()
    assert client.get(f"{API}/tickets/{tid}", headers=eng).json()["summary"] == "The chiller is not cooling"
    with admin.begin() as c:
        c.execute(text("UPDATE app.offers SET status = 'expired'"))
    assert client.get(f"{API}/tickets/{tid}", headers=eng).status_code == 404
