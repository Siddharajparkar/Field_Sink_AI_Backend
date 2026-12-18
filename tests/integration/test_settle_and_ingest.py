"""What the background jobs change in the database: settling a closed job, ingesting an uploaded document, and the
lead's screens that read the result. Real PostgreSQL, called through the API."""
import shutil

import pytest
from sqlalchemy import text

from app.core import deps
from app.core.settings import get_settings
from app.db.rls import RlsContext
from app.jobs import runner
from app.jobs.handlers import ingest_run, settle_work_order
from app.modules.kb_admin import ingest as kb_ingest
from app.modules.kb_admin import service as kb
from app.modules.retrieval.service import search
from app.modules.tickets import service as tk
from app.providers import registry
from tests.integration.proof_helpers import give_proof
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)
from tests.integration.tiny_pdf import make_pdf


def one(engine, sql, **params):
    with engine.connect() as conn:
        return conn.execute(text(sql), params).scalar()


def run_jobs(engine):
    while runner.run_once(engine):
        pass


def test_a_closed_job_uses_up_stock_and_becomes_repair_history(api, monkeypatch):  # noqa: F811
    client, engine, hdr = api
    monkeypatch.setattr(settle_work_order, "get_engine", lambda: engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.parts (part_id, part_no, name) VALUES ('p-1','HV-100','High voltage cable')"))
        c.execute(text("INSERT INTO svc.stock (depot_id, part_id, qty) VALUES ('d1','p-1',5)"))
    tid = tk.create_ticket(engine, "c-1", "a1", "No exposure", "high")["ticket_id"]
    tk.triage(engine, tid)
    tk.route_by_cost(engine, tid, 100.0, 2.0, 500.0, {"high": 60})
    offer = tk.make_offer(engine, tid, 30)
    client.post(f"{API}/engineer/offers/{offer['offer_id']}/accept", headers=hdr("engineer"))
    wo = client.get(f"{API}/engineer/jobs", headers=hdr("engineer")).json()["items"][0]["wo_id"]
    client.post(f"{API}/engineer/jobs/{wo}/start", headers=hdr("engineer"))
    client.post(f"{API}/jobs/{wo}/notes", json={"text": "Changed the cable, 1 hour"}, headers=hdr("engineer"))
    log = {"summary": "Changed the cable", "hours": 1, "parts_used": [{"part_id": "HV-100", "qty": 2}]}
    assert client.post(f"{API}/jobs/{wo}/confirm-log", json=log, headers=hdr("engineer")).status_code == 200
    give_proof(wo, engine)
    client.post(f"{API}/jobs/{wo}/request-review", headers=hdr("engineer"))
    assert client.post(f"{API}/jobs/{wo}/review", json={"stars": 5, "fixed": True},
                       headers=hdr("customer")).status_code == 200

    run_jobs(engine)
    assert one(engine, "SELECT qty FROM svc.stock WHERE part_id = 'p-1'") == 3
    assert one(engine, "SELECT qty FROM svc.work_order_parts WHERE wo_id = :w", w=wo) == 2
    assert one(engine, "SELECT fix FROM svc.work_orders_history WHERE history_id = :h", h=f"hist-{wo}") == "Changed the cable"
    settle_work_order.handle({"wo_id": wo})  # a repeat takes nothing more from stock
    assert one(engine, "SELECT qty FROM svc.stock WHERE part_id = 'p-1'") == 3

    metrics = client.get(f"{API}/lead/metrics", headers=hdr("lead")).json()
    assert metrics["closed_jobs"] == 1 and metrics["first_time_fix_rate"] == 1
    assert metrics["average_rating"] == 5 and metrics["ratings"] == 1
    assert client.get(f"{API}/lead/metrics", headers=hdr("engineer")).status_code == 403


needs_pipeline = pytest.mark.skipif(kb_ingest.ingestion_folder() is None or shutil.which("uv") is None,
                                    reason="the ingestion repository or uv is not on this computer")


@needs_pipeline
def test_an_uploaded_document_is_ingested_listed_and_found(api, monkeypatch, tmp_path):  # noqa: F811
    """The whole path: upload, job, the ingestion pipeline's `add` command, search, the lead's document list."""
    client, engine, hdr = api
    monkeypatch.setenv("LOCAL_BLOB_DIR", str(tmp_path))
    ingest_url = engine.url.render_as_string(hide_password=False)
    monkeypatch.setattr(get_settings(), "database_url_ingest", ingest_url)
    blob, embedder = registry.get_adapter("blobstore"), registry.get_adapter("embedder")
    body = b"# Exposure error E02\nCheck the high voltage cable before replacing the generator board."
    doc = kb.register_upload(engine, blob, doc_type="manual", title="X-ray field notes", product_id="m1",
                             file_name="notes.md", data=body, uploaded_by="u-lead")
    assert doc["status"] == "pending"
    monkeypatch.setattr(deps, "get_engine", lambda: engine)
    run_jobs(engine)
    assert one(engine, "SELECT status FROM app.jobs WHERE type = 'ingest_run'") == "done"
    # cut by the pipeline: section 1 of the document, passage 0
    assert one(engine, "SELECT string_agg(chunk_id, ',') FROM kb.chunks WHERE doc_id = :d", d=doc["doc_id"]) \
        == f"{doc['doc_id']}:1:0"
    found = search(engine, RlsContext.system(), "Exposure error E02 high voltage cable", embedder, top_k=3)
    assert doc["doc_id"] in [hit.doc_id for hit in found]
    from app.modules.retrieval import router as retrieval_router
    monkeypatch.setattr(retrieval_router, "get_engine", lambda: engine)
    listed = client.get(f"{API}/kb/documents", headers=hdr("lead")).json()["items"]
    assert [d["doc_id"] for d in listed] == [doc["doc_id"]]
    ingest_run.handle(_job(doc))  # a repeat adds nothing
    assert one(engine, "SELECT count(*) FROM kb.chunks") == 1


def _job(doc: dict) -> dict:
    return {**doc, "acl_role": "engineer", "blob_path": f"kb/uploads/{doc['doc_id']}/notes.md",
            "file_name": "notes.md", "content_hash": "x"}


@needs_pipeline
def test_a_bad_upload_fails_its_job_with_the_reason(api, monkeypatch, tmp_path):  # noqa: F811
    _client, engine, _hdr = api
    monkeypatch.setenv("LOCAL_BLOB_DIR", str(tmp_path))
    monkeypatch.setattr(get_settings(), "database_url_ingest", engine.url.render_as_string(hide_password=False))
    blob = registry.get_adapter("blobstore")
    doc = kb.register_upload(engine, blob, doc_type="sop", title="Empty", product_id="m1",
                             file_name="empty.txt", data=b"   \n  ", uploaded_by="u-lead")
    with pytest.raises(kb_ingest.IngestError, match="no text"):
        kb_ingest.ingest(get_settings().database_url_ingest, blob, "fake",
                         {**doc, "acl_role": "engineer", "blob_path": f"kb/uploads/{doc['doc_id']}/empty.txt",
                          "file_name": "empty.txt"})
    assert one(engine, "SELECT count(*) FROM kb.documents WHERE doc_id = :d", d=doc["doc_id"]) == 0


def _load_upload(engine, monkeypatch, tmp_path, **fields):
    """Upload through the service and run the job queue, the way the upload page does it."""
    monkeypatch.setenv("LOCAL_BLOB_DIR", str(tmp_path))
    monkeypatch.setattr(get_settings(), "database_url_ingest", engine.url.render_as_string(hide_password=False))
    monkeypatch.setattr(deps, "get_engine", lambda: engine)
    doc = kb.register_upload(engine, registry.get_adapter("blobstore"), uploaded_by="u-lead", **fields)
    run_jobs(engine)
    return doc


@needs_pipeline
def test_a_pdf_upload_with_certificates_opens_only_to_certified_engineers(api, monkeypatch, tmp_path):  # noqa: F811
    _client, engine, _hdr = api
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.certifications (cert_code, name) VALUES ('C-HV', 'High voltage')"))
    pdf = make_pdf(["High voltage service", "Discharge the capacitor bank for 5 minutes before opening the tank."])
    doc = _load_upload(engine, monkeypatch, tmp_path, doc_type="bulletin", title="HV bulletin", product_id="m1",
                       file_name="hv.pdf", data=pdf, acl_role="restricted", required_certs=["C-HV"])
    assert one(engine, "SELECT required_certs FROM kb.documents WHERE doc_id = :d", d=doc["doc_id"]) == "C-HV"
    assert one(engine, "SELECT count(*) FROM kb.chunks WHERE doc_id = :d AND chunk_text LIKE '%capacitor bank%'",
               d=doc["doc_id"]) >= 1

    embedder = registry.get_adapter("embedder")
    engineer = RlsContext(role="engineer", user_id="u-e1", engineer_id="e-1")

    def found(ctx):
        hits = search(engine, ctx, "discharge the capacitor bank before opening the tank", embedder, top_k=5)
        return doc["doc_id"] in [hit.doc_id for hit in hits]

    assert found(RlsContext(role="lead"))
    assert not found(engineer)
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.engineer_certifications (engineer_id, cert_code, expires_on) "
                       "VALUES ('e-1', 'C-HV', DATE '2099-01-01')"))
    assert found(engineer)


