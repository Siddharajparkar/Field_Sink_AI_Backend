"""Login (everyone: email or phone, and password), customer review, config endpoints, role data."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.core import deps
from app.core.module_loader import API_PREFIX
from app.core.security import Claims, make_token, read_token
from app.core.settings import Settings
from app.main import create_app
from app.providers import registry

API = API_PREFIX
PHONE = "PLACEHOLDER-PHONE-1"  # placeholders in fixtures/users.json (customer c-1)
EMAIL = "placeholder1@example.invalid"


@pytest.fixture
def client():
    deps.reset_deps()
    registry.reset_instances()
    return TestClient(create_app(settings=Settings(app_profile="dev")))


def bearer(client, role):
    return {"Authorization": "Bearer " + client.post(f"{API}/auth/dev-login", json={"role": role}).json()["access_token"]}


def login(client, **fields):
    return client.post(f"{API}/auth/login", json=fields)


# ---------------- login: email OR phone, and a password (a second step follows when passkeys are on) ----------------
PASSWORD = "fieldserve-dev"  # dev-only fixture password of every fixture user
CUSTOMER = {"identifier": EMAIL, "password": PASSWORD}
CUSTOMER_2 = {"identifier": "placeholder2@example.invalid", "password": PASSWORD}
STAFF = {"email": "lead1@example.invalid", "password": PASSWORD}


def test_customer_logs_in_with_email_and_password(client):
    r = login(client, **CUSTOMER)
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "customer" and "refresh" not in str(body).lower()
    assert "httponly" in r.headers["set-cookie"].lower()  # the refresh token only travels in an httpOnly cookie
    me = client.get(f"{API}/me", headers={"Authorization": f"Bearer {body['access_token']}"}).json()
    assert me["phone"] == PHONE and me["customer_id"] == "c-1" and "password_hash" not in me


def test_access_tokens_preserve_optional_customer_and_engineer_ids():
    settings = Settings(jwt_secret="test-secret-with-at-least-32-bytes-long")
    expected = Claims(sub="u-1", role="engineer", name="Engineer",
                      customer_id="c-1", engineer_id="e-1")
    token = make_token(settings, expected, "access", timedelta(minutes=5))

    assert read_token(settings, token, "access") == expected


def test_a_customer_can_use_the_phone_number_instead_of_the_email(client):
    by_phone = login(client, identifier=PHONE.lower(), password=PASSWORD)  # case and punctuation do not matter
    assert by_phone.status_code == 200 and by_phone.json()["role"] == "customer"
    me = client.get(f"{API}/me", headers={"Authorization": "Bearer " + by_phone.json()["access_token"]}).json()
    assert me["email"] == EMAIL  # the same account as the email login: the two are linked


def test_the_password_is_needed_and_the_phone_is_not_a_password(client):
    assert login(client, identifier=EMAIL).status_code == 401  # no password
    assert login(client, identifier=EMAIL, password="wrong").status_code == 401
    assert login(client, identifier=EMAIL, password=PHONE).status_code == 401  # the phone is not the password any more
    assert login(client, identifier=EMAIL.upper(), password=PASSWORD).status_code == 200  # case does not matter
    assert login(client).status_code == 422  # nobody named


def test_staff_log_in_with_email_and_password(client):
    r = login(client, **STAFF)
    assert r.status_code == 200 and r.json()["role"] == "lead"
    assert login(client, email=STAFF["email"], password="wrong").status_code == 401
    assert login(client, email=STAFF["email"]).status_code == 401  # no password


def test_each_role_has_its_own_entry(client):
    assert login(client, role="customer", **CUSTOMER).status_code == 200
    assert login(client, role="lead", **CUSTOMER).status_code == 401  # a customer cannot use the lead entry
    assert login(client, role="admin", **STAFF).status_code == 401  # a lead cannot use the admin entry
    assert login(client, role="lead", **STAFF).status_code == 200


def test_every_refusal_looks_the_same(client):
    refusals = [login(client, identifier="nobody@example.invalid", password=PASSWORD),
                login(client, identifier=EMAIL, password="wrong"),
                login(client, email=STAFF["email"], password="wrong"),
                login(client, role="admin", **CUSTOMER)]
    assert {r.status_code for r in refusals} == {401}
    assert len({r.json()["detail"] for r in refusals}) == 1  # nobody can find out which contacts exist


def test_the_fixture_users_cannot_log_in_on_a_production_system():
    from tests.support import register_real_adapters, unregister_real_adapters

    try:
        ports = register_real_adapters()
        app = create_app(settings=Settings(app_profile="production", adapters=ports, jwt_secret="j", database_url="postgresql://x"))
    finally:
        unregister_real_adapters()
    assert TestClient(app).post(f"{API}/auth/login", json={**STAFF}).status_code == 401


def test_password_hashes_never_leave_the_server(client):
    users = client.get(f"{API}/admin/users", headers=bearer(client, "lead")).json()["items"]
    assert users and all("password_hash" not in u for u in users)


def test_there_are_no_one_time_code_routes_any_more(client):
    assert client.post(f"{API}/auth/otp/request", json={"email": EMAIL}).status_code == 404
    assert client.post(f"{API}/auth/otp/verify", json={"email": EMAIL}).status_code == 404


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


# ---------------- review: in-app notice, stars, text, "Is the problem fixed?" ----------------
def test_request_review_notifies_the_customer_in_the_app_and_starts_the_deadline(client):
    r = client.post(f"{API}/jobs/wo-1/request-review", headers=bearer(client, "engineer"))
    assert r.status_code == 202 and r.json()["accepted"] is True and r.json()["deadline_at"].endswith("Z")
    sent = registry.get_adapter("notifier").sent
    assert [(m.user_id, m.kind) for m in sent] == [("u-customer-2", "review.requested")]


def test_fixed_yes_closes_the_work_order_and_no_reopens_it(client):
    customer = {"Authorization": f"Bearer {login(client, **CUSTOMER_2).json()['access_token']}"}
    yes = client.post(f"{API}/jobs/wo-1/review", headers=customer, json={"stars": 5, "fixed": True})
    assert yes.status_code == 200 and yes.json()["status"] == "closed"
    no = client.post(f"{API}/jobs/wo-1/review", headers=customer,
                     json={"stars": 2, "text": "Still noisy", "fixed": False})
    assert no.json()["status"] == "in_progress"  # reopened


def test_a_review_needs_stars_and_the_yes_no_answer(client):
    customer = {"Authorization": f"Bearer {login(client, **CUSTOMER_2).json()['access_token']}"}
    assert client.post(f"{API}/jobs/wo-1/review", headers=customer, json={"fixed": True}).status_code == 422
    assert client.post(f"{API}/jobs/wo-1/review", headers=customer, json={"stars": 6, "fixed": True}).status_code == 422
    assert client.post(f"{API}/jobs/wo-1/review", headers=customer, json={"stars": 3}).status_code == 422


def test_only_the_owning_customer_can_review(client):
    owner = login(client, **CUSTOMER_2).json()["access_token"]
    r = client.post(f"{API}/jobs/wo-1/review", headers={"Authorization": f"Bearer {owner}"},
                    json={"stars": 5, "fixed": True})
    assert r.status_code == 200
    other = login(client, **CUSTOMER).json()["access_token"]
    refused = client.post(f"{API}/jobs/wo-1/review", headers={"Authorization": f"Bearer {other}"},
                          json={"stars": 5, "fixed": True})
    assert refused.status_code == 403  # customer c-1 does not own wo-1
    engineer = client.post(f"{API}/jobs/wo-1/review", headers=bearer(client, "engineer"),
                           json={"stars": 5, "fixed": True})
    assert engineer.status_code == 403  # the engineer cannot review for the customer


def test_a_customer_sees_only_their_own_tickets(client):
    mine = client.get(f"{API}/customer/tickets", headers=bearer(client, "customer")).json()["items"]
    assert {t["customer_id"] for t in mine} == {"c-1"}


# ---------------- config ----------------
def test_config_endpoints_validate_version_and_audit(client):
    admin = bearer(client, "lead")
    key = "review.deadline_hours"
    assert client.get(f"{API}/admin/config/{key}", headers=admin).json()["value"] == 48
    r = client.put(f"{API}/admin/config/{key}", headers=admin, json={"value": 24, "reason": "test"})
    assert r.status_code == 200 and r.json()["version"] == 1
    assert client.get(f"{API}/admin/config/{key}", headers=admin).json()["value"] == 24
    assert client.put(f"{API}/admin/config/{key}", headers=admin, json={"value": "x"}).status_code == 422
    assert client.get(f"{API}/admin/config/no.such.key", headers=admin).status_code == 404
    assert client.put(f"{API}/admin/config/{key}", headers=bearer(client, "engineer"), json={"value": 12}).status_code == 403
    entry = deps.get_audit_writer().entries[-1]
    assert entry.action == "config.set" and entry.actor == "u-lead"


def test_runtime_config_has_flags_languages_limits(client):
    body = client.get(f"{API}/config/runtime", headers=bearer(client, "customer")).json()
    assert set(body) == {"flags", "languages", "limits"}
    assert body["flags"]["offline_sync"] is False and body["limits"]["review.deadline_hours"] == 48


def test_a_new_role_is_data_not_code(client, monkeypatch):
    from app.modules.auth import service

    original = service.known_roles
    monkeypatch.setattr(service, "known_roles", lambda: {**original(), "dispatcher": {"permissions": ["x.y"]}})
    r = client.post(f"{API}/auth/dev-login", json={"role": "dispatcher"})
    assert r.status_code == 200 and r.json()["role"] == "dispatcher"
    me = client.get(f"{API}/me", headers={"Authorization": "Bearer " + r.json()["access_token"]})
    assert me.status_code == 403 or me.status_code == 401  # the contract does not list this role yet
