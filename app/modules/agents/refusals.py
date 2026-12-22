"""A message stopped by the safety check is recorded and the service lead is told (N-safety)."""
import logging

from app.core.audit import AuditEntry
from app.core.deps import get_audit_writer
from app.modules.notifications import service as notifications

log = logging.getLogger(__name__)


def is_outage(reasons: list[str]) -> bool:
    """The safety service could not be asked (busy or down): the message was not judged, so it is no attack."""
    return any(r.startswith("guard unavailable") for r in reasons)


def tell_lead(user_id: str, where: str, message: str, reasons: list[str]) -> None:
    """Never lets a failed notice change the refusal itself."""
    why = ", ".join(reasons) or "content safety"
    try:
        get_audit_writer().write(AuditEntry(actor=user_id, action="safety.refused", entity=where, before=None,
                                            after={"reasons": reasons, "message": message[:300]}, inverse_op=None))
        notifications.get_service().notify_role("lead", "escalation",
                                                f"A request in {where} was refused ({why}): {message[:120]}")
    except Exception:
        log.exception("could not record a refused request")
