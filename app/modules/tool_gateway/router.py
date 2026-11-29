"""Tool Gateway module routes: audit log and undo. Phase 0: one fixed audit entry."""
from fastapi import APIRouter, Depends

from app.core.contract import guard
from app.core.fixtures import NOW, cursor_param, limit_param, paginate

router = APIRouter(tags=["lead"])


def _entry(id: str = "au-1") -> dict:
    return {"audit_id": id, "actor": "u-lead", "action": "approval.decide", "before": None,
            "after": {"status": "approved"}, "undoable": True, "at": NOW}


@router.get("/audit", operation_id="listAudit", dependencies=guard("listAudit"))
def list_audit(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate([_entry()], limit, cursor)


@router.post("/audit/{id}/undo", operation_id="undoAudit", dependencies=guard("undoAudit"))
def undo_audit(id: str):
    return {**_entry(id), "undoable": False}
