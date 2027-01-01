"""Job handler for learning_refresh, once a day. The logic is in app/modules/learning/refresh.py."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    from app.core.deps import get_config_service, get_engine
    from app.modules.learning import refresh

    engine = get_engine()
    if engine is None:
        log.info("learning_refresh: no database, nothing to do")
        return
    result = refresh.run(engine, get_config_service())
    log.info("learning_refresh: %s", result)
