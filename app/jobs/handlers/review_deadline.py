"""Job handler for review_deadline. Phase 0 stub: logs and returns."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    log.info("review_deadline stub handled %s", payload)
