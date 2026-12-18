"""Loading knowledge into kb.* (job ingest_run, and fault records at start-up).

An uploaded file is loaded by the ingestion pipeline itself (the repository next to this one), with its
`fieldserve-ingest add` command. So a document is cut, tagged and embedded the same way whether it came from the
corpus folder or from the upload page. This module only fetches the file from storage and runs that command.

Fault records come from our own database tables, not from files, so they keep their own small writer here.
"""
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, text

from app.core.settings import get_settings
from app.providers.vectorstore.interface import VectorDoc
from app.providers.vectorstore.pgvector import PgVectorStore

BACKEND_ROOT = Path(__file__).resolve().parents[3]
TIMEOUT_SECONDS = 900  # a big manual with a real embedding model takes a few minutes


class IngestError(Exception):
    """The upload could not be loaded. The message is safe to show to the lead."""


def ingestion_folder() -> Path | None:
    """The ingestion repository: the INGESTION_DIR setting, or a folder next to the backend that holds it."""
    configured = get_settings().ingestion_dir
    candidates = [Path(configured)] if configured else sorted(p for p in BACKEND_ROOT.parent.iterdir() if p.is_dir())
    for folder in candidates:
        if (folder / "ingest" / "pipeline.py").is_file():
            return folder
    return None


def plain_url(url: str) -> str:
    """The ingestion tool uses psycopg directly, which does not understand 'postgresql+psycopg://'."""
    return re.sub(r"^postgresql\+\w+://", "postgresql://", url)


def add_command(uv: str, file_path: Path, job: dict) -> list[str]:
    return [uv, "run", "--frozen", "--no-dev", "fieldserve-ingest", "add", str(file_path),
            "--id", job["doc_id"], "--type", job["doc_type"], "--title", job["title"],
            "--product", job["product_id"], "--access", job.get("acl_role") or "engineer",
            "--doc-version", str(job.get("version") or "1"),
            "--certs", ";".join(job.get("required_certs") or [])]


def last_error(output: str) -> str:
    """The last 'error:' line the tool printed (it never prints document text in errors)."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    errors = [line for line in lines if line.startswith("error:")]
    picked = errors[-1] if errors else (lines[-1] if lines else "no output")
    return picked.removeprefix("error:").strip()[:300]


def ingest(ingest_url: str, blob, embedder_name: str, job: dict, run=subprocess.run) -> int:
    """Load one uploaded file. Returns how many passages were written (0 when the file did not change)."""
    folder = ingestion_folder()
    uv = shutil.which("uv")
    if folder is None:
        raise IngestError("The ingestion repository was not found next to the backend (or set INGESTION_DIR)")
    if uv is None:
        raise IngestError("The program 'uv' is needed to run the ingestion pipeline and was not found")

    data = blob.get(job["blob_path"])
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    env["DATABASE_URL_INGEST"] = plain_url(ingest_url)
    env["EMBEDDER"] = "fake" if embedder_name == "fake" else "azure"
    # the pipeline keeps its own environment, outside the project folders (same one the start-up uses)
    env["UV_PROJECT_ENVIRONMENT"] = str(Path.home() / ".fieldserve" / "ingestion-venv")

    with tempfile.TemporaryDirectory() as tmp:
        file_path = Path(tmp) / job["file_name"]
        file_path.write_bytes(data)
        done = run(add_command(uv, file_path, job), cwd=folder, env=env, capture_output=True, text=True,
                   timeout=TIMEOUT_SECONDS, check=False)

    if done.returncode != 0:
        raise IngestError(f"Loading failed: {last_error((done.stderr or '') + (done.stdout or ''))}")
    written = re.search(r"chunks written (\d+)", done.stdout or "")
    return int(written.group(1)) if written else 0


def load_fault_records(admin_engine, ingest_url: str, embedder) -> int:
    """The fault and cause tables of the service system as knowledge passages, so the Copilot can cite them.
    One document per fault; a fault already loaded with the same text is left alone. Returns how many were written."""
    with admin_engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT f.fault_id, f.code, f.title, f.model_id, r.root_cause_id, r.description, r.typical_fix "
            "FROM svc.fault_codes f JOIN svc.root_causes r USING (fault_id) ORDER BY f.fault_id, r.root_cause_id")).all()
    faults: dict[str, list] = {}
    for row in rows:
        faults.setdefault(row.fault_id, []).append(row)
    engine, written = create_engine(ingest_url), 0
    try:
        with engine.connect() as conn:
            have = dict(conn.execute(text("SELECT doc_id, content_hash FROM kb.documents")).all())
        for fault_id, causes in faults.items():
            first, doc_id = causes[0], f"fault-{fault_id}"
            title = f"Fault record {first.code} {first.title or ''}".strip()
            bodies = [f"{title}\nCause: {c.description}\nFix: {c.typical_fix or 'not recorded'}" for c in causes]
            digest = hashlib.sha256("\n".join(bodies).encode()).hexdigest()
            if have.get(doc_id) == digest:
                continue
            vectors = embedder.embed(bodies)
            with engine.begin() as conn:
                conn.execute(text(
                    "INSERT INTO kb.documents (doc_id, doc_type, title, product_id, version, content_hash, acl_role, "
                    "status) VALUES (:d, 'manual', :t, :p, '1', :h, 'engineer', 'active') ON CONFLICT (doc_id) "
                    "DO UPDATE SET title = EXCLUDED.title, content_hash = EXCLUDED.content_hash"),
                    {"d": doc_id, "t": title, "p": first.model_id, "h": digest})
            PgVectorStore(engine).upsert([
                VectorDoc(f"{doc_id}:{c.root_cause_id}", vector, {
                    "text": body, "doc_id": doc_id, "section_ref": c.root_cause_id,
                    "content_hash": hashlib.sha256(body.encode()).hexdigest(), "acl_role": "engineer",
                    "product_id": first.model_id})
                for c, body, vector in zip(causes, bodies, vectors, strict=True)])
            written += 1
    finally:
        engine.dispose()
    return written
