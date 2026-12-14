"""Task 114: permission dependency, admin user and certification APIs, certification lookup."""
from datetime import date, timedelta

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core import deps
from app.core.errors import install_error_handlers
from app.core.module_loader import API_PREFIX
from app.core.security import Claims, make_token
from app.core.settings import Settings, get_settings
from app.main import create_app
from app.modules.auth import service
from app.modules.auth.rbac import has_permission, require_permission
from app.providers import registry

API = API_PREFIX
APPROVE = require_permission("approvals.decide")
ROLES = ["customer", "engineer", "lead", "admin"]
ADMIN_ROUTES = [
    ("GET", "/admin/users", None),
    ("POST", "/admin/users", {"name": "New Lead", "role": "lead"}),
    ("PUT", "/admin/users/u-lead", {"name": "Lead Renamed", "role": "lead"}),
    ("GET", "/admin/certifications", None),
    ("POST", "/admin/certifications", {"engineer_id": "e-1", "model_id": "m-z9", "expires_on": "2030-01-01"}),
    ("PUT", "/admin/certifications/cert-e-1-m-x100", {"engineer_id": "e-1", "model_id": "m-x100",
                                                      "expires_on": "2030-01-01"}),
]


@pytest.fixture
def client():
    deps.reset_deps()
    registry.reset_instances()
    service.reset_store()
    return TestClient(create_app(settings=Settings(app_profile="dev")))


