"""Chat to ticket on a real PostgreSQL with the restricted `app` login."""
import pytest
from sqlalchemy import text

from tests.integration.test_auth_db import API, CUSTOMER, STAFF, api, auth, login  # noqa: F401  (api is a fixture)


@pytest.fixture
def chat(api):  # noqa: F811
    client, admin = api
    with admin.begin() as c:
        for sql in [
            "INSERT INTO svc.customers VALUES ('c-2','Beta')",
            "INSERT INTO svc.customer_contacts (contact_id, customer_id, name) VALUES ('ct-2','c-2','B')",
            ("INSERT INTO app.users (user_id, role, name, email, phone, contact_id) VALUES "
            "('u-c2','customer','Other','other@example.invalid','9000000009','ct-2')"),
            "INSERT INTO svc.sites VALUES ('s1','c-1','Pune',18.5,73.8)",
            "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','SN-1')",
        ]:
            c.execute(text(sql))
    head = auth(login(client, **CUSTOMER))
    thread = client.post(f"{API}/chat/threads", headers=head, json={}).json()["thread_id"]

    def say(message):
        r = client.post(f"{API}/chat/threads/{thread}/messages", headers=head, json={"text": message})
        assert r.status_code == 202, r.text
        return client.get(f"{API}/chat/threads/{thread}", headers=head).json()

    return client, admin, head, thread, say


def count(admin, table):
    with admin.connect() as c:
        return c.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()


def test_a_chat_ends_in_one_ticket_queued_for_triage(chat):
    client, admin, head, thread, say = chat
    reply, turns = say("Chiller is not cooling")["messages"][-1]["text"], 1
    while "Please confirm" not in reply:  # the follow-up questions
        reply, turns = say("skip")["messages"][-1]["text"], turns + 1
    assert count(admin, "svc.tickets") == 0  # nothing before the customer confirms
    done = say("yes")
    assert done["ticket_id"] and done["ticket_id"] in done["messages"][-1]["text"]
    assert done["ticket_id"] in say("yes")["messages"][-1]["text"]  # saying it twice makes no second ticket
    assert count(admin, "svc.tickets") == 1 and count(admin, "app.jobs") == 1
    with admin.connect() as c:
        assert tuple(c.execute(text("SELECT status, priority FROM svc.tickets")).one()) == ("new", "high")
        assert c.execute(text("SELECT count(*) FROM app.agent_runs WHERE graph = 'intake'")).scalar_one() == turns + 2
        assert c.execute(text("SELECT count(*) FROM app.audit_log WHERE action = 'tool_gateway.create_ticket'")).scalar_one() == 1
    stream = client.get(f"{API}/chat/threads/{thread}/stream", headers=head).text
    assert "event: token" in stream and "event: done" in stream


def test_another_customer_cannot_see_or_write_the_thread(chat):
    client, _, _, thread, say = chat
    say("Chiller is not cooling")
    other = auth(login(client, email="other@example.invalid", phone="9000000009"))
    assert client.get(f"{API}/chat/threads/{thread}", headers=other).status_code == 404
    assert client.post(f"{API}/chat/threads/{thread}/messages", headers=other, json={"text": "yes"}).status_code == 404
    assert client.get(f"{API}/chat/threads/{thread}", headers=auth(login(client, **STAFF))).status_code == 403


def test_blocked_and_empty_messages(chat):
    client, admin, head, thread, say = chat
    assert "cannot help" in say("[[block]] please")["messages"][-1]["text"]
    assert client.post(f"{API}/chat/threads/{thread}/messages", headers=head, json={"text": " "}).status_code == 422
    assert count(admin, "svc.tickets") == 0


def test_a_typed_fault_code_goes_on_the_ticket_and_asking_for_a_person_tells_the_lead(chat):
    _, admin, _, _, say = chat
    with admin.begin() as c:
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title, severity) "
                       "VALUES ('f-e126','m1','E126','Compressor does not start','High')"))
    reply = say("SN-1 shows E126, it has stopped")["messages"][-1]["text"]
    while "Please confirm" not in reply:
        assert "error code" not in reply  # they already told us
        reply = say("skip")["messages"][-1]["text"]
    assert "Fault: E126" in reply
    say("yes")
    with admin.connect() as c:
        assert c.execute(text("SELECT fault_id FROM svc.tickets")).scalar_one() == "f-e126"
    assert "service team" in say("can I talk to a real person please")["messages"][-1]["text"]
    with admin.connect() as c:
        assert c.execute(text("SELECT count(*) FROM app.notifications n JOIN app.users u USING (user_id) "
                              "WHERE u.role = 'lead' AND n.text LIKE 'A customer asked to speak%'")).scalar_one() >= 1
