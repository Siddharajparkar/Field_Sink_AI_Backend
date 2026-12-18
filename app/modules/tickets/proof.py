"""What must be proven before a job can be finished (tasks 645, 646)."""
from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.modules.tickets import service as tk

_JOB = text(
    "SELECT w.ticket_id, w.engineer_id, a.serial_no, a.qr_code, a.asset_id, "
    "(SELECT max(v.started_at) FROM app.visits v WHERE v.wo_id = w.wo_id) AS started "
    "FROM svc.work_orders w JOIN svc.tickets t USING (ticket_id) LEFT JOIN svc.assets a USING (asset_id) "
    "WHERE w.wo_id = :w")


def _job(engine: Engine, wo_id: str, engineer_id: str):
    with rls_transaction(engine, RlsContext.system()) as conn:
        job = conn.execute(_JOB, {"w": wo_id}).first()
    if job is None:
        raise tk.NotFound(f"Work order not found: {wo_id}")
    if job.engineer_id != engineer_id:
        raise PermissionError("This work order is not yours")
    return job


def verify_asset(engine: Engine, wo_id: str, engineer_id: str, code: str) -> None:
    """The scanned or typed code must be this machine's serial number or QR code."""
    job = _job(engine, wo_id, engineer_id)
    known = {str(v).strip().lower() for v in (job.serial_no, job.qr_code, job.asset_id) if v}
    if code.strip().lower() not in known:
        tk.add_event(engine, job.ticket_id, "proof.flag",
                     {"note": "the asset code entered does not match the machine of this ticket"})
        raise tk.Conflict("That code does not match the machine on this ticket")
    tk.add_event(engine, job.ticket_id, "asset.verified", {"wo_id": wo_id})


def missing(engine: Engine, wo_id: str, engineer_id: str) -> str | None:
    """Why the job cannot be finished yet, else None."""
    job = _job(engine, wo_id, engineer_id)
    config = get_config_service()
    with rls_transaction(engine, RlsContext.system()) as conn:
        photo = conn.execute(text(
            "SELECT 1 FROM app.uploads WHERE ticket_id = :t AND kind = 'after' "
            "AND (CAST(:s AS timestamptz) IS NULL OR created_at >= :s) LIMIT 1"),
            {"t": job.ticket_id, "s": job.started}).first()
        checked = conn.execute(text(
            "SELECT 1 FROM svc.ticket_events WHERE ticket_id = :t AND type = 'asset.verified' "
            "AND payload->>'wo_id' = :w LIMIT 1"), {"t": job.ticket_id, "w": wo_id}).first()
    if config.get("proof.after_photo_required") and not photo:
        return "Take an after photo of the repair first"
    if config.get("proof.asset_check_required") and job.asset_id and not checked:
        return "Scan or type the serial number or QR code of the machine first"
    return None
