"""Tasks 302, 303, 304, 311, 314 through the real HTTP API, without a database (fixtures, Fake adapters)."""
import io
import json

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core import deps
from app.core.module_loader import API_PREFIX as API
from app.core.security import Claims, make_token
from app.core.settings import Settings
from app.main import create_app
from app.modules.auth import service as auth_service
from app.modules.notifications import service as notifications
from app.providers import registry

SETTINGS = Settings(app_profile="dev", jwt_secret="test-secret-with-at-least-32-bytes-long")


@pytest.fixture
def client():
    deps.reset_deps()
    registry.reset_instances()
    auth_service.reset_store()
    notifications.get_service.cache_clear()
    from app.core.settings import get_settings

    app = create_app(settings=SETTINGS)
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    return TestClient(app)


def user(sub, role="customer", customer_id=None):
    from datetime import timedelta

    token = make_token(SETTINGS, Claims(sub, role, sub, customer_id=customer_id), "access", timedelta(days=1))
    return {"Authorization": f"Bearer {token}"}


ONE = user("u-customer", customer_id="c-1")
COLLEAGUE = user("u-colleague", customer_id="c-1")
TWO = user("u-customer-2", customer_id="c-2")
ENGINEER = user("u-engineer", role="engineer")


def events(text):
    out = []
    for block in filter(str.strip, text.split("\n\n")):
        fields = dict(line.split(": ", 1) for line in block.splitlines())
        out.append((fields["event"], json.loads(fields["data"])))
    return out


def talk(client, who, *texts):
    thread_id = client.post(f"{API}/chat/threads", headers=who).json()["thread_id"]
    for text in texts:
        r = client.post(f"{API}/chat/threads/{thread_id}/messages", headers=who, json={"text": text})
        assert r.status_code == 202, r.text
    return thread_id


def create_ticket(client, who=ONE):
    thread_id = talk(client, who, "The AquaChill X100 is leaking water, error E02", "no", "yes")
    return client.get(f"{API}/chat/threads/{thread_id}", headers=who).json()["ticket_id"]


# ---------------- 303 ----------------
def test_own_assets_contacts_and_tickets(client):
    assets = client.get(f"{API}/customer/assets", headers=ONE).json()
    assert [a["asset_id"] for a in assets["items"]] == ["a-1", "a-4"]
    page = client.get(f"{API}/customer/assets?limit=1", headers=ONE).json()
    assert len(page["items"]) == 1 and page["next_cursor"] == "1"
    contacts = client.get(f"{API}/customer/contacts", headers=TWO).json()["items"]
    assert {c["customer_id"] for c in contacts} == {"c-2"}
    tickets = client.get(f"{API}/customer/tickets", headers=ONE).json()["items"]
    assert [t["ticket_id"] for t in tickets] == ["t-1"]


@pytest.mark.parametrize("path", ["/customer/assets/a-2", "/customer/tickets/t-2", "/tickets/t-2",
                                  "/tickets/t-2/timeline"])
def test_somebody_elses_id_looks_like_one_that_does_not_exist(client, path):
    refused = client.get(API + path, headers=ONE)
    unknown = client.get(API + path.replace("a-2", "a-none").replace("t-2", "t-none"), headers=ONE)
    assert refused.status_code == unknown.status_code == 404
    assert refused.json()["title"] == unknown.json()["title"]
    assert client.get(API + path, headers=TWO).status_code == 200


def test_feedback_on_somebody_elses_ticket_is_404_and_staff_still_see_every_ticket(client):
    assert client.post(f"{API}/tickets/t-2/feedback", headers=ONE, json={"rating": 1}).status_code == 404
    assert client.get(f"{API}/tickets/t-2", headers=user("u-lead", role="lead")).status_code == 200


def test_staff_may_not_use_the_customer_reads(client):
    for path in ("/customer/assets", "/customer/contacts", "/customer/tickets/t-1", "/chat/resume"):
        assert client.get(API + path, headers=ENGINEER).status_code == 403
        assert client.get(API + path).status_code == 401


# ---------------- 311, 314 ----------------
def test_a_conversation_creates_a_ticket_the_customer_can_read(client):
    ticket_id = create_ticket(client)
    ticket = client.get(f"{API}/customer/tickets/{ticket_id}", headers=ONE).json()
    assert (ticket["asset_id"], ticket["fault_id"], ticket["status"], ticket["priority"]) == \
        ("a-1", "f-02", "new", "high")
    assert "leaking water" in ticket["summary"] and "created_by_user_id" not in ticket
    assert client.get(f"{API}/customer/tickets/{ticket_id}", headers=TWO).status_code == 404


