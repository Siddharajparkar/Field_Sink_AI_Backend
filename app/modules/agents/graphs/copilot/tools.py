"""The tools the Copilot fix path may use (task 183, M1). Only the two read tools of knowledge-mcp are allowed.

The call goes to the knowledge MCP server in this process, acting as the signed-in caller. When the MCP client and
the Tool Gateway exist (tasks 390, 391, M2) they replace `_call`; the nodes do not change.
"""
import asyncio
import json

from app.core.deps import get_config_service
from app.db.rls import RlsContext
from app.modules.mcp.acting_as import acting_as
from app.modules.mcp.registry import build_server

ALLOWED_TOOLS = ("search_documents", "get_section")


class ToolNotAllowed(PermissionError):
    pass


class KnowledgeTools:
    def __init__(self, ctx: RlsContext, server=None):
        self.ctx = ctx
        self.server = server or build_server("knowledge")

    def _call(self, tool: str, args: dict) -> dict:
        allowed = get_config_service().get("agents.copilot_tools")
        if tool not in ALLOWED_TOOLS or (allowed is not None and tool not in allowed):  # config can only narrow
            raise ToolNotAllowed(f"the copilot fix path may not call {tool}")
        with acting_as(self.ctx):
            result = asyncio.run(self.server.call_tool(tool, args))
        if result.is_error:
            raise RuntimeError(f"tool {tool} failed")
        return json.loads(result.content[0].text)

    def search(self, query: str, product_id: str | None = None, top_k: int | None = None) -> list[dict]:
        args = {"query": query, "product_id": product_id, "top_k": top_k}
        return self._call("search_documents", {k: v for k, v in args.items() if v is not None})["hits"]
