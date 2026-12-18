"""Repeat faults, customer questions from public documents, and the duplicate threshold."""
from sqlalchemy import text

from app.core.deps import get_engine
from app.modules.feedback import outcomes
from app.modules.learning.calibrate import pairs, suggest
from app.providers.embedder.fake import create as embedder
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_end_to_end import (  # noqa: F401  (world is a fixture)
    API,
    CUSTOMER,
    auth,
    login,
    one,
    raise_ticket,
    work_the_queue,
    world,
)


def test_the_same_fault_soon_after_closing_is_a_repeat(world):  # noqa: F811
    client, admin = world
    first = raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    with admin.begin() as c:
        fault = c.execute(text("SELECT fault_id FROM svc.fault_codes LIMIT 1")).scalar()
        c.execute(text("UPDATE svc.tickets SET status = 'closed', fault_id = :f"), {"f": fault})
        c.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) "
                       "VALUES ('ev-closed', :t, 'status.closed', '{}', now())"), {"t": first})
    second = raise_ticket(client, "The chiller is still not cooling")
    with admin.begin() as c:
        c.execute(text("UPDATE svc.tickets SET fault_id = :f WHERE ticket_id = :t"), {"f": fault, "t": second})
    engine = get_engine()
    assert outcomes.repeat_of(engine, second, fault) == first
    assert outcomes.repeat_of(engine, second, fault) is None  # noted once
    assert one(admin, "SELECT count(*) FROM svc.ticket_events WHERE type = 'repeat_fault'") == 1


def test_a_question_is_answered_from_public_documents_only(world):  # noqa: F811
    client, admin = world
    with admin.begin() as c:
        for doc, role, body in (("pub", "public", "Clean the chiller filter every month."),
                                ("eng", "engineer", "Clean the chiller compressor contacts with the panel open.")):
            c.execute(text("INSERT INTO kb.documents (doc_id, doc_type, title, version, content_hash, acl_role, status) "
                           "VALUES (:d, 'manual', :d, '1', :d, :r, 'active')"), {"d": doc, "r": role})
            c.execute(text("INSERT INTO kb.chunks (chunk_id, doc_id, section_ref, chunk_text, content_hash, acl_role) "
                           "VALUES (:c, :d, 's', :t, :d, :r)"), {"c": f"{doc}:1", "d": doc, "t": body, "r": role})
    customer = auth(login(client, **CUSTOMER))
    thread = client.post(f"{API}/chat/threads", headers=customer, json={}).json()["thread_id"]

    def say(words):
        sent = client.post(f"{API}/chat/threads/{thread}/messages", headers=customer, json={"text": words})
        assert sent.status_code in (201, 202), sent.text
        return client.get(f"{API}/chat/threads/{thread}", headers=customer).json()["messages"][-1]["text"]

    reply = say("How often should I clean the chiller filter?")
    assert "every month" in reply and "contacts" not in reply


def test_the_threshold_keeps_different_fixes_apart():
    result = suggest(pairs(["Replace the fan belt\nTighten the pulley", "Flush the drain line\nClear the float"]),
                     embedder())
    assert result["same_total"] == 2 and result["different_total"] == 1
    assert 0 < result["threshold"] <= 1
