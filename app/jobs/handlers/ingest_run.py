"""Job handler for ingest_run. Phase 0 stub: logs and returns."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    log.info("ingest_run stub handled %s", payload)
