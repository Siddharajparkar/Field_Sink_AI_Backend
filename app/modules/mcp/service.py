"""mcp module logic. Other modules call these functions, never this module's tables."""

"""SMS MCP tools. Agent-initiated writes are routed through the M2 Tool Gateway."""

from mcp.server.mcpserver import MCPServer

from app.core.fixtures import load
from app.modules.mcp.acting_as import current as current_actor
from app.modules.tool_gateway.service import execute_write
from app.providers import registry


def _service():

    return registry.get_adapter("service_system")


def build() -> MCPServer:

    server = MCPServer("sms-mcp")

    @server.tool()
    def get_asset(
        asset_id: str | None = None,
        serial_no: str | None = None,
        qr_code: str | None = None,
    ) -> dict:
        """Read an asset by id, serial number or QR code."""

        for asset in load("assets"):
            if (
                (asset_id and asset_id == asset["asset_id"])
                or (serial_no and serial_no == asset["serial_no"])
                or (qr_code and qr_code == asset.get("qr_code"))
            ):
                return asset

        raise ValueError("Asset not found")

    @server.tool()
    def get_contract(asset_id: str) -> dict:
        """Read the service contract of an asset."""

        # Stub: contract fixtures are not available yet.

        return {
            "contract_id": f"ctr-{asset_id}",
            "response_hours": 24,
        }

    @server.tool()
    def check_stock(
        part_id: str,
        depot_id: str | None = None,
    ) -> dict:
        """Return parts stock by depot."""

        # Stub: stock is seeded by M2/M5 later.

        return {
            "stock": [
                {
                    "depot_id": depot_id or "d-1",
                    "qty": 5,
                }
            ]
        }

    @server.tool()
    def get_ticket(ticket_id: str) -> dict:
        """Read a ticket."""

        ticket = _service().get_ticket(ticket_id)

        if ticket is None:
            raise ValueError("Ticket not found")

        return ticket

    @server.tool()
    def create_ticket(
        customer_id: str,
        asset_id: str,
        summary: str,
        idempotency_key: str | None = None,
    ) -> dict:
        """Create a ticket through the Tool Gateway."""

        payload = {
            "customer_id": customer_id,
            "asset_id": asset_id,
            "summary": summary,
        }

        return execute_write(
            "create_ticket",
            payload,
            actor=current_actor(),
            idempotency_key=idempotency_key or "",
            operation=lambda: _service().create_ticket(
                customer_id,
                asset_id,
                summary,
            ),
        )

    @server.tool()
    def get_work_order(wo_id: str) -> dict:
        """Read a work order."""

        work_order = _service().get_work_order(wo_id)

        if work_order is None:
            raise ValueError("Work order not found")

        return work_order

    @server.tool()
    def create_work_order(
        ticket_id: str,
        est_cost: float,
        engineer_id: str | None = None,
        est_hours: float | None = None,
        approval_ref: str | None = None,
        idempotency_key: str | None = None,
    ) -> dict:
        """Create a work order through the Tool Gateway."""

        payload = {
            "ticket_id": ticket_id,
            "est_cost": est_cost,
            "engineer_id": engineer_id,
            "est_hours": est_hours,
            "approval_ref": approval_ref,
        }

        def create() -> dict:

            # Temporary response: Task 122 does not yet expose

            # a persisted create-work-order service method.

            return {
                "wo_id": "wo-new",
                "status": "new",
                "version": 1,
                "ticket_id": ticket_id,
                "est_cost": est_cost,
                "engineer_id": engineer_id,
                "est_hours": est_hours,
                "approval_ref": approval_ref,
            }

        return execute_write(
            "create_work_order",
            payload,
            actor=current_actor(),
            idempotency_key=idempotency_key or "",
            operation=create,
        )

    @server.tool()
    def update_work_order_status(
        wo_id: str,
        status: str,
        idempotency_key: str | None = None,
    ) -> dict:
        """Update work-order status through the Tool Gateway."""

        payload = {
            "wo_id": wo_id,
            "status": status,
        }

        return execute_write(
            "update_work_order_status",
            payload,
            actor=current_actor(),
            idempotency_key=idempotency_key or "",
            operation=lambda: {
                "wo_id": wo_id,
                "status": status,
                "version": 1,
            },
            snapshot=lambda: _service().get_work_order(wo_id),
            inverse_op={
                "operation": "restore_work_order_status",
                "wo_id": wo_id,
            },
        )

    return server
