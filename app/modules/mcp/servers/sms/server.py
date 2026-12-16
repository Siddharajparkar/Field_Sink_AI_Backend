"""sms-mcp STUB (M2 replaces it). Tool names and inputs follow contracts/mcp/sms-mcp.json.

Phase 0: reads the fixtures. Writes go to the Fake service system in memory.
"""
from mcp.server.mcpserver import MCPServer

from app.core.deps import get_config_service
from app.core.fixtures import load
from app.modules.mcp.acting_as import current
from app.providers import registry


def _service():
    return registry.get_adapter("service_system")


def build() -> MCPServer:
    server = MCPServer("sms-mcp")

    @server.tool()
    def get_asset(asset_id: str | None = None, serial_no: str | None = None, qr_code: str | None = None) -> dict:
        """Read an asset by id, serial number or QR code."""
        for asset in load("assets"):
            if asset_id == asset["asset_id"] or serial_no == asset["serial_no"] or qr_code == asset.get("qr_code"):
                return asset
        raise ValueError("Asset not found")

    @server.tool()
    def get_contract(asset_id: str) -> dict:
        """Read the service contract of an asset (response hours)."""
        # STUB value: the fixtures have no contracts yet (the response hours come from the service system later).
        return {"contract_id": f"ctr-{asset_id}", "response_hours": 24}

    @server.tool()
    def check_stock(part_id: str, depot_id: str | None = None) -> dict:
        """Parts stock by depot."""
        # STUB value: stock is seeded by M2/M5 later.
        return {"stock": [{"depot_id": depot_id or "d-1", "qty": 5}]}

    @server.tool()
    def get_ticket(ticket_id: str) -> dict:
        """Read a ticket."""
        ticket = _service().get_ticket(ticket_id)
        if ticket is None:
            raise ValueError("Ticket not found")
        return ticket

    @server.tool()
    def create_ticket(customer_id: str, asset_id: str, summary: str, priority: str | None = None,
                      fault_id: str | None = None, idempotency_key: str | None = None) -> dict:
        """Create a ticket (the real server goes through the Tool Gateway). The creator is the person it acts for."""
        ticket = _service().create_ticket(customer_id, asset_id, summary)
        extra = {"priority": priority, "fault_id": fault_id, "created_by_user_id": current().user_id}
        ticket.update({k: v for k, v in extra.items() if v is not None})
        return ticket

    @server.tool()
    def get_work_order(wo_id: str) -> dict:
        """Read a work order."""
        wo = _service().get_work_order(wo_id)
        if wo is None:
            raise ValueError("Work order not found")
        return wo

    @server.tool()
    def create_work_order(ticket_id: str, est_cost: float, engineer_id: str | None = None,
                          est_hours: float | None = None, approval_ref: str | None = None,
                          idempotency_key: str | None = None) -> dict:
        """Create a work order. Refused at or above the cost threshold unless an approval reference is given."""
        threshold = get_config_service().get("approval.cost_threshold")
        if threshold is not None and est_cost >= threshold and not approval_ref:
            raise ValueError("Cost is at or above the approval threshold: approval_ref is required")
        return {"wo_id": "wo-new", "status": "new"}

    @server.tool()
    def update_work_order_status(wo_id: str, status: str, idempotency_key: str | None = None) -> dict:
        """Move a work order to a new status."""
        return {"wo_id": wo_id, "status": status}

    return server
