"""Job handler for settle_work_order (M3 builds it). Phase 0 stub: logs and returns."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    log.info("settle_work_order stub handled %s", payload)
