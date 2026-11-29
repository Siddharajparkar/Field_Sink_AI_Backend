"""Job handler for reflect_failure (M3 builds it). Phase 0 stub: logs and returns."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    log.info("reflect_failure stub handled %s", payload)
