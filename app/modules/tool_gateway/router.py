"""Tool Gateway module routes: audit log and undo. Phase 0: one fixed audit entry."""
from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.core.contract import contract_roles, guard
from app.core.deps import get_config_service, get_engine
from app.core.fixtures import NOW, cursor_param, limit_param, paginate
from app.core.security import Claims
from app.modules.tool_gateway import changes

router = APIRouter(tags=["lead"])
UNDO = contract_roles("undoAudit")


def _entry(id: str = "au-1") -> dict:
    return {"audit_id": id, "actor": "u-lead", "action": "approval.decide", "before": None,
            "after": {"status": "approved"}, "undoable": True, "at": NOW}


def _can_undo(row) -> bool:
    """Record changes, and settings that had a value before, can be put back."""
    op = row.inverse_op
    if changes.can_undo(op):
        return True
    return isinstance(op, dict) and op.get("op") == "config.set" and op.get("value") is not None


@router.get("/audit", operation_id="listAudit", dependencies=guard("listAudit"))
def list_audit(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    if engine := get_engine():
        with engine.connect() as conn:  # newest first
            rows = conn.execute(text("SELECT * FROM app.audit_log ORDER BY at DESC, audit_id LIMIT 500")).all()
            undone = {r.entity for r in conn.execute(text("SELECT entity FROM app.audit_log WHERE action = 'undo'"))}
        return paginate([{"audit_id": str(r.audit_id), "actor": r.actor, "action": r.action,
                          "before": r.before if isinstance(r.before, dict) else None,
                          "after": r.after if isinstance(r.after, dict) else None, "undoable": _can_undo(r) and str(r.audit_id) not in undone,
                          "at": r.at.astimezone(UTC).isoformat().replace("+00:00", "Z")} for r in rows],
                        limit, cursor)
    return paginate([_entry()], limit, cursor)


@router.post("/audit/{id}/undo", operation_id="undoAudit", dependencies=guard("undoAudit"))
def undo_audit(id: str, claims: Claims = Depends(UNDO)):
    if engine := get_engine():
        with engine.connect() as conn:
            row = conn.execute(text("SELECT * FROM app.audit_log WHERE CAST(audit_id AS text) = :i"), {"i": id}).first()
        if row is None:
            raise HTTPException(404, f"Unknown audit entry: {id}")
        if not _can_undo(row):  # better than saying it was undone
            raise HTTPException(409, "This change cannot be undone here")
        op = row.inverse_op
        try:
            if changes.can_undo(op):
                changes.undo(engine, row, claims.sub)
            else:
                get_config_service().set(op["key"], op["value"], claims.sub, f"undo of {id}")
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        return {"audit_id": id, "actor": row.actor, "action": row.action, "before": row.before, "after": row.after,
                "undoable": False, "at": row.at.astimezone(UTC).isoformat().replace("+00:00", "Z")}
    return {**_entry(id), "undoable": False}