def bearer(client, role):
    token = client.post(f"{API}/auth/dev-login", json={"role": role}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---- require_permission on its own ----
@pytest.fixture
def probe():
    app = FastAPI()
    install_error_handlers(app)
    settings = Settings(app_profile="dev")
    app.dependency_overrides[get_settings] = lambda: settings

    @app.get("/approve")
    def approve(claims: Claims = Depends(APPROVE)):
        return {"sub": claims.sub}

    def token(role, minutes=5):
        claims = Claims(sub=f"u-{role}", role=role, name=role)
        return {"Authorization": "Bearer " + make_token(settings, claims, "access", timedelta(minutes=minutes))}

    return TestClient(app), token


def test_role_with_permission_passes(probe):
    client, token = probe
    r = client.get("/approve", headers=token("lead"))
    assert r.status_code == 200 and r.json() == {"sub": "u-lead"}


@pytest.mark.parametrize("role", ["customer", "engineer", "admin", "nobody"])
def test_role_without_permission_gets_403(probe, role):
    client, token = probe
    r = client.get("/approve", headers=token(role))
    assert r.status_code == 403 and "approvals.decide" in r.json()["detail"]


def test_missing_token_gets_401(probe):
    client, _ = probe
    assert client.get("/approve").status_code == 401


def test_expired_token_gets_401(probe):
    client, token = probe
    assert client.get("/approve", headers=token("lead", minutes=-1)).status_code == 401


def test_refresh_token_is_not_an_access_token(probe):
    client, _ = probe
    settings = Settings(app_profile="dev")
    refresh = make_token(settings, Claims("u-lead", "lead", "Lead"), "refresh", timedelta(minutes=5))
    assert client.get("/approve", headers={"Authorization": f"Bearer {refresh}"}).status_code == 401


def test_garbage_token_gets_401(probe):
    client, _ = probe
    assert client.get("/approve", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401


def test_permissions_come_from_role_data():
    assert has_permission("admin", "admin.users")
    assert has_permission("lead", "approvals.decide")
    assert not has_permission("engineer", "admin.users")
    assert not has_permission("unknown-role", "admin.users")


# ---- admin routes: one check per route and role ----
@pytest.mark.parametrize("method,path,body", ADMIN_ROUTES)
@pytest.mark.parametrize("role", [r for r in ROLES if r != "admin"])
def test_admin_routes_refuse_other_roles(client, method, path, body, role):
    r = client.request(method, API + path, json=body, headers=bearer(client, role))
    assert r.status_code == 403


@pytest.mark.parametrize("method,path,body", ADMIN_ROUTES)
def test_admin_routes_need_a_token(client, method, path, body):
    assert client.request(method, API + path, json=body).status_code == 401


@pytest.mark.parametrize("method,path,body", ADMIN_ROUTES)
def test_admin_routes_allow_admin(client, method, path, body):
    r = client.request(method, API + path, json=body, headers=bearer(client, "admin"))
    assert r.status_code in (200, 201), r.text


# ---- admin users ----
def test_list_users_with_permissions_and_role_filter(client):
    h = bearer(client, "admin")
    items = client.get(f"{API}/admin/users", headers=h).json()["items"]
    assert {u["role"] for u in items} == set(ROLES)
    assert all("permissions" in u for u in items)
    leads = client.get(f"{API}/admin/users?role=lead", headers=h).json()["items"]
    assert [u["user_id"] for u in leads] == ["u-lead"]


def test_list_users_pages(client):
    page = client.get(f"{API}/admin/users?limit=2", headers=bearer(client, "admin")).json()
    assert len(page["items"]) == 2 and page["next_cursor"] == "2"


def test_create_user_then_listed(client):
    h = bearer(client, "admin")
    r = client.post(f"{API}/admin/users", json={"name": "Lead Two", "role": "lead"}, headers=h)
    assert r.status_code == 201
    new = r.json()
    assert new["user_id"].startswith("u-") and "approvals.decide" in new["permissions"]
    ids = [u["user_id"] for u in client.get(f"{API}/admin/users?role=lead", headers=h).json()["items"]]
    assert new["user_id"] in ids


def test_create_user_with_unknown_role_is_422(client):
    r = client.post(f"{API}/admin/users", json={"name": "X", "role": "superuser"}, headers=bearer(client, "admin"))
    assert r.status_code == 422


def test_update_user(client):
    h = bearer(client, "admin")
    r = client.put(f"{API}/admin/users/u-engineer", json={"name": "Eng", "role": "lead", "active": False}, headers=h)
    assert r.status_code == 200 and r.json()["role"] == "lead"
    assert service.get_user("u-engineer")["email"] == "engineer1@example.invalid"  # kept
    assert "u-engineer" not in [u["user_id"] for u in service.users_with_role("lead")]  # inactive


def test_update_unknown_user_is_404(client):
    r = client.put(f"{API}/admin/users/u-ghost", json={"name": "X", "role": "lead"}, headers=bearer(client, "admin"))
    assert r.status_code == 404


def test_update_user_with_unknown_role_is_422(client):
    r = client.put(f"{API}/admin/users/u-lead", json={"name": "X", "role": "boss"}, headers=bearer(client, "admin"))
    assert r.status_code == 422


def test_bad_user_body_is_422(client):
    r = client.post(f"{API}/admin/users", json={"name": "No role"}, headers=bearer(client, "admin"))
    assert r.status_code == 422


# ---- certifications ----
def test_certification_lookup_by_engineer(client):
    h = bearer(client, "admin")
    items = client.get(f"{API}/admin/certifications?engineer_id=e-1", headers=h).json()["items"]
    assert {c["model_id"] for c in items} == {"m-x100", "m-p200"}
    assert all(c["engineer_id"] == "e-1" for c in items)
    assert client.get(f"{API}/admin/certifications?engineer_id=e-404", headers=h).json()["items"] == []


def test_expired_certification_is_dropped_by_valid_only(client):
    h = bearer(client, "admin")
    old = (date.today() - timedelta(days=1)).isoformat()
    client.put(f"{API}/admin/certifications/cert-e-1-m-p200",
               json={"engineer_id": "e-1", "model_id": "m-p200", "expires_on": old}, headers=h)
    every = client.get(f"{API}/admin/certifications?engineer_id=e-1", headers=h).json()["items"]
    valid = client.get(f"{API}/admin/certifications?engineer_id=e-1&valid_only=true", headers=h).json()["items"]
    assert len(every) == 2 and [c["model_id"] for c in valid] == ["m-x100"]


def test_create_and_update_certification(client):
    h = bearer(client, "admin")
    r = client.post(f"{API}/admin/certifications",
                    json={"engineer_id": "e-2", "model_id": "m-p200", "expires_on": "2030-01-01"}, headers=h)
    assert r.status_code == 201
    cert_id = r.json()["cert_id"]
    assert service.is_certified("e-2", "m-p200")
    r = client.put(f"{API}/admin/certifications/{cert_id}",
                   json={"engineer_id": "e-2", "model_id": "m-p200", "expires_on": "2031-06-30"}, headers=h)
    assert r.status_code == 200 and r.json()["expires_on"] == "2031-06-30"


def test_update_unknown_certification_is_404(client):
    r = client.put(f"{API}/admin/certifications/cert-ghost",
                   json={"engineer_id": "e-1", "model_id": "m-x100", "expires_on": "2030-01-01"},
                   headers=bearer(client, "admin"))
    assert r.status_code == 404


def test_bad_certification_date_is_422(client):
    r = client.post(f"{API}/admin/certifications",
                    json={"engineer_id": "e-1", "model_id": "m-x100", "expires_on": "soon"},
                    headers=bearer(client, "admin"))
    assert r.status_code == 422


def test_is_certified_respects_expiry():
    service.reset_store()
    assert service.is_certified("e-1", "m-x100", on=date(2027, 12, 31))
    assert not service.is_certified("e-1", "m-x100", on=date(2028, 1, 1))
    assert not service.is_certified("e-2", "m-p200")
    assert service.certifications_for("e-404") == []
