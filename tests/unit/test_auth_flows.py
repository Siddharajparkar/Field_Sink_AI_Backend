"""Phone login with a one-time code, sign-off by code, config endpoints and role data."""
import pytest
from fastapi.testclient import TestClient

from app.core import deps
from app.core.module_loader import API_PREFIX
from app.core.settings import Settings
from app.main import create_app
from app.providers import registry

API = API_PREFIX
PHONE = "PLACEHOLDER-PHONE-1"  # placeholder in fixtures/users.json


@pytest.fixture
def client():
    deps.reset_deps()
    registry.reset_instances()
    return TestClient(create_app(settings=Settings(app_profile="dev")))


def delivery():
    return registry.get_adapter("otp_delivery")


def bearer(client, role):
    return {"Authorization": "Bearer " + client.post(f"{API}/auth/dev-login", json={"role": role}).json()["access_token"]}


def test_login_with_phone_and_one_time_code(client):
    r = client.post(f"{API}/auth/otp/request", json={"identifier": PHONE, "purpose": "login"})
    assert r.status_code == 202 and r.json()["accepted"] is True
    code = delivery().last_code(PHONE)
    assert len(code) == 6 and code.isdigit()
    r = client.post(f"{API}/auth/otp/verify", json={"identifier": PHONE, "code": code, "purpose": "login"})
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "customer" and "refresh" not in str(body).lower()
    assert "httponly" in r.headers["set-cookie"].lower()  # refresh token only in an httpOnly cookie
    me = client.get(f"{API}/me", headers={"Authorization": f"Bearer {body['access_token']}"}).json()
    assert me["phone"] == PHONE
    # the same code cannot be used twice
    again = client.post(f"{API}/auth/otp/verify", json={"identifier": PHONE, "code": code, "purpose": "login"})
    assert again.status_code == 401


def test_login_with_email_works_too(client):
    email = "engineer1@example.invalid"
    client.post(f"{API}/auth/otp/request", json={"identifier": email, "purpose": "login"})
    code = delivery().last_code(email)
    r = client.post(f"{API}/auth/otp/verify", json={"identifier": email, "code": code, "purpose": "login"})
    assert r.status_code == 200 and r.json()["role"] == "engineer"


def test_wrong_code_and_unknown_identifier(client):
    client.post(f"{API}/auth/otp/request", json={"identifier": PHONE, "purpose": "login"})
    bad = client.post(f"{API}/auth/otp/verify", json={"identifier": PHONE, "code": "abcdef", "purpose": "login"})
    assert bad.status_code == 401
    known = client.post(f"{API}/auth/otp/request", json={"identifier": PHONE, "purpose": "login"}).json()
    unknown = client.post(f"{API}/auth/otp/request", json={"identifier": "+000", "purpose": "login"}).json()
    assert known == unknown  # same reply: no account probing
    assert delivery().last_code("+000") is None


def test_refresh_uses_the_cookie_and_logout_clears_it(client):
    client.post(f"{API}/auth/dev-login", json={"role": "lead"})
    r = client.post(f"{API}/auth/refresh")
    assert r.status_code == 200 and r.json()["role"] == "lead"
    headers = {"Authorization": "Bearer " + r.json()["access_token"]}
    assert client.post(f"{API}/auth/logout", headers=headers).status_code == 204
    assert client.post(f"{API}/auth/refresh").status_code == 401


def test_access_token_is_not_accepted_as_refresh(client):
    access = client.post(f"{API}/auth/dev-login", json={"role": "lead"}).json()["access_token"]
    client.cookies.clear()
    client.cookies.set("refresh_token", access, path="/api/v1/auth")
    assert client.post(f"{API}/auth/refresh").status_code == 401


def test_signoff_needs_the_code_sent_to_the_customer_contact(client):
    eng = bearer(client, "engineer")
    assert client.post(f"{API}/jobs/wo-1/request-signoff", headers=eng).status_code == 202
    code = delivery().last_code("PLACEHOLDER-PHONE-2")  # wo-1 belongs to customer c-2
    assert code and len(code) == 6
    wrong = client.post(f"{API}/jobs/wo-1/signoff", headers=eng, json={"code": "abcdef"})
    assert wrong.status_code == 401
    ok = client.post(f"{API}/jobs/wo-1/signoff", headers=eng, json={"code": code, "rating": 5})
    assert ok.status_code == 200 and ok.json()["status"] == "closed"


def test_config_endpoints_validate_version_and_audit(client):
    admin = bearer(client, "admin")
    assert client.get(f"{API}/admin/config/otp.max_attempts", headers=admin).json()["value"] == 5
    r = client.put(f"{API}/admin/config/otp.max_attempts", headers=admin, json={"value": 3, "reason": "test"})
    assert r.status_code == 200 and r.json()["version"] == 1
    assert client.get(f"{API}/admin/config/otp.max_attempts", headers=admin).json()["value"] == 3
    assert client.put(f"{API}/admin/config/otp.max_attempts", headers=admin, json={"value": "x"}).status_code == 422
    assert client.get(f"{API}/admin/config/no.such.key", headers=admin).status_code == 404
    assert client.put(f"{API}/admin/config/otp.max_attempts", headers=bearer(client, "lead"),
                      json={"value": 4}).status_code == 403
    entry = deps.get_audit_writer().entries[-1]
    assert entry.action == "config.set" and entry.actor == "u-admin"


def test_runtime_config_has_flags_languages_limits(client):
    body = client.get(f"{API}/config/runtime", headers=bearer(client, "customer")).json()
    assert set(body) == {"flags", "languages", "limits"}
    assert body["flags"]["offline_sync"] is False and body["limits"]["otp.length"] == 6


def test_a_new_role_is_data_not_code(client, monkeypatch):
    from app.modules.auth import service

    original = service.known_roles
    monkeypatch.setattr(service, "known_roles", lambda: {**original(), "dispatcher": {"permissions": ["x.y"]}})
    r = client.post(f"{API}/auth/dev-login", json={"role": "dispatcher"})
    assert r.status_code == 200 and r.json()["role"] == "dispatcher"
    me = client.get(f"{API}/me", headers={"Authorization": "Bearer " + r.json()["access_token"]})
    assert me.status_code == 403 or me.status_code == 401  # the contract does not list this role yet
