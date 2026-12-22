"""The Tool Gateway as a person uses it: what tools exist, and running one.

Every run goes through `execute_write`, the same gate the agents use (schema, role, cost limit, repeat key, audit).
On top of it, for people: an engineer may only change their own work order, a status must be one the system knows,
and an approval reference must be a real approval of that ticket.
"""
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from app.core.audit import AuditEntry
from app.core.deps import get_audit_writer, get_config_service
from app.core.security import Claims
from app.db.rls import RlsContext, rls_transaction
from app.jobs.runner import enqueue
from app.modules.tickets import service as tk
from app.modules.tool_gateway.service import (
    POLICIES,
    ToolAuthorizationError,
    execute_write,
    validate_payload,
)

WORK_ORDER_STATUSES = ("open", "assigned", "scheduled", "in_progress", "awaiting_review", "closed", "cancelled")
DESCRIPTIONS = {
    "create_ticket": "Open a new ticket for a customer's equipment.",
    "create_work_order": "Raise the work order of a triaged ticket. At or above the cost limit it needs an approval.",
    "update_work_order_status": "Move a work order to another status. An engineer only for their own job.",
}


class Invalid(ValueError):
    pass


def context(claims: Claims, available: bool) -> dict:
    tools = []
    for name, policy in POLICIES.items():
        schema = dict(policy.schema)
        if name == "update_work_order_status":
            schema["properties"] = {**schema["properties"], "status": {"type": "string", "enum": [*WORK_ORDER_STATUSES]}}
        tools.append({"name": name, "description": DESCRIPTIONS.get(name, name), "input_schema": schema,
                      "allowed_roles": sorted(policy.allowed_roles - {"system", "admin"}),
                      "permission": policy.permission, "mcp_server": "sms", "available": available,
                      "allowed": claims.role in policy.allowed_roles})
    return {"role": claims.role, "tools": tools}


def _check(engine: Engine, claims: Claims, tool: str, payload: dict) -> None:
    validate_payload(tool, payload)
    if claims.role not in POLICIES[tool].allowed_roles:
        raise ToolAuthorizationError(f"Role '{claims.role}' is not allowed to execute {tool}")
    with rls_transaction(engine, RlsContext.system()) as conn:
        if tool == "update_work_order_status":
            if payload["status"] not in WORK_ORDER_STATUSES:
                raise Invalid(f"status must be one of: {', '.join(WORK_ORDER_STATUSES)}")
            owner = conn.execute(text("SELECT engineer_id, status FROM svc.work_orders WHERE wo_id = :w"),
                                 {"w": payload["wo_id"]}).first()
            if owner is None:
                raise tk.NotFound(f"Work order not found: {payload['wo_id']}")
            if claims.role == "engineer" and owner.engineer_id != claims.engineer_id:
                raise ToolAuthorizationError("This work order is assigned to another engineer")
            if owner.status == "draft" and payload["status"] != "cancelled":
                raise tk.Conflict("This work order is waiting for cost approval; it can only be cancelled")
        if tool == "create_work_order" and payload.get("approval_ref") and not conn.execute(
                text("SELECT 1 FROM app.approvals WHERE approval_id = :a AND ticket_id = :t AND status = 'approved'"),
                {"a": payload["approval_ref"], "t": payload["ticket_id"]}).first():
            raise Invalid("approval_ref is not an approved approval of this ticket")


def _operation(engine: Engine, tool: str, payload: dict):
    def create_ticket() -> dict:
        try:
            made = tk.create_ticket(engine, payload["customer_id"], payload["asset_id"], payload["summary"])
        except IntegrityError as exc:
            raise Invalid("Unknown customer_id or asset_id") from exc
        except tk.OpenLimit as exc:
            raise Invalid(str(exc)) from exc
        enqueue(engine, "triage_ticket", {"ticket_id": made["ticket_id"]})  # a ticket nobody triages is never seen
        return {k: made[k] for k in ("ticket_id", "customer_id", "asset_id", "status", "priority")}

    def create_work_order() -> dict:
        tk.get_ticket(engine, RlsContext.system(), payload["ticket_id"])
        done = tk.route_by_cost(engine, payload["ticket_id"], payload["est_cost"], payload.get("est_hours"),
                                float("inf"), get_config_service().get("approval.timer_minutes_by_priority"))
        return {"wo_id": done["wo_id"], "status": done["status"], "ticket_id": payload["ticket_id"]}

    def update_status() -> dict:
        with rls_transaction(engine, RlsContext.system()) as conn:
            conn.execute(text("UPDATE svc.work_orders SET status = :s WHERE wo_id = :w"),
                         {"s": payload["status"], "w": payload["wo_id"]})
        return {"wo_id": payload["wo_id"], "status": payload["status"]}

    return {"create_ticket": create_ticket, "create_work_order": create_work_order,
            "update_work_order_status": update_status}[tool]


def _snapshot(engine: Engine, tool: str, payload: dict):
    def work_order() -> dict | None:
        with rls_transaction(engine, RlsContext.system()) as conn:
            row = conn.execute(text("SELECT wo_id, status FROM svc.work_orders WHERE wo_id = :w"),
                               {"w": payload["wo_id"]}).first()
        return dict(row._mapping) if row else None

    return work_order if tool == "update_work_order_status" else None


def execute(engine: Engine, claims: Claims, tool: str, payload: dict, key: str) -> dict:
    """Raises on refusal (and records the refusal); otherwise the result and whether it was a repeat."""
    actor = RlsContext.from_claims(claims)
    try:
        _check(engine, claims, tool, payload)
    except (ValueError, LookupError) as exc:
        get_audit_writer().write(AuditEntry(actor=claims.sub, action=f"tool_gateway.refused.{tool}", entity="-",
                                            before=None, after={"reason": str(exc), "input": payload}, inverse_op=None))
        raise
    with engine.connect() as conn:
        replayed = conn.execute(text("SELECT 1 FROM app.idempotency_keys WHERE key = :k"),
                                {"k": f"tool:{key}"}).first() is not None
    result = execute_write(tool, payload, actor=actor, idempotency_key=key,
                           operation=_operation(engine, tool, payload), snapshot=_snapshot(engine, tool, payload))
    return {"tool": tool, "status": "succeeded", "replayed": replayed, "idempotency_key": key, "result": result}

