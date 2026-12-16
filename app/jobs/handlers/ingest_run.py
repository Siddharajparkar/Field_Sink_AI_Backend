"""Job handler for ingest_run: an uploaded document becomes kb.documents and kb.chunks (modules/kb_admin/ingest.py)."""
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
    count = ingest(url, registry.get_adapter("blobstore"), registry.get_adapter("embedder"), payload)
    log.info("ingest_run %s: %s passage(s)", payload["doc_id"], count)
