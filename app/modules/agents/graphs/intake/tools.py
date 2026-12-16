"""The one tool Intake may use to change data: create_ticket of sms-mcp (task 314).

Same pattern as the Copilot tools: the call goes to the MCP server in this process, acting as the signed-in customer.
When the MCP client and the Tool Gateway exist (tasks 390, 391, M2) they replace `_call`; the graph does not change.
"""
import asyncio
import json

from app.db.rls import RlsContext
from app.modules.mcp.acting_as import acting_as
from app.modules.mcp.registry import build_server

ALLOWED_TOOLS = ("create_ticket",)


class ToolNotAllowed(PermissionError):
    pass


class TicketTools:
    def __init__(self, ctx: RlsContext, server=None):
        self.ctx = ctx
        self.server = server or build_server("sms")

    def _call(self, tool: str, args: dict) -> dict:
        if tool not in ALLOWED_TOOLS:
            raise ToolNotAllowed(f"intake may not call {tool}")
        with acting_as(self.ctx):  # the server takes the ticket's creator from here, not from an argument
            result = asyncio.run(self.server.call_tool(tool, args))
        if result.is_error:
            raise RuntimeError(f"tool {tool} failed")
        return json.loads(result.content[0].text)

    def create_ticket(self, *, asset_id: str, summary: str, priority: str, fault_id: str | None,
                      idempotency_key: str) -> dict:
        args = {"customer_id": self.ctx.customer_id, "asset_id": asset_id, "summary": summary, "priority": priority,
                "fault_id": fault_id, "idempotency_key": idempotency_key}
        return self._call("create_ticket", {k: v for k, v in args.items() if v is not None})
