"""Job handler for ingest_run: an uploaded file becomes kb.documents and kb.chunks (modules/kb_admin/ingest.py).

A failure raises, so the job is marked failed (with retries by the job runner) and the lead sees it, instead of a
job that says "done" while nothing was loaded."""
import logging

from app.core.settings import get_settings
from app.providers import registry

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    from app.modules.kb_admin.ingest import ingest

    url = get_settings().database_url_ingest
    if not url:
        log.warning("ingest_run %s not run: DATABASE_URL_INGEST is not set", payload.get("doc_id"))
        return
    if not payload.get("blob_path"):
        log.warning("ingest_run %s not run: the job has no file", payload.get("doc_id"))
        return
    embedder = registry.selected().get("embedder", "fake")
    count = ingest(url, registry.get_adapter("blobstore"), embedder, payload)
    log.info("ingest_run %s: %s passage(s)", payload["doc_id"], count)
    if count:  # the document changed: cases learned from the old text must be checked again
        from app.core.deps import get_engine
        from app.modules.kb_admin.service import refresh_stale_cases

        engine = get_engine()
        if engine is not None:
            stale = refresh_stale_cases(engine, url)
            if stale:
                log.info("ingest_run %s: %s learned case(s) marked stale", payload["doc_id"], len(stale))
