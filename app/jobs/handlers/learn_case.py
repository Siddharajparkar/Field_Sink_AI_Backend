"""Job handler for learn_case (task 560, M1). The logic is in app/modules/learning/service.py."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    from app.core.deps import get_config_service, get_engine
    from app.modules.learning.service import learn_from_work_order
    from app.providers import registry

    engine, config = get_engine(), get_config_service()
    if engine is None or not config.get("flags.learning_enabled"):
        log.info("learn_case %s not run: no database or flags.learning_enabled is off", payload.get("wo_id"))
        return
    result = learn_from_work_order(engine, payload["wo_id"], registry.get_adapter("embedder"),
                                   float(config.get("learning.duplicate_similarity_threshold")))
    if result.outcome == "candidate":
        from app.core.settings import get_settings
        from app.modules.learning import gates

        gates.run(engine, result.case_id, registry.get_adapter("guard"), registry.get_adapter("embedder"),
                  get_settings().database_url_ingest)
    log.info("learn_case %s: %s %s %s", payload["wo_id"], result.outcome, result.case_id or "", result.reason)