@needs_pipeline
def test_a_broken_pdf_shows_its_step_and_can_be_retried(api, monkeypatch, tmp_path):  # noqa: F811
    client, engine, hdr = api
    from app.modules.kb_admin import router as kb_router
    monkeypatch.setattr(kb_router, "get_engine", lambda: engine)
    broken = b"%PDF-1.4\nthis is not really a pdf\n%%EOF\n"
    _load_upload(engine, monkeypatch, tmp_path, doc_type="manual", title="Broken", product_id="m1",
                 file_name="broken.pdf", data=broken)
    run, = client.get(f"{API}/kb/ingestion-runs", headers=hdr("lead")).json()["items"]
    assert run["status"] == "failed" and run["result"] == "failed"
    assert run["failed_step"] == "parse" and run["reason"] and run["can_retry"]
    assert run["file_name"] == "broken.pdf" and run["title"] == "Broken"

    again = client.post(f"{API}/kb/ingestion-runs/{run['run_id']}/retry", headers=hdr("lead"))
    assert again.status_code == 202 and again.json()["status"] == "pending"
    assert client.post(f"{API}/kb/ingestion-runs/{again.json()['run_id']}/retry",
                       headers=hdr("lead")).status_code == 409  # not failed (yet)
    assert client.post(f"{API}/kb/ingestion-runs/nope/retry", headers=hdr("lead")).status_code == 404
    assert client.post(f"{API}/kb/ingestion-runs/{run['run_id']}/retry", headers=hdr("engineer")).status_code == 403


