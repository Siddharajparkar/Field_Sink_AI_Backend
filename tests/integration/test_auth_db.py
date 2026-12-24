"""Login, refresh tokens, lockout and admin users on a real PostgreSQL, using the restricted `app` login."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core import deps
from app.core.fixtures import load
from app.core.passwords import hash_password
from app.core.settings import Settings, get_settings
from app.db.session import make_engine
from app.main import create_app
from app.modules.auth import pg_store, service
from tests.integration.test_database import init_roles
from tests.support import database_url_for_role, run_alembic

API = "/api/v1"
STAFF = {"email": "lead@example.invalid", "password": "test-only-password"}
CUSTOMER = {"identifier": "cust@example.invalid", "password": STAFF["password"]}


@pytest.fixture
def api(scratch_db, monkeypatch):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    admin = make_engine(scratch_db)
    with admin.begin() as c:
        for sql in [
            "INSERT INTO svc.product_models VALUES ('m1','Chiller X','chiller')",
            "INSERT INTO svc.customers VALUES ('c-1','Acme')",
            "INSERT INTO svc.customer_contacts (contact_id, customer_id, name, email) VALUES ('ct-1','c-1','A','new@example.invalid')",
            "INSERT INTO svc.depots VALUES ('d1','Pune',18.5,73.8)",
            "INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e-1','d1','Engineer')",
            "INSERT INTO app.roles VALUES ('customer','c'),('lead','l'),('engineer','e')",
            ("INSERT INTO app.users (user_id, role, name, email, phone, contact_id) VALUES "
            "('u-c','customer','Cust','cust@example.invalid','9000000001','ct-1')"),
            ("INSERT INTO app.users (user_id, role, name, email) VALUES ('u-l','lead','Lead','lead@example.invalid'),"
            "('u-e','engineer','Eng','eng@example.invalid')"),
        ]:
            c.execute(text(sql))
        c.execute(text("UPDATE app.users SET password_hash = :h WHERE true"),
                  {"h": hash_password(STAFF["password"])})
    pg_store.load_permissions(admin, load("roles"))  # as startup does
    monkeypatch.setenv("DATABASE_URL", database_url_for_role(scratch_db, "app"))
    get_settings.cache_clear()
    deps.reset_deps()
    service.reset_store()
    client = TestClient(create_app(settings=Settings(app_profile="dev")))
    yield client, admin
    deps.reset_deps()
    get_settings.cache_clear()
    service.reset_store()
    admin.dispose()


def login(client, **fields):
    return client.post(f"{API}/auth/login", json=fields)


def auth(response):
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_users_log_in_from_the_database(api):
    client, _ = api
    r = login(client, **CUSTOMER)
    assert r.status_code == 200
    assert client.get(f"{API}/me", headers=auth(r)).json()["customer_id"] == "c-1"
    assert login(client, **STAFF).json()["role"] == "lead"
    assert login(client, email=STAFF["email"], password="wrong").status_code == 401
    assert login(client, email="nobody@example.invalid", password="x").status_code == 401
    by_phone = login(client, identifier="900-000-0001", password=STAFF["password"])  # the phone finds the same account
    assert by_phone.status_code == 200 and client.get(f"{API}/me", headers=auth(by_phone)).json()["customer_id"] == "c-1"
    assert login(client, identifier="9000000001", password="wrong").status_code == 401


def test_a_disabled_user_cannot_log_in_or_refresh(api):
    client, admin = api
    assert login(client, **STAFF).status_code == 200
    with admin.begin() as c:
        c.execute(text("UPDATE app.users SET active = false WHERE user_id = 'u-l'"))
    assert client.post(f"{API}/auth/refresh").status_code == 401
    assert login(client, **STAFF).status_code == 401


def no_grace():
    deps.get_config_service().set("auth.refresh_reuse_grace_seconds", 0, "test", "test")


def test_a_refresh_token_works_once(api):
    client, admin = api
    no_grace()
    old = login(client, **STAFF).cookies["refresh_token"]
    assert client.post(f"{API}/auth/refresh").status_code == 200
    client.cookies.clear()
    client.cookies.set("refresh_token", old)
    assert client.post(f"{API}/auth/refresh").status_code == 401
    with admin.connect() as c:  # only hashes are stored
        assert old not in str(c.execute(text("SELECT * FROM app.refresh_tokens")).all())


def test_reusing_a_spent_token_later_signs_the_user_out_everywhere(api):
    client, _ = api
    old = login(client, **STAFF).cookies["refresh_token"]
    new = client.post(f"{API}/auth/refresh").cookies["refresh_token"]
    no_grace()
    for token in (old, new):
        client.cookies.clear()
        client.cookies.set("refresh_token", token)
        assert client.post(f"{API}/auth/refresh").status_code == 401


def test_a_token_spent_a_moment_ago_still_works_once_more(api):
    """A reload can cut the answer off before the browser keeps the new token; the old one must still open the session."""
    client, _ = api
    old = login(client, **STAFF).cookies["refresh_token"]
    assert client.post(f"{API}/auth/refresh").status_code == 200
    client.cookies.clear()
    client.cookies.set("refresh_token", old)
    again = client.post(f"{API}/auth/refresh")
    assert again.status_code == 200 and again.json()["role"] == "lead"


def test_a_signed_out_token_gets_no_grace(api):
    client, _ = api
    r = login(client, **STAFF)
    token = r.cookies["refresh_token"]
    assert client.post(f"{API}/auth/logout", headers=auth(r)).status_code == 204
    client.cookies.clear()
    client.cookies.set("refresh_token", token)
    assert client.post(f"{API}/auth/refresh").status_code == 401


def test_each_tab_keeps_its_own_session(api):
    """Three tabs of one browser: own cookie each, a sign-out in one leaves the others."""
    client, _ = api
    tabs = {"customer": ("aaaaaaaa11", CUSTOMER), "lead": ("bbbbbbbb22", STAFF)}
    sessions = {}
    for name, (tab, who) in tabs.items():
        r = client.post(f"{API}/auth/login", json=who, headers={"X-Session-Tab": tab})
        assert r.status_code == 200 and f"refresh_token_{tab}" in r.cookies
        sessions[name] = r
    assert "refresh_token" not in client.cookies
    for name, (tab, _) in tabs.items():
        got = client.post(f"{API}/auth/refresh", headers={"X-Session-Tab": tab})
        assert got.status_code == 200 and got.json()["role"] == ("customer" if name == "customer" else "lead")
    assert client.post(f"{API}/auth/refresh").status_code == 401  # no tab id: the shared cookie, which is not set
    out = client.post(f"{API}/auth/logout", headers={**auth(sessions["lead"]), "X-Session-Tab": "bbbbbbbb22"})
    assert out.status_code == 204
    assert client.post(f"{API}/auth/refresh", headers={"X-Session-Tab": "bbbbbbbb22"}).status_code == 401
    assert client.post(f"{API}/auth/refresh", headers={"X-Session-Tab": "aaaaaaaa11"}).status_code == 200


def test_a_bad_tab_id_is_refused_and_the_switch_turns_it_off(api):
    client, _ = api
    assert client.post(f"{API}/auth/login", json=STAFF, headers={"X-Session-Tab": "../x"}).status_code == 400
    deps.get_config_service().set("auth.session_per_tab", False, "test", "test")
    r = client.post(f"{API}/auth/login", json=STAFF, headers={"X-Session-Tab": "cccccccc33"})
    assert r.status_code == 200 and "refresh_token" in r.cookies


def test_logout_revokes_the_refresh_token(api):
    client, _ = api
    r = login(client, **STAFF)
    token = r.cookies["refresh_token"]
    assert client.post(f"{API}/auth/logout", headers=auth(r)).status_code == 204
    client.cookies.clear()
    client.cookies.set("refresh_token", token)
    assert client.post(f"{API}/auth/refresh").status_code == 401


def test_lockout_applies_once_the_admin_sets_the_time(api):
    client, _ = api
    for _ in range(6):
        assert login(client, email=STAFF["email"], password="wrong").status_code == 401  # not set: no lockout
    service.reset_store()
    deps.get_config_service().set("auth.lockout_minutes", 15, "test", "test")
    for _ in range(5):
        login(client, email=STAFF["email"], password="wrong")
    assert login(client, **STAFF).status_code == 429
    assert login(client, **CUSTOMER).status_code == 200  # only that account


def test_the_lead_manages_users_and_certifications_in_the_database(api):
    client, admin = api
    head = auth(login(client, **STAFF))
    made = client.post(f"{API}/admin/users", headers=head,
                       json={"name": "New", "role": "customer", "email": "New@example.invalid", "phone": "9000000002"})
    assert made.status_code == 201 and made.json()["customer_id"] == "c-1"
    again = client.post(f"{API}/admin/users", headers=head,
                        json={"name": "Twin", "role": "customer", "email": "new@example.invalid"})
    assert again.status_code == 409
    cert = {"engineer_id": "e-1", "model_id": "m1", "expires_on": "2028-01-31"}
    assert client.post(f"{API}/admin/certifications", headers=head, json=cert).status_code == 201
    assert client.post(f"{API}/admin/certifications", headers=head, json={**cert, "model_id": "nope"}).status_code == 409
    with admin.connect() as c:
        assert c.execute(text("SELECT count(*) FROM svc.engineer_skills")).scalar_one() == 1
    assert client.get(f"{API}/admin/users", headers=auth(login(client, **CUSTOMER))).status_code == 403


def test_an_engineer_added_by_the_lead_can_be_certified(api):
    client, _ = api
    lead = auth(login(client, **STAFF))
    body = {"name": "New Engineer", "role": "engineer", "email": "new.engineer@example.invalid"}
    added = client.post(f"{API}/admin/users", json=body, headers=lead)
    assert added.status_code == 201, added.text
    who = added.json()["user_id"]
    assert added.json()["engineer_id"] == who
    cert = {"engineer_id": who, "model_id": "m1", "expires_on": "2030-01-01"}
    assert client.post(f"{API}/admin/certifications", json=cert, headers=lead).status_code == 201
