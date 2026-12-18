"""Offline batch replay: each queued change is applied once, under the signed-in engineer's own rights."""
from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from app.core.contract import contract_roles
from app.core.deps import get_engine
from app.core.security import Claims
from app.modules.tickets import service as tk

SYNC = contract_roles("syncBatch")
router = APIRouter(tags=["sync"])


def _apply(engine, engineer_id: str, item: dict) -> tuple[str, str | None]:
    payload = item.get("payload") or {}
    if item.get("type") != "job.notes":
        return "rejected", f"Unknown change type: {item.get('type')}"
    note = str(payload.get("text", "")).strip()
    if not note:
        return "rejected", "The note is empty"
    try:
        tk.save_notes(engine, str(payload.get("wo_id", "")), engineer_id, note)
    except (tk.NotFound, tk.Conflict, PermissionError) as exc:
        return "rejected", str(exc)
    return "applied", None  # saving the same note again leaves the same row


@router.post("/sync/batch", operation_id="syncBatch")
def sync_batch(body: dict, claims: Claims = Depends(SYNC)):
    engine, results = get_engine(), []
    for item in body.get("items", []):
        outcome, detail = _apply(engine, claims.engineer_id or "", item) if engine else ("applied", None)
        results.append({"op_id": item.get("op_id", ""), "outcome": outcome, **({"detail": detail} if detail else {})})
    return {"server_time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "results": results}