@needs_pipeline
def test_a_good_upload_reports_its_passages(api, monkeypatch, tmp_path):  # noqa: F811
    client, engine, hdr = api
    from app.modules.kb_admin import router as kb_router
    monkeypatch.setattr(kb_router, "get_engine", lambda: engine)
    _load_upload(engine, monkeypatch, tmp_path, doc_type="sop", title="Belt", product_id="m1",
                 file_name="belt.md", data=b"# Belt\nCheck the belt tension.\n# Rollers\nClean the rollers.")
    run, = client.get(f"{API}/kb/ingestion-runs", headers=hdr("lead")).json()["items"]
    assert run["status"] == "done" and run["result"] == "loaded" and not run["can_retry"]
    assert run["counts"]["chunks"] == 2 and run["failed_step"] is None


def test_certificates_need_a_restricted_document(api, monkeypatch, tmp_path):  # noqa: F811
    _client, engine, _hdr = api
    monkeypatch.setenv("LOCAL_BLOB_DIR", str(tmp_path))
    blob = registry.get_adapter("blobstore")
    with pytest.raises(kb.UploadError, match="restricted"):
        kb.register_upload(engine, blob, doc_type="sop", title="t", product_id="m1", file_name="a.md",
                           data=b"# a\nb", required_certs=["C-HV"])
    with pytest.raises(kb.UploadError, match="letters, digits"):
        kb.register_upload(engine, blob, doc_type="sop", title="t", product_id="m1", file_name="a.md",
                           data=b"# a\nb", acl_role="restricted", required_certs=["bad code;drop"])


