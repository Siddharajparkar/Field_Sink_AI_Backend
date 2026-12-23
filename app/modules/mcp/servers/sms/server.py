"""sms-mcp: the service system as tools. Names and inputs follow contracts/mcp/sms-mcp.json.

With a database every tool reads and writes it, under the rights of whoever the call acts for. Every write goes
through the Tool Gateway (schema, role, policy, idempotency, audit). Without a database (unit tests) the tools
answer from the shared fixtures.
"""
import hashlib
import json

from mcp.server.mcpserver import MCPServer
from sqlalchemy import text

from app.core.deps import get_config_service, get_engine
from app.db.rls import rls_transaction
from app.jobs.runner import enqueue
from app.modules.mcp.acting_as import current
from app.modules.mock_sms import service as sms
from app.modules.tickets import service as tk
from app.modules.tool_gateway.service import execute_write
from app.providers import registry


def _service():
    return registry.get_adapter("service_system")


def _plain(row: dict) -> dict:
    """Database rows hold dates and decimals; a tool answer is JSON without empty fields."""
    plain = str | int | float | bool | list | dict
    return {k: v if isinstance(v, plain) else str(v) for k, v in row.items() if v is not None}


def _write(tool: str, payload: dict, key: str | None, operation) -> dict:
    """The same call without a key counts as a repeat of the same request."""
    key = key or hashlib.sha256(json.dumps([tool, payload], sort_keys=True).encode()).hexdigest()
    return execute_write(tool, payload, actor=current(), idempotency_key=key, operation=operation)


def _work_order(wo_id: str) -> dict:
    if engine := get_engine():
        with rls_transaction(engine, current()) as conn:
            row = conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).mappings().first()
        found = _plain(dict(row)) if row else None
    else:
        found = _service().get_work_order(wo_id)
    if found is None:
        raise ValueError("Work order not found")
    return found


def build() -> MCPServer:
    server = MCPServer("sms-mcp")

    @server.tool()
    def get_asset(asset_id: str | None = None, serial_no: str | None = None, qr_code: str | None = None) -> dict:
        """Read an asset by id, serial number or QR code."""
        found = (sms.get_asset(asset_id, serial_no=serial_no, qr_code=qr_code)
                 if asset_id or serial_no or qr_code else None)
        if found is None:
            raise ValueError("Asset not found")
        return _plain(found)

    @server.tool()
    def get_contract(asset_id: str) -> dict:
        """Read the service contract of an asset (response hours)."""
        if get_engine() is None:
            return {"contract_id": f"ctr-{asset_id}", "response_hours": 24}
        found = sms.get_contract(asset_id)
        if found is None:
            raise ValueError("No contract for this asset")
        return _plain(found)

    @server.tool()
    def check_stock(part_id: str, depot_id: str | None = None) -> dict:
        """Parts stock by depot."""
        if get_engine() is None:
            return {"stock": [{"depot_id": depot_id or "d-1", "qty": 5}]}
        return {"stock": [_plain(row) for row in sms.get_stock(part_id, depot_id)]}

    @server.tool()
    def get_ticket(ticket_id: str) -> dict:
        """Read a ticket."""
        if engine := get_engine():
            try:
                return _plain(tk.get_ticket(engine, current(), ticket_id))
            except (tk.NotFound, PermissionError) as exc:
                raise ValueError("Ticket not found") from exc
        ticket = _service().get_ticket(ticket_id)
        if ticket is None:
            raise ValueError("Ticket not found")
        return ticket

    @server.tool()
    def create_ticket(customer_id: str, asset_id: str, summary: str, idempotency_key: str | None = None) -> dict:
        """Create a ticket."""
        def create() -> dict:
            if engine := get_engine():
                made = _plain(tk.create_ticket(engine, customer_id, asset_id, summary))
                enqueue(engine, "triage_ticket", {"ticket_id": made["ticket_id"]})  # a ticket nobody triages is never seen
                return made
            return _service().create_ticket(customer_id, asset_id, summary)

        payload = {"customer_id": customer_id, "asset_id": asset_id, "summary": summary}
        return _write("create_ticket", payload, idempotency_key, create)

    @server.tool()
    def get_work_order(wo_id: str) -> dict:
        """Read a work order."""
        return _work_order(wo_id)

    @server.tool()
    def create_work_order(ticket_id: str, est_cost: float, engineer_id: str | None = None,
                          est_hours: float | None = None, approval_ref: str | None = None,
                          idempotency_key: str | None = None) -> dict:
        """Create a work order. Refused at or above the cost threshold unless an approval reference is given."""
        def create() -> dict:
            engine = get_engine()
            if engine is None:
                return {"wo_id": "wo-new", "status": "new"}
            config = get_config_service()
            # the gateway has already refused an unapproved cost, so no second approval is raised here
            done = tk.route_by_cost(engine, ticket_id, est_cost, est_hours, float("inf"),
                                    config.get("approval.timer_minutes_by_priority"))
            return {"wo_id": done["wo_id"], "status": done["status"], "ticket_id": ticket_id}

        payload = {"ticket_id": ticket_id, "est_cost": est_cost, "engineer_id": engineer_id,
                   "est_hours": est_hours, "approval_ref": approval_ref}
        return _write("create_work_order", payload, idempotency_key, create)

    @server.tool()
    def update_work_order_status(wo_id: str, status: str, idempotency_key: str | None = None) -> dict:
        """Move a work order to a new status."""
        def update() -> dict:
            if engine := get_engine():
                with rls_transaction(engine, current()) as conn:
                    if status != "cancelled" and conn.execute(
                            text("SELECT status FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).scalar() == "draft":
                        raise ValueError("This work order is waiting for cost approval; it can only be cancelled")
                    changed = conn.execute(text("UPDATE svc.work_orders SET status = :s WHERE wo_id = :w"),
                                           {"s": status, "w": wo_id}).rowcount
                if not changed:
                    raise ValueError("Work order not found")
            return {"wo_id": wo_id, "status": status}

        return _write("update_work_order_status", {"wo_id": wo_id, "status": status}, idempotency_key, update)

    return server
