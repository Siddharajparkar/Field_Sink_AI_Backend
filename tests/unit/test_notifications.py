"""Task 117: notifications store, the three events, routes and the live SSE stream."""
import asyncio
import json
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.core import deps
from app.core.module_loader import API_PREFIX
from app.core.settings import Settings
from app.main import create_app
from app.modules.auth import service as auth_service
from app.modules.notifications import service
from app.modules.notifications.service import NotificationService, stream
from app.providers import registry
from app.providers.notifier.fake import FakeNotifier

API = API_PREFIX


@pytest.fixture
def notes():
    auth_service.reset_store()
    return NotificationService(FakeNotifier())


@pytest.fixture
def client():
    deps.reset_deps()
    registry.reset_instances()
    auth_service.reset_store()
    service.get_service.cache_clear()
    return TestClient(create_app(settings=Settings(app_profile="dev")))


def bearer(client, role):
    token = client.post(f"{API}/auth/dev-login", json={"role": role}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def events(text):
    out = []
    for block in filter(str.strip, text.split("\n\n")):
        fields = dict(line.split(": ", 1) for line in block.splitlines())
        out.append((fields["event"], json.loads(fields["data"])))
    return out


async def collect(gen):
    return [chunk async for chunk in gen]


# ---- service ----
def test_create_stores_and_sends_through_notifier(notes):
    n = notes.create("u-lead", "escalation", "Help", {"ticket_id": "t-1"})
    assert n.notification_id.startswith("n-") and n.read is False and n.payload == {"ticket_id": "t-1"}
    assert notes.list_for("u-lead") == [n]
    sent = notes._notifier.sent
    assert len(sent) == 1 and sent[0].user_id == "u-lead" and sent[0].kind == "escalation"


def test_works_without_notifier():
    n = NotificationService().create("u-1", "ticket_done", "Done")
    assert n.user_id == "u-1"


def test_bad_kind_is_rejected(notes):
    with pytest.raises(ValueError):
        notes.create("u-lead", "party", "x")


def test_list_is_per_user_newest_first(notes):
    a = notes.create("u-lead", "escalation", "a")
    b = notes.create("u-lead", "escalation", "b")
    notes.create("u-admin", "escalation", "c")
    assert [n.notification_id for n in notes.list_for("u-lead")] == [b.notification_id, a.notification_id]


def test_mark_read_only_own(notes):
    n = notes.create("u-lead", "escalation", "x")
    assert notes.mark_read("u-admin", n.notification_id) is None
    assert notes.mark_read("u-lead", n.notification_id).read is True
    assert notes.list_for("u-lead", unread_only=True) == []
    assert notes.mark_read("u-lead", "n-missing") is None


def test_after_returns_only_new_items_for_user(notes):
    notes.create("u-lead", "escalation", "old")
    _, cursor = notes.after("u-lead", 0)
    notes.create("u-admin", "escalation", "other")
    new = notes.create("u-lead", "escalation", "new")
    items, cursor2 = notes.after("u-lead", cursor)
    assert items == [new] and cursor2 == 3


def test_ticket_done_goes_to_one_user(notes):
    n = notes.ticket_done("u-customer", "t-1")
    assert n.kind == "ticket_done" and n.payload == {"ticket_id": "t-1"} and "t-1" in n.text


def test_approval_needed_and_escalation_go_to_every_active_lead(notes):
    auth_service.save_user({"name": "Lead 2", "role": "lead"}, user_id="u-lead2")
    auth_service.save_user({"name": "Old lead", "role": "lead", "active": False}, user_id="u-lead3")
    sent = notes.approval_needed("t-1", "a-1")
    assert {n.user_id for n in sent} == {"u-lead", "u-lead2"}
    assert sent[0].kind == "approval_needed" and sent[0].payload == {"ticket_id": "t-1", "approval_id": "a-1"}
    esc = notes.escalation("t-2", "no engineer")
    assert {n.kind for n in esc} == {"escalation"} and "no engineer" in esc[0].text


# ---- stream generator ----
def test_stream_sends_unread_backlog_then_done(notes):
    first = notes.create("u-lead", "escalation", "one")
    notes.create("u-lead", "escalation", "two")
    notes.mark_read("u-lead", first.notification_id)
    got = events("".join(asyncio.run(collect(stream(notes, "u-lead", wait=0)))))
    assert [e for e, _ in got] == ["notification", "done"] and got[0][1]["text"] == "two"


def test_stream_delivers_new_notification_live(notes):
    async def run():
        async def later():
            await asyncio.sleep(0.2)
            notes.create("u-admin", "escalation", "not mine")
            notes.create("u-lead", "approval_needed", "live")
        task = asyncio.create_task(later())
        chunks = await collect(stream(notes, "u-lead", wait=1, poll=0.05))
        await task
        return chunks
    got = events("".join(asyncio.run(run())))
    assert [d.get("text") for e, d in got if e == "notification"] == ["live"]
    assert got[-1][0] == "done"


def test_stream_sends_ping_when_idle(notes):
    got = events("".join(asyncio.run(collect(stream(notes, "u-lead", wait=0.3, poll=0.05, ping_every=0.1)))))
    assert "ping" in [e for e, _ in got] and got[-1][0] == "done"


# ---- routes ----
def test_list_shows_only_my_notifications(client):
    service.get_service().ticket_done("u-customer", "t-1")
    service.get_service().escalation("t-2", "late")
    lead = client.get(f"{API}/notifications", headers=bearer(client, "lead")).json()["items"]
    customer = client.get(f"{API}/notifications", headers=bearer(client, "customer")).json()["items"]
    assert [n["kind"] for n in lead] == ["escalation"] and [n["kind"] for n in customer] == ["ticket_done"]


def test_list_unread_filter_and_mark_read(client):
    h = bearer(client, "lead")
    n = service.get_service().escalation("t-1", "late")[0]
    r = client.post(f"{API}/notifications/{n.notification_id}/read", headers=h)
    assert r.status_code == 200 and r.json()["read"] is True
    assert client.get(f"{API}/notifications?unread=true", headers=h).json()["items"] == []
    assert len(client.get(f"{API}/notifications", headers=h).json()["items"]) == 1


def test_mark_read_someone_elses_is_404(client):
    n = service.get_service().ticket_done("u-customer", "t-1")
    r = client.post(f"{API}/notifications/{n.notification_id}/read", headers=bearer(client, "lead"))
    assert r.status_code == 404


def test_create_by_lead_and_admin_only(client):
    body = {"user_id": "u-engineer", "kind": "escalation", "text": "Call the lead"}
    for role in ("lead", "admin"):
        r = client.post(f"{API}/notifications", json=body, headers=bearer(client, role))
        assert r.status_code == 201 and r.json()["user_id"] == "u-engineer"
    for role in ("customer", "engineer"):
        assert client.post(f"{API}/notifications", json=body, headers=bearer(client, role)).status_code == 403


def test_create_with_bad_kind_is_422(client):
    body = {"user_id": "u-engineer", "kind": "party", "text": "x"}
    assert client.post(f"{API}/notifications", json=body, headers=bearer(client, "admin")).status_code == 422


@pytest.mark.parametrize("method,path", [("GET", "/notifications"), ("GET", "/notifications/stream"),
                                         ("POST", "/notifications/n-1/read"), ("POST", "/notifications")])
def test_routes_need_a_token(client, method, path):
    assert client.request(method, API + path, json={}).status_code == 401


def test_stream_route_returns_backlog_and_done(client):
    service.get_service().approval_needed("t-1", "a-1")
    r = client.get(f"{API}/notifications/stream", headers=bearer(client, "lead"))
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream")
    assert [e for e, _ in events(r.text)] == ["notification", "done"]


def test_stream_wait_is_bounded(client):
    r = client.get(f"{API}/notifications/stream?wait=999", headers=bearer(client, "lead"))
    assert r.status_code == 422


def test_lead_sees_notification_within_3_seconds(client):
    h = bearer(client, "lead")
    seen = {}

    def listen():
        with client.stream("GET", f"{API}/notifications/stream?wait=5", headers=h) as r:
            for line in r.iter_lines():
                if line.startswith("data:") and "approval_needed" in line:
                    seen["at"] = time.monotonic()
                    return

    t = threading.Thread(target=listen)
    t.start()
    time.sleep(0.5)
    sent_at = time.monotonic()
    service.get_service().approval_needed("t-9", "a-9")
    t.join(timeout=6)
    assert "at" in seen, "lead never saw the notification"
    assert seen["at"] - sent_at < 3
