"""Job handler for ingest_run: ingests an uploaded document into kb.documents and kb.chunks. Phase 0 stub: logs and returns."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    log.info("ingest_run stub handled %s", payload)
