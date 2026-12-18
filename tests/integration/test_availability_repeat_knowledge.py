"""An engineer who is off is not offered work, a repeated request is answered once, and triage uses the
knowledge search when neither a code nor a title says which fault it is."""
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core import deps
from app.core.audit.pg import PgAuditWriter
from app.core.security import Claims, make_token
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


def test_off_today_booked_and_uncertified_engineers(api):  # noqa: F811
    _, engine, _ = api
    tid = tk.create_ticket(engine, "c-1", "a1", "Not cooling", "medium")["ticket_id"]
    now = datetime.now().astimezone().replace(hour=12, minute=0, second=0, microsecond=0)

    def candidate(at=now):
        with engine.connect() as c:
            return tk.candidates_for(c, tid, at)[0]

    assert candidate().certified
    with engine.begin() as c:  # off today: the next free day is booked, not today
        c.execute(text("INSERT INTO svc.engineer_availability VALUES ('off', 'e-1', :a, :a)"),
                  {"a": now.replace(hour=0)})
    assert candidate().start.date() > now.date()

    with engine.begin() as c:  # the fault needs a special certificate the engineer does not hold
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, code, model_id) SELECT 'f-x', 'X1', model_id "
                       "FROM svc.assets WHERE asset_id = 'a1'"))
        c.execute(text("INSERT INTO svc.root_causes (root_cause_id, fault_id, required_certs) "
                       "VALUES ('rc-x', 'f-x', 'AUTH-RAD')"))
        c.execute(text("UPDATE svc.tickets SET fault_id = 'f-x' WHERE ticket_id = :t"), {"t": tid})
    assert not candidate().certified
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.certifications (cert_code, name) VALUES ('AUTH-RAD', 'Radiation')"))
        c.execute(text("INSERT INTO svc.engineer_certifications (engineer_id, cert_code, expires_on) "
                       "VALUES ('e-1', 'AUTH-RAD', :d)"), {"d": (now + timedelta(days=30)).date()})
    assert candidate().certified


def test_two_offers_are_not_booked_into_the_same_hours(api):  # noqa: F811
    _, engine, _ = api
    now = datetime.now().astimezone().replace(hour=9, minute=0, second=0, microsecond=0)
    starts = []
    for n in range(2):
        tid = tk.create_ticket(engine, "c-1", "a1", f"Fault {n}", "medium")["ticket_id"]
        tk.triage(engine, tid)
        tk.route_by_cost(engine, tid, 100, 3, 10_000, {"medium": 60}, now)
        tk.make_offer(engine, tid, 30, now)
        with engine.connect() as c:
            starts.append(c.execute(text("SELECT scheduled_at FROM svc.work_orders WHERE ticket_id = :t"),
                                    {"t": tid}).scalar_one())
    assert starts[1] - starts[0] >= timedelta(hours=3)


def test_an_engineer_sets_only_their_own_availability(api, monkeypatch):  # noqa: F811
    client, engine, _hdr = api
    monkeypatch.setattr("app.modules.tickets.router.get_engine", lambda: engine)
    day = (datetime.now().date() + timedelta(days=2)).isoformat()
    claims = Claims(sub="u-e1", role="engineer", name="E", customer_id=None, engineer_id="e-1")
    token = make_token(client.app.state.settings, claims, "access", timedelta(minutes=5))
    own = {"Authorization": f"Bearer {token}"}
    put = client.put(f"{API}/engineers/e-1/availability", json={"date": day, "working": False},
                     headers={**own, "Idempotency-Key": "av-1"})
    assert put.status_code == 200, put.text
    assert next(d for d in put.json()["days"] if d["date"] == day)["working"] is False
    other = client.get(f"{API}/engineers/e-2/availability", headers=own)
    assert other.status_code == 403


def test_profile_is_the_signed_in_engineers_own(api, monkeypatch):  # noqa: F811
    client, engine, _hdr = api
    monkeypatch.setattr("app.modules.tickets.router.get_engine", lambda: engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.certifications (cert_code, name) VALUES ('C-1', 'Radiation')"))
        c.execute(text("INSERT INTO svc.engineer_certifications (engineer_id, cert_code, expires_on) "
                       "VALUES ('e-1', 'C-1', DATE '2020-01-01')"))
    claims = Claims(sub="u-e1", role="engineer", name="E", customer_id=None, engineer_id="e-1")
    token = make_token(client.app.state.settings, claims, "access", timedelta(minutes=5))
    got = client.get(f"{API}/engineer/profile", headers={"Authorization": f"Bearer {token}"}).json()
    assert got["engineer_id"] == "e-1"
    assert [(x["name"], x["expired"]) for x in got["certifications"]] == [("Radiation", True)]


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
