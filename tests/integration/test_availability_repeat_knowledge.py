"""An engineer who is off is not offered work, a repeated request is answered once, and triage uses the
knowledge search when neither a code nor a title says which fault it is."""
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core import deps
from app.core.audit.pg import PgAuditWriter
from app.core.settings import Settings
from app.main import create_app
from app.modules.agents import triage
from app.modules.auth import pg_store
from app.modules.auth import service as auth
from app.modules.kb_admin.ingest import load_fault_records
from app.modules.tickets import service as tk
from app.providers import registry
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)
from tests.support import make_config


def test_off_today_is_not_a_candidate(api):  # noqa: F811
    _, engine, _ = api
    tid = tk.create_ticket(engine, "c-1", "a1", "Not cooling", "medium")["ticket_id"]
    now = datetime.now().astimezone().replace(hour=12, minute=0, second=0, microsecond=0)
    add = text("INSERT INTO svc.engineer_availability VALUES (:i, 'e-1', :a, :b)")
    with engine.connect() as c:
        assert [x.engineer_id for x in tk.candidates_for(c, tid, now)] == ["e-1"]  # no roster: available
    with engine.begin() as c:
        c.execute(add, {"i": "off", "a": now.replace(hour=0), "b": now.replace(hour=0)})
    with engine.connect() as c:
        assert tk.candidates_for(c, tid, now) == []
        assert tk.candidates_for(c, tid, now + timedelta(days=1)) != []


def test_a_repeated_request_is_done_once_and_remembered(api, monkeypatch):  # noqa: F811
    _, engine, _ = api
    url = engine.url.render_as_string(hide_password=False)
    monkeypatch.setattr(deps, "get_engine", lambda: engine)
    monkeypatch.setattr("app.main.get_engine", lambda: engine)
    settings = Settings(app_profile="dev", database_url=url)

    def call(body, key="k-1"):
        client = TestClient(create_app(settings=settings))  # a new application each time, like after a restart
        token = client.post(f"{API}/auth/dev-login", json={"role": "customer"}).json()["access_token"]
        return client.post(f"{API}/chat/threads", json=body,
                           headers={"Authorization": f"Bearer {token}", "Idempotency-Key": key})

    with engine.begin() as c:
        c.execute(text("INSERT INTO app.roles VALUES ('customer','c') ON CONFLICT DO NOTHING"))
        c.execute(text("INSERT INTO app.users (user_id, role, name) VALUES ('u-customer','customer','C') "
                       "ON CONFLICT DO NOTHING"))
    from app.modules.agents import router as agents
    monkeypatch.setattr(agents, "get_engine", lambda: engine)
    first, again = call({"language": "en"}), call({"language": "en"})
    assert first.status_code < 300, first.text
    assert again.json() == first.json()
    assert call({"language": "hi"}).status_code == 409
    assert call({"language": "en"}, key="k-2").json() != first.json()


def test_triage_finds_the_fault_through_the_knowledge_base(api, monkeypatch):  # noqa: F811
    _, engine, _ = api
    with engine.begin() as c:
        for fid, title, cause in (("f1", "Alpha", "Worn conveyor belt motor"), ("f2", "Beta", "Blocked drain pipe")):
            c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title, severity) "
                           "VALUES (:f,'m1',:code,:t,'high')"), {"f": fid, "code": f"X-{fid}", "t": title})
            c.execute(text("INSERT INTO svc.root_causes (root_cause_id, fault_id, description, typical_fix, "
                           "typical_hours) VALUES (:r, :f, :d, 'Replace it', 1)"),
                      {"r": f"rc-{fid}", "f": fid, "d": cause})
    url = engine.url.render_as_string(hide_password=False)
    assert load_fault_records(engine, url, registry.get_adapter("embedder")) == 2
    config, _, _ = make_config(offer__expiry_minutes=30, approval__cost_threshold=100000,
                               approval__timer_minutes_by_priority={"high": 60, "medium": 240},
                               estimate__labour_rate_per_hour=1000)
    monkeypatch.setattr(deps, "get_engine", lambda: engine)
    monkeypatch.setattr(deps, "get_config_service", lambda: config)
    from app.modules.tool_gateway import service as gateway
    monkeypatch.setattr(gateway, "get_config_service", lambda: config)
    monkeypatch.setattr(gateway, "get_audit_writer", lambda: PgAuditWriter(engine))
    tid = tk.create_ticket(engine, "c-1", "a1", "The conveyor motor sounds worn out", "medium")["ticket_id"]
    assert triage.run(engine, config, tid) == "offered"
    with engine.connect() as c:
        assert c.execute(text("SELECT fault_id FROM svc.tickets WHERE ticket_id = :t"), {"t": tid}).scalar() == "f1"
    assert datetime.now(UTC)


def test_permissions_come_from_the_database(api, monkeypatch):  # noqa: F811
    _, engine, _ = api
    pg_store.load_permissions(engine, [{"role": "lead", "permissions": ["audit.read", "admin.config"]}])
    monkeypatch.setattr(auth, "get_engine", lambda: engine)
    assert auth.permissions_for("lead") == ["admin.config", "audit.read"]
    with engine.begin() as c:
        c.execute(text("DELETE FROM app.role_permissions WHERE permission = 'audit.read'"))
    pg_store.load_permissions(engine, [{"role": "lead", "permissions": ["audit.read"]}])  # a rerun changes nothing
    assert auth.permissions_for("lead") == ["admin.config"]
