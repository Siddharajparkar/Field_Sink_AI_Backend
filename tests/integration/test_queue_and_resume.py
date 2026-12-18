"""Proof flags reach the lead's queue but not the customer; an unfinished chat is found again."""
from app.core.deps import get_engine
from app.modules.tickets import service as tk
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_copilot_api import as_engineer
from tests.integration.test_end_to_end import (  # noqa: F401  (world is a fixture)
    API,
    CUSTOMER,
    STAFF,
    auth,
    login,
    one,
    raise_ticket,
    work_the_queue,
    world,
)


def test_proof_flags_are_for_staff_only(world):  # noqa: F811
    client, _admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")
    tk.add_event(get_engine(), ticket, "proof.flag", {"note": "Photo blurry or blank"})
    lead = auth(login(client, email="lead@example.invalid", password=STAFF["password"]))
    reasons = [i["reason"] for i in client.get(f"{API}/lead/exceptions", headers=lead).json()["items"]]
    assert "Proof: Photo blurry or blank" in reasons
    customer = auth(login(client, **CUSTOMER))
    seen = [e["type"] for e in client.get(f"{API}/tickets/{ticket}/timeline", headers=customer).json()["items"]]
    assert "ticket.created" in seen and "proof.flag" not in seen
    assert client.get(f"{API}/learning/cases", headers=lead).json() == {"items": []}


def test_an_unfinished_conversation_is_found_again(world):  # noqa: F811
    client, _admin = world
    customer = auth(login(client, **CUSTOMER))
    assert client.get(f"{API}/chat/latest", headers=customer).json() == {"thread_id": None}
    thread = client.post(f"{API}/chat/threads", headers=customer, json={}).json()["thread_id"]
    client.post(f"{API}/chat/threads/{thread}/messages", headers=customer, json={"text": "hello"})
    assert client.get(f"{API}/chat/latest", headers=customer).json() == {"thread_id": thread}


def test_analytics_are_counted_and_notes_are_never_lost(world):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    lead = auth(login(client, email="lead@example.invalid", password=STAFF["password"]))
    found = client.get(f"{API}/lead/analytics", headers=lead)
    assert found.status_code == 200, found.text
    assert (found.json()["chats_started"], found.json()["chats_with_ticket"]) == (1, 1)

    eng = as_engineer(client, admin)
    wo = one(admin, "SELECT wo_id FROM svc.work_orders")
    offer = one(admin, "SELECT offer_id FROM app.offers")
    client.post(f"{API}/engineer/offers/{offer}/accept", headers={**eng, "Idempotency-Key": "q1"})
    client.post(f"{API}/engineer/jobs/{wo}/start", headers={**eng, "Idempotency-Key": "q2"})
    for key, words in (("q3", "Cleaned the coil."), ("q4", "Replaced the fan.")):
        saved = client.post(f"{API}/jobs/{wo}/notes", headers={**eng, "Idempotency-Key": key}, json={"text": words})
        assert saved.status_code == 201, saved.text
    kept = client.get(f"{API}/tickets/{ticket}/timeline?limit=100", headers=lead).json()["items"]
    assert any(e["type"] == "notes.replaced" and e["payload"]["note"] == "Cleaned the coil." for e in kept)
