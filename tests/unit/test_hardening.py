import hmac
import json
import time

from fastapi.testclient import TestClient

from app.core.settings import Settings
from app.main import create_app

API = "/api/v1"


def test_security_headers_on_every_answer():
    r = TestClient(create_app(settings=Settings(app_profile="dev"))).get(f"{API}/health")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
    assert r.headers["cache-control"] == "no-store" and "strict-transport-security" not in r.headers


def test_unhandled_errors_never_show_a_stack_trace():
    app = create_app(settings=Settings(app_profile="dev"))

    @app.get("/boom")
    def boom():
        raise RuntimeError("secret detail")

    r = TestClient(app, raise_server_exceptions=False).get("/boom")
    assert r.status_code == 500 and "secret detail" not in r.text and r.headers["content-type"].startswith("application/problem+json")


def test_webhook_without_secret_or_database_is_503_not_open():
    client = TestClient(create_app(settings=Settings(app_profile="dev")))
    r = client.post(f"{API}/webhooks/ticket-created", content=b"{}")
    assert r.status_code == 503


def test_webhook_bad_signature_is_401(monkeypatch):
    from app.modules.tickets import router
    monkeypatch.setattr(router, "get_engine", lambda: object())
    client = TestClient(create_app(settings=Settings(app_profile="dev", ticket_webhook_secret="x" * 8)))
    body = json.dumps({"event": "ticket.created", "ticket_id": "t-1", "created_at": "2026-12-16T09:00:00Z"}).encode()
    headers = {"X-FieldServe-Signature": "sha256=00", "X-FieldServe-Timestamp": str(time.time())}
    r = client.post(f"{API}/webhooks/ticket-created", content=body, headers=headers)
    assert r.status_code == 401 and r.json()["detail"] == "Webhook rejected"
    assert hmac is not None
