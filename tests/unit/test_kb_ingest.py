"""The upload loader runs the ingestion pipeline's `add` command. Here the command is faked."""
import subprocess
from pathlib import Path

import pytest

from app.modules.kb_admin import ingest as kb_ingest


class Blob:
    def get(self, path):
        return b"# Cooling\nCheck the fan."


JOB = {"doc_id": "sop-abc", "doc_type": "sop", "title": "Cooling", "product_id": "x100", "acl_role": "restricted",
       "version": "2", "blob_path": "kb/uploads/sop-abc/c.md", "file_name": "c.md", "required_certs": ["C-HV", "C-RAD"]}


@pytest.fixture
def found(monkeypatch, tmp_path):
    monkeypatch.setattr(kb_ingest, "ingestion_folder", lambda: tmp_path)
    monkeypatch.setattr(kb_ingest.shutil, "which", lambda name: "uv")


def test_the_command_carries_the_document_details(found):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"], seen["env"] = cmd, kwargs["env"]
        seen["file"] = Path(cmd[6]).read_bytes()  # the file exists while the command runs
        return subprocess.CompletedProcess(cmd, 0, "loaded 1, skipped 0, failed 0; chunks written 3, removed 0", "")

    written = kb_ingest.ingest("postgresql+psycopg://u:p@localhost/db", Blob(), "fake", JOB, run=fake_run)
    assert written == 3
    assert seen["cmd"][1:6] == ["run", "--frozen", "--no-dev", "fieldserve-ingest", "add"]
    assert seen["cmd"][7:] == ["--id", "sop-abc", "--type", "sop", "--title", "Cooling", "--product", "x100",
                              "--access", "restricted", "--doc-version", "2", "--certs", "C-HV;C-RAD"]
    assert seen["file"] == b"# Cooling\nCheck the fan."
    assert seen["env"]["DATABASE_URL_INGEST"] == "postgresql://u:p@localhost/db"
    assert seen["env"]["EMBEDDER"] == "fake"


def test_a_real_embedder_is_passed_as_azure(found):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["env"] = kwargs["env"]
        return subprocess.CompletedProcess(cmd, 0, "chunks written 0", "")

    kb_ingest.ingest("postgresql://x", Blob(), "azure", JOB, run=fake_run)
    assert seen["env"]["EMBEDDER"] == "azure"


def test_a_failure_gives_the_tools_reason(found):
    def fake_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 1, "loaded 0", "error: sop-abc (parse): no text found in the file\n")

    with pytest.raises(kb_ingest.IngestError, match=r"sop-abc \(parse\): no text found"):
        kb_ingest.ingest("postgresql://x", Blob(), "fake", JOB, run=fake_run)


def test_missing_pipeline_or_uv_is_said_clearly(monkeypatch, tmp_path):
    monkeypatch.setattr(kb_ingest, "ingestion_folder", lambda: None)
    with pytest.raises(kb_ingest.IngestError, match="ingestion repository was not found"):
        kb_ingest.ingest("postgresql://x", Blob(), "fake", JOB)
    monkeypatch.setattr(kb_ingest, "ingestion_folder", lambda: tmp_path)
    monkeypatch.setattr(kb_ingest.shutil, "which", lambda name: None)
    with pytest.raises(kb_ingest.IngestError, match="'uv'"):
        kb_ingest.ingest("postgresql://x", Blob(), "fake", JOB)


def test_the_folder_next_to_the_backend_is_found():
    folder = kb_ingest.ingestion_folder()
    if folder is None:
        pytest.skip("no ingestion repository next to the backend on this computer")
    assert (folder / "ingest" / "pipeline.py").is_file()
