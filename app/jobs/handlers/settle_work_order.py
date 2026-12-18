"""Job handler for settle_work_order: the Finish-and-Settle graph for a closed job (modules/tickets/settle.py)."""
import logging

from app.core.deps import get_engine

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    from app.modules.tickets.settle import settle

    engine = get_engine()
    if engine is None:
        log.info("settle_work_order: no database, nothing to settle for %s", payload)
        return
    log.info("settle_work_order %s: %s", payload["wo_id"], settle(engine, payload["wo_id"]))
