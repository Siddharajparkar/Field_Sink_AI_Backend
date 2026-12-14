"""Section viewer (task 163): a forbidden section answers 404, never 403, on a real PostgreSQL and in dev mode."""
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.module_loader import API_PREFIX
from app.core.settings import Settings
from app.db.rls import RlsContext
from app.main import create_app
from app.modules.retrieval import router as retrieval_router
from app.modules.retrieval.service import get_section, role_may_read
from tests.integration.test_retrieval_hybrid import CUSTOMER, ENGINEER, LEAD, kb  # noqa: F401

API = API_PREFIX


def test_a_section_the_role_may_read_comes_back_whole(kb):  # noqa: F811
    engine, _ = kb
    chunk = get_section(engine, ENGINEER, "sop-lock:1.1:0")
    assert chunk.chunk_id == "sop-lock:1.1:0" and chunk.acl_role == "engineer" and chunk.doc_type == "sop"
    assert chunk.text.startswith("Apply lock-out") and chunk.title == "SOP-LOCK"


def test_forbidden_inactive_and_missing_sections_look_the_same(kb):  # noqa: F811
    engine, _ = kb
    assert get_section(engine, CUSTOMER, "sop-lock:1.1:0") is None  # restricted to engineers
    assert get_section(engine, ENGINEER, "sop-gas:1.1:0") is None  # restricted to leads
    assert get_section(engine, LEAD, "old-x100:4.2:0") is None  # document is inactive, even for a lead
    assert get_section(engine, LEAD, "no-such:1.1:0") is None
    assert get_section(engine, LEAD, "sop-gas:1.1:0") is not None
    assert get_section(engine, CUSTOMER, "man-x100:4.2:0") is not None  # public


def test_row_level_security_backs_the_query_up(kb):  # noqa: F811
    engine, _ = kb
    from sqlalchemy import text

    from app.db.rls import rls_transaction
    with rls_transaction(engine, CUSTOMER) as conn:  # the database knows a customer, the query claims lead
        row = conn.execute(text("SELECT count(*) FROM kb.chunks WHERE chunk_id = 'sop-gas:1.1:0'")).scalar_one()
    assert row == 0


def test_a_missing_role_is_a_clear_error(kb):  # noqa: F811
    engine, _ = kb
    with pytest.raises(ValueError, match="role"):
        get_section(engine, RlsContext(role=""), "sop-lock:1.1:0")


def test_python_rule_equals_the_sql_rule(kb):  # noqa: F811
    engine, _ = kb
    from tests.integration.test_retrieval_hybrid import CHUNKS
    for ctx in (CUSTOMER, ENGINEER, LEAD, RlsContext.system()):
        for chunk_id, (doc, _, acl, _) in CHUNKS.items():
            if doc == "old-x100":
                continue  # inactive: the Python rule has no document status to look at
            assert (get_section(engine, ctx, chunk_id) is not None) == role_may_read(ctx.role, acl), (ctx.role, chunk_id)


def api_client(monkeypatch, engine=None):
    monkeypatch.setattr(retrieval_router, "get_engine", lambda: engine)
    return TestClient(create_app(settings=Settings(app_profile="dev")))


def bearer(client, role):
    return {"Authorization": "Bearer " + client.post(f"{API}/auth/dev-login", json={"role": role}).json()["access_token"]}


def test_route_answers_404_not_403_for_a_forbidden_section(kb, monkeypatch):  # noqa: F811
    engine, _ = kb
    client = api_client(monkeypatch, engine)
    ok = client.get(f"{API}/kb/sections/sop-lock:1.1:0", headers=bearer(client, "engineer"))
    assert ok.status_code == 200 and ok.json()["acl_role"] == "engineer" and ok.json()["section_ref"] == "1.1"
    forbidden = client.get(f"{API}/kb/sections/sop-gas:1.1:0", headers=bearer(client, "engineer"))
    missing = client.get(f"{API}/kb/sections/no-such:1.1:0", headers=bearer(client, "engineer"))
    assert forbidden.status_code == 404 and missing.status_code == 404
    assert forbidden.json()["detail"].split(":")[0] == missing.json()["detail"].split(":")[0]
    assert client.get(f"{API}/kb/sections/man-x100:4.2:0", headers=bearer(client, "customer")).status_code == 403  # the role list of the contract


def test_route_follows_a_deactivated_document(kb, monkeypatch):  # noqa: F811
    engine, url = kb
    client = api_client(monkeypatch, engine)
    assert client.get(f"{API}/kb/sections/man-x100:4.2:0", headers=bearer(client, "lead")).status_code == 200
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("UPDATE kb.documents SET status = 'inactive' WHERE doc_id = 'man-x100'")
    assert client.get(f"{API}/kb/sections/man-x100:4.2:0", headers=bearer(client, "lead")).status_code == 404


def test_dev_mode_without_a_database_uses_the_fixtures_with_the_same_rule(monkeypatch):
    client = api_client(monkeypatch, None)
    assert client.get(f"{API}/kb/sections/man-x100:4.2:0", headers=bearer(client, "engineer")).status_code == 200
    assert client.get(f"{API}/kb/sections/nope:1:0", headers=bearer(client, "engineer")).status_code == 404
