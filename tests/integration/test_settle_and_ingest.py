"""What the background jobs change in the database: settling a closed job, ingesting an uploaded document, and the
lead's screens that read the result. Real PostgreSQL, called through the API."""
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
from tests.integration.test_ticket_api import API, api  # noqa: F401  (the fixture)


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


def test_an_uploaded_document_is_ingested_listed_and_found(api, monkeypatch, tmp_path):  # noqa: F811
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
    assert one(engine, "SELECT count(*) FROM kb.chunks WHERE doc_id = :d", d=doc["doc_id"]) == 1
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


def test_long_text_is_cut_at_sentences_with_the_heading_kept():
    body = "# Cooling\n" + "The fan must turn freely. " * 120
    pieces = kb_ingest.sections(body)
    assert len(pieces) > 2
    assert all(text_.startswith("Cooling\n") and len(text_) <= kb_ingest.MAX_CHARS + 20 for _, text_ in pieces)