@needs_pipeline
def test_a_replaced_document_keeps_its_id_and_shows_only_the_new_text(api, monkeypatch, tmp_path):  # noqa: F811
    _client, engine, _hdr = api
    first = _load_upload(engine, monkeypatch, tmp_path, doc_type="sop", title="Belt", product_id="m1",
                         file_name="belt.md", data=b"# Belt\nTighten the old belt to 40 N.")
    second = _load_upload(engine, monkeypatch, tmp_path, doc_type="sop", title="Belt", product_id="m1",
                          file_name="belt.md", data=b"# Belt\nTighten the new belt to 55 N.",
                          replaces_doc_id=first["doc_id"])
    assert second["doc_id"] == first["doc_id"] and second["version"] == "2"
    texts = [r[0] for r in _rows(engine, "SELECT chunk_text FROM kb.chunks WHERE doc_id = :d", d=first["doc_id"])]
    assert len(texts) == 1 and "55 N" in texts[0] and "40 N" not in texts[0]
    assert one(engine, "SELECT version FROM kb.documents WHERE doc_id = :d", d=first["doc_id"]) == "2"
    with pytest.raises(kb.UploadError, match="no document"):
        kb.register_upload(engine, registry.get_adapter("blobstore"), doc_type="sop", title="x", product_id="m1",
                           file_name="b.md", data=b"# a\nb", replaces_doc_id="missing")


@needs_pipeline
def test_the_lead_removes_and_restores_a_document(api, monkeypatch, tmp_path):  # noqa: F811
    client, engine, hdr = api
    from app.modules.kb_admin import router as kb_router
    monkeypatch.setattr(kb_router, "get_engine", lambda: engine)
    doc = _load_upload(engine, monkeypatch, tmp_path, doc_type="manual", title="Gantry", product_id="m1",
                       file_name="gantry.md", data=b"# Gantry\nLubricate the gantry rail every 500 hours.")
    embedder = registry.get_adapter("embedder")

    def found():
        hits = search(engine, RlsContext.system(), "lubricate the gantry rail", embedder, top_k=5)
        return doc["doc_id"] in [h.doc_id for h in hits]

    assert found()
    assert client.delete(f"{API}/kb/documents/{doc['doc_id']}", headers=hdr("engineer")).status_code == 403
    gone = client.delete(f"{API}/kb/documents/{doc['doc_id']}", headers=hdr("lead"))
    assert gone.status_code == 200 and gone.json()["status"] == "removed"
    assert not found()
    assert client.delete(f"{API}/kb/documents/{doc['doc_id']}", headers=hdr("lead")).status_code == 409
    back = client.post(f"{API}/kb/documents/{doc['doc_id']}/restore", headers=hdr("lead"))
    assert back.status_code == 200 and back.json()["status"] == "active"
    assert found()
    assert client.delete(f"{API}/kb/documents/missing", headers=hdr("lead")).status_code == 404


def _rows(engine, sql, **params):
    with engine.connect() as conn:
        return conn.execute(text(sql), params).all()
