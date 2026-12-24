"""Job handler for analyse_upload: reads one stored photo and saves what it shows. Without a database it only logs."""
import logging

from app.core.deps import get_config_service, get_engine
from app.modules.images import analysis
from app.providers import registry

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    engine = get_engine()
    if engine is None:
        log.info("analyse_upload: no database, nothing to do for %s", payload)
        return
    result = analysis.analyse(engine, get_config_service(), registry.get_adapter("llm"), payload["upload_id"])
    log.info("analyse_upload %s: %s", payload["upload_id"], result)
