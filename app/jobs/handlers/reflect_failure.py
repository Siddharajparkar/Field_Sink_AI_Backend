"""Job handler for reflect_failure (task 624, M1). The logic is in app/modules/feedback/service.py."""
import logging

log = logging.getLogger(__name__)


def handle(payload: dict) -> None:
    from app.core.deps import get_config_service, get_engine
    from app.modules.feedback.service import reflect_failure
    from app.providers import registry

    engine, config = get_engine(), get_config_service()
    if engine is None or not config.get("flags.learning_enabled"):
        log.info("reflect_failure %s not run: no database or flags.learning_enabled is off", payload.get("ticket_id"))
        return
    made = reflect_failure(engine, payload["ticket_id"], payload.get("reason"), registry.get_adapter("llm"))
    from app.modules.learning import gates

    for lesson in made:  # the safety check, then the lead decides (K6)
        where = gates.run_lesson(engine, lesson["lesson_id"], registry.get_adapter("guard"))
        log.info("reflect_failure %s: lesson %s is %s", payload["ticket_id"], lesson["lesson_id"], where)
