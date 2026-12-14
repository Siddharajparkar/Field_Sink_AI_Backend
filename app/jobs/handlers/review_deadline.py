"""Job handler for review_deadline: closes the work order when the customer has not reviewed in 48 h, flagged 'no review' (task 332). Phase 0 stub: logs and returns."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    log.info("review_deadline stub handled %s", payload)