def test_the_stream_sends_the_last_answer_and_can_be_opened_again(client):
    thread_id = talk(client, ONE, "I want to report a problem")
    first = client.get(f"{API}/chat/threads/{thread_id}/stream", headers=ONE)
    assert first.headers["content-type"].startswith("text/event-stream")
    found = events(first.text)
    assert found[-1] == ("done", {}) and found[-2][0] == "message"
    assert "".join(d["text"] for n, d in found if n == "token") == found[-2][1]["text"]
    assert client.get(f"{API}/chat/threads/{thread_id}/stream", headers=ONE).text == first.text


def test_another_customers_thread_is_404_everywhere(client):
    thread_id = talk(client, ONE)
    assert client.get(f"{API}/chat/threads/{thread_id}", headers=TWO).status_code == 404
    assert client.get(f"{API}/chat/threads/{thread_id}", headers=COLLEAGUE).status_code == 404
    assert client.get(f"{API}/chat/threads/{thread_id}/stream", headers=TWO).status_code == 404
    r = client.post(f"{API}/chat/threads/{thread_id}/messages", headers=TWO, json={"text": "hi"})
    assert r.status_code == 404


def test_an_empty_or_huge_message_is_refused(client):
    thread_id = talk(client, ONE)
    for text in ("", "   ", "x" * 4001):
        r = client.post(f"{API}/chat/threads/{thread_id}/messages", headers=ONE, json={"text": text})
        assert r.status_code == 422


def test_the_optional_photo_can_be_added_to_the_new_ticket(client):
    ticket_id = create_ticket(client)
    out = io.BytesIO()
    Image.new("RGB", (8, 8), (9, 9, 9)).save(out, format="PNG")
    files = {"file": ("p.png", out.getvalue(), "image/png")}
    ok = client.post(f"{API}/uploads", headers=ONE, data={"ticket_id": ticket_id}, files=files)
    assert ok.status_code == 201 and ok.json()["ticket_id"] == ticket_id


# ---------------- 302 ----------------
def test_after_a_new_login_the_customer_continues_at_the_same_question(client):
    thread_id = talk(client, ONE, "I want to report a problem", "1")
    again = client.post(f"{API}/auth/login", json={"email": "placeholder1@example.invalid",
                                                   "phone": "PLACEHOLDER-PHONE-1"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {again}"}
    resumed = client.get(f"{API}/chat/resume", headers=headers).json()
    assert resumed["thread"]["thread_id"] == thread_id and resumed["waiting_for_answer"] is True
    assert resumed["open_ticket_count"] == 1 and resumed["open_tickets"][0]["ticket_id"] == "t-1"
    client.post(f"{API}/chat/threads/{thread_id}/messages", headers=headers, json={"text": "it leaks water"})
    messages = client.get(f"{API}/chat/threads/{thread_id}", headers=headers).json()["messages"]
    assert "error code" in messages[-1]["text"]


# ---------------- 304 ----------------
@pytest.fixture
def job_of_one(client, monkeypatch):
    """A finished job for a ticket that customer 1 raised in the chat (dispatch itself is M3's work)."""
    from app.modules.customer import repository

    ticket_id = create_ticket(client)
    real = repository.load
    monkeypatch.setattr(repository, "load", lambda name: real(name) + (
        [{"wo_id": "wo-9", "ticket_id": ticket_id, "engineer_id": "e-1", "status": "in_progress"}]
        if name == "work_orders" else []))
    return ticket_id


def test_finishing_a_job_asks_its_creator_to_review_over_the_live_stream(client, job_of_one):
    r = client.post(f"{API}/jobs/wo-9/request-review", headers=ENGINEER)
    assert r.status_code == 202
    ((name, note), done) = events(client.get(f"{API}/notifications/stream", headers=ONE).text)
    assert name == "notification" and done == ("done", {})
    assert note["kind"] == "review.requested" and note["user_id"] == "u-customer"
    assert note["payload"] == {"wo_id": "wo-9", "ticket_id": job_of_one, "deadline_at": r.json()["deadline_at"]}
    for somebody_else in (COLLEAGUE, TWO):
        assert events(client.get(f"{API}/notifications/stream", headers=somebody_else).text) == [("done", {})]


def test_only_the_creator_can_approve_or_dispute(client, job_of_one):
    def review(who, fixed):
        return client.post(f"{API}/jobs/wo-9/review", headers=who, json={"stars": 4, "fixed": fixed})

    assert review(COLLEAGUE, True).status_code == review(TWO, True).status_code == 403
    assert review(ONE, True).json()["status"] == "closed"
    assert review(ONE, False).json()["status"] == "in_progress"


def test_a_ticket_without_a_creator_falls_back_to_the_customers_login(client):
    assert client.post(f"{API}/jobs/wo-1/request-review", headers=ENGINEER).status_code == 202
    assert [n.kind for n in notifications.get_service().list_for("u-customer-2")] == ["review.requested"]
    assert client.post(f"{API}/jobs/wo-none/request-review", headers=ENGINEER).status_code == 404
