"""Upload API (task 727): file to Blob, ingestion queued, safe names, same file twice changes nothing."""
import base64

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.module_loader import API_PREFIX
from app.core.settings import Settings
from app.main import create_app
from app.modules.kb_admin import router as kb_router
from app.modules.kb_admin import service
from app.providers import registry
from tests.integration.test_retrieval_hybrid import kb  # noqa: F401  (a migrated database with the app login)

API = API_PREFIX
PDF = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


@pytest.fixture
def api(kb, monkeypatch):  # noqa: F811
    engine, url = kb
    registry.reset_instances()
    monkeypatch.setattr(kb_router, "get_engine", lambda: engine)
    client = TestClient(create_app(settings=Settings(app_profile="dev")))
    return client, url, registry.get_adapter("blobstore")


def bearer(client, role):
    return {"Authorization": "Bearer " + client.post(f"{API}/auth/dev-login", json={"role": role}).json()["access_token"]}


def upload(client, role="lead", **fields):
    body = {"doc_type": "manual", "title": "X100 manual", "product_id": "x100", "file_name": "x100.pdf",
            "content_base64": b64(PDF), **fields}
    return client.post(f"{API}/kb/uploads", json=body, headers=bearer(client, role))


def jobs(url):
    with psycopg.connect(url) as conn:
        return conn.execute("SELECT status, payload FROM app.jobs WHERE type = 'ingest_run' ORDER BY created_at").fetchall()


def test_an_upload_is_stored_queued_and_answers_pending(api):
    client, url, blob = api
    r = upload(client)
    assert r.status_code == 201
    doc = r.json()
    assert doc["status"] == "pending" and doc["doc_type"] == "manual" and doc["doc_id"].startswith("manual-")
    path = f"kb/uploads/{doc['doc_id']}/x100.pdf"
    assert blob.get(path) == PDF and blob.files[path][1] == "application/pdf"
    (status, payload), = jobs(url)
    assert status == "queued"
    assert payload["doc_id"] == doc["doc_id"] and payload["blob_path"] == path
    assert payload["acl_role"] == "engineer" and payload["uploaded_by"]  # staff only unless said otherwise
    assert len(payload["content_hash"]) == 64


def test_the_same_file_twice_gives_one_document_one_job(api):
    client, url, blob = api
    first, second = upload(client).json(), upload(client).json()
    assert first == second
    assert len(jobs(url)) == 1 and len(blob.files) == 1


def test_a_different_file_is_a_different_document(api):
    client, url, _ = api
    assert upload(client).json()["doc_id"] != upload(client, content_base64=b64(PDF + b"x")).json()["doc_id"]
    assert len(jobs(url)) == 2


def test_acl_role_can_be_set_and_must_be_known(api):
    client, url, _ = api
    assert upload(client, acl_role="public").status_code == 201
    assert jobs(url)[0][1]["acl_role"] == "public"
    assert upload(client, acl_role="everyone", title="other").status_code == 422


def test_only_lead_and_admin_may_upload(api):
    client, url, _blob = api
    assert upload(client, "customer").status_code == 403
    assert upload(client, "engineer").status_code == 403
    assert upload(client, "lead").status_code == 201
    assert len(jobs(url)) == 1


@pytest.mark.parametrize("fields, why", [
    ({"file_name": "malware.exe"}, ".pdf"),
    ({"content_base64": b64(b"not a pdf at all")}, "not a PDF"),
    ({"content_base64": b64(b"")}, "empty"),
    ({"content_base64": "%%%not-base64%%%"}, "base64"),
    ({"file_name": "notes.txt", "content_base64": b64(b"\xff\xfe\x00bad")}, "UTF-8"),
    ({"file_name": "notes.txt", "content_base64": b64(b"has\x00nul")}, "binary"),
    ({"doc_type": "poem"}, "doc_type"),
    ({"title": "  "}, "required"),
    ({"file_name": None}, "file is required"),
    ({"content_base64": None}, "file is required"),
])
def test_bad_uploads_are_refused_and_leave_nothing_behind(api, fields, why):
    client, url, blob = api
    r = upload(client, **fields)
    assert r.status_code == 422 and why in r.json()["detail"]
    assert jobs(url) == [] and blob.files == {}


def test_a_too_large_file_is_refused(api, monkeypatch):
    client, _url, blob = api
    monkeypatch.setattr(service, "get_config_service", dict)  # no configured size
    monkeypatch.setattr(service, "MAX_UPLOAD_BYTES", 10)
    r = upload(client)
    assert r.status_code == 422 and "larger" in r.json()["detail"] and blob.files == {}


def test_the_file_name_cannot_escape_its_folder(api):
    client, _url, blob = api
    doc = upload(client, file_name="..\\..\\etc/passwd.pdf").json()
    assert list(blob.files) == [f"kb/uploads/{doc['doc_id']}/passwd.pdf"]
    assert service.safe_file_name("a bé/c.TXT") == "c.TXT"
    with pytest.raises(service.UploadError):
        service.safe_file_name("...")


def test_learned_cases_and_lessons_cannot_be_uploaded(api):
    client, url, _ = api
    for kind in ("resolved_case", "lesson", "image_case"):
        assert upload(client, doc_type=kind).status_code == 422
    assert jobs(url) == []


def test_text_documents_are_accepted(api):
    client, _url, blob = api
    r = upload(client, file_name="sop.md", content_base64=b64(b"# Lock-out\nApply lock-out first."), doc_type="sop")
    assert r.status_code == 201 and r.json()["doc_id"].startswith("sop-")
    assert next(iter(blob.files.values()))[1] == "text/markdown"


def test_ingestion_status_follows_the_job_and_pages(api):
    client, url, _ = api
    ids = [upload(client, content_base64=b64(PDF + bytes([i]))).json()["doc_id"] for i in range(3)]
    page = client.get(f"{API}/kb/ingestion-runs?limit=2", headers=bearer(client, "lead")).json()
    assert len(page["items"]) == 2 and page["next_cursor"] == "2"
    assert page["items"][0]["status"] == "pending" and page["items"][0]["finished_at"] is None
    rest = client.get(f"{API}/kb/ingestion-runs?limit=2&cursor=2", headers=bearer(client, "lead")).json()
    assert len(rest["items"]) == 1 and rest["next_cursor"] is None
    assert {r["doc_id"] for r in page["items"] + rest["items"]} == set(ids)
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("UPDATE app.jobs SET status = 'done'")
    done = client.get(f"{API}/kb/ingestion-runs", headers=bearer(client, "lead")).json()["items"]
    assert {r["status"] for r in done} == {"done"} and all(r["finished_at"] for r in done)


def test_dev_mode_without_a_database_keeps_the_phase0_answer(monkeypatch):
    monkeypatch.setattr(kb_router, "get_engine", lambda: None)
    client = TestClient(create_app(settings=Settings(app_profile="dev")))
    meta = {"doc_type": "manual", "title": "T", "product_id": "p"}
    assert client.post(f"{API}/kb/uploads", json=meta, headers=bearer(client, "lead")).json()["status"] == "pending"
    with_file = {**meta, "file_name": "a.pdf", "content_base64": b64(PDF)}
    assert client.post(f"{API}/kb/uploads", json=with_file, headers=bearer(client, "lead")).status_code == 422
