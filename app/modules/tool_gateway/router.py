"""Tool Gateway module routes: audit log and undo. Phase 0: one fixed audit entry."""
from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.core.contract import guard
from app.core.deps import get_engine
from app.core.fixtures import NOW, cursor_param, limit_param, paginate

router = APIRouter(tags=["lead"])


def _entry(id: str = "au-1") -> dict:
    return {"audit_id": id, "actor": "u-lead", "action": "approval.decide", "before": None,
            "after": {"status": "approved"}, "undoable": True, "at": NOW}


@router.get("/audit", operation_id="listAudit", dependencies=guard("listAudit"))
def list_audit(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    if engine := get_engine():
        with engine.connect() as conn:  # newest first; undoing from here is not built yet
            rows = conn.execute(text("SELECT * FROM app.audit_log ORDER BY at DESC, audit_id LIMIT 500")).all()
        return paginate([{"audit_id": str(r.audit_id), "actor": r.actor, "action": r.action,
                          "before": r.before if isinstance(r.before, dict) else None,
                          "after": r.after if isinstance(r.after, dict) else None, "undoable": False,
                          "at": r.at.astimezone(UTC).isoformat().replace("+00:00", "Z")} for r in rows],
                        limit, cursor)
    return paginate([_entry()], limit, cursor)


@router.post("/audit/{id}/undo", operation_id="undoAudit", dependencies=guard("undoAudit"))
def undo_audit(id: str):
    if get_engine() is not None:
        raise HTTPException(409, "Undo is not available yet")  # better than saying it was undone
    return {**_entry(id), "undoable": False}
