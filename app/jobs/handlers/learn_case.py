"""Job handler for learn_case (M3 builds it). Phase 0 stub: logs and returns."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    log.info("learn_case stub handled %s", payload)
