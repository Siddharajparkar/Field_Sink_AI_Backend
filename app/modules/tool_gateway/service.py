"""Single policy-enforced entry point for agent-initiated writes.

The gateway validates input, applies an explicit role policy, checks idempotency,

records a before/after audit entry, and only then returns the operation result.

The current ledger/audit adapters may be in-memory when DATABASE_URL is absent;

that mode is for local development and tests, not durable production guarantees.

"""

from __future__ import annotations

import json
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from jsonschema import Draft202012Validator

from app.core import idempotency
from app.core.audit import AuditEntry
from app.core.deps import get_audit_writer, get_config_service, get_engine
from app.core.settings import get_settings
from app.db.rls import RlsContext
from app.modules.mock_sms.work_order_controls import (
    InMemoryWriteLedger,
    WorkOrderConflict,
    enforce_cost_threshold,
)


class ToolGatewayError(ValueError):
    """Base error for a rejected gateway request."""


class ToolAuthorizationError(ToolGatewayError):
    """The acting role is not allowed to execute this write."""


class ToolValidationError(ToolGatewayError):
    """Tool payload does not match its declared JSON schema."""


@dataclass(frozen=True)
class ToolPolicy:
    schema: dict[str, Any]

    allowed_roles: frozenset[str]

    permission: str


POLICIES: dict[str, ToolPolicy] = {
    "create_ticket": ToolPolicy(
        schema={
            "type": "object",
            "required": ["customer_id", "asset_id", "summary"],
            "properties": {
                "customer_id": {"type": "string", "minLength": 1},
                "asset_id": {"type": "string", "minLength": 1},
                "summary": {"type": "string", "minLength": 1},
            },
            "additionalProperties": False,
        },
        allowed_roles=frozenset({"system", "lead", "admin"}),
        permission="tickets.write",
    ),
    "create_work_order": ToolPolicy(
        schema={
            "type": "object",
            "required": ["ticket_id", "est_cost"],
            "properties": {
                "ticket_id": {"type": "string", "minLength": 1},
                "est_cost": {"type": "number", "minimum": 0},
                "engineer_id": {"type": ["string", "null"]},
                "est_hours": {"type": ["number", "null"], "minimum": 0},
                "approval_ref": {"type": ["string", "null"]},
            },
            "additionalProperties": False,
        },
        allowed_roles=frozenset({"system", "lead", "admin"}),
        permission="work_orders.write",
    ),
    "update_work_order_status": ToolPolicy(
        schema={
            "type": "object",
            "required": ["wo_id", "status"],
            "properties": {
                "wo_id": {"type": "string", "minLength": 1},
                "status": {"type": "string", "minLength": 1},
            },
            "additionalProperties": False,
        },
        allowed_roles=frozenset({"system", "lead", "admin", "engineer"}),
        permission="work_orders.update_status",
    ),
}

class PgWriteLedger:
    """The same promise as the in-memory ledger, kept in app.idempotency_keys."""

    def __init__(self, engine):
        self.engine = engine

    def execute(self, key: str, payload: dict[str, Any], operation: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        stored_key, digest = f"tool:{key}", InMemoryWriteLedger.request_hash(payload)
        try:
            stored = idempotency.reserve(self.engine, stored_key, digest)
        except idempotency.KeyReused as exc:
            raise WorkOrderConflict(str(exc)) from exc
        if stored:
            return stored[1]
        try:
            result = operation()
        except BaseException:
            idempotency.release(self.engine, stored_key)
            raise
        saved = json.loads(json.dumps(result, default=str))
        idempotency.finish(self.engine, stored_key, 200, saved)
        return result


# Process-local ledger: used when there is no database (tests).

_gateway_ledger = InMemoryWriteLedger()


def validate_payload(tool_name: str, payload: dict[str, Any]) -> None:
    """Validate a write payload against its registered JSON schema."""

    policy = POLICIES.get(tool_name)

    if policy is None:
        raise ToolGatewayError(f"Unknown write tool: {tool_name}")

    errors = sorted(
        Draft202012Validator(policy.schema).iter_errors(payload),
        key=lambda error: list(error.path),
    )

    if errors:
        details = "; ".join(error.message for error in errors)

        raise ToolValidationError(f"Invalid {tool_name} payload: {details}")


def execute_write(
    tool_name: str,
    payload: dict[str, Any],
    *,
    actor: RlsContext,
    idempotency_key: str,
    operation: Callable[[], dict[str, Any]],
    snapshot: Callable[[], dict[str, Any] | None] | None = None,
    inverse_op: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute a write after schema, role, policy and idempotency checks."""

    if not isinstance(payload, dict):
        raise ToolValidationError("Write payload must be a dictionary")

    if not isinstance(idempotency_key, str) or not idempotency_key.strip():
        raise ToolValidationError("A non-empty idempotency key is required")

    validate_payload(tool_name, payload)

    policy = POLICIES[tool_name]

    if actor.role not in policy.allowed_roles:
        raise ToolAuthorizationError(
            f"Role '{actor.role}' is not allowed to execute {tool_name} ({policy.permission})"
        )

    if tool_name == "create_work_order":
        threshold = get_config_service().get("approval.cost_threshold")

        enforce_cost_threshold(
            payload["est_cost"],
            threshold,
            payload.get("approval_ref"),
        )

    before = deepcopy(snapshot()) if snapshot else None

    ledger_payload = {
        "actor": actor.user_id or actor.role,
        "tool": tool_name,
        "payload": payload,
    }

    def run_and_audit() -> dict[str, Any]:

        result = operation()

        if not isinstance(result, dict):
            raise TypeError("Gateway write operation must return a dictionary")

        after = deepcopy(result)

        get_audit_writer().write(
            AuditEntry(
                actor=actor.user_id or actor.role,
                action=f"tool_gateway.{tool_name}",
                entity=str(result.get("ticket_id") or result.get("wo_id") or "unknown"),
                before=before,
                after=after,
                inverse_op=deepcopy(inverse_op),
            )
        )

        return result

    ledger = PgWriteLedger(get_engine()) if get_settings().database_url else _gateway_ledger
    return ledger.execute(
        idempotency_key,
        ledger_payload,
        run_and_audit,
    )


def reset_gateway_state() -> None:
    """Reset process-local idempotency state; intended for tests only."""

    global _gateway_ledger

    _gateway_ledger = InMemoryWriteLedger()
