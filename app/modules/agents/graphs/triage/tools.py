"""The calculator the Triage estimate step works with (decision D-020). The model asks for each sum, product and
division; this class runs the call on the calculator MCP server and gives back the result. Nothing else is allowed."""
import asyncio
import json

from app.modules.mcp.registry import build_server

ALLOWED_TOOLS = ("sum", "multiply", "divide", "percent")


class Calculator:
    def __init__(self, server=None):
        self.server = server or build_server("calculator")

    def run(self, tool: str, args: dict) -> dict:
        """{"result": number}, or {"error": why} so the model can correct itself."""
        if tool not in ALLOWED_TOOLS:
            return {"error": f"{tool} is not a tool you may use"}
        try:
            result = asyncio.run(self.server.call_tool(tool, args))
            text = result.content[0].text
            return {"error": text[:150]} if result.is_error else json.loads(text)
        except Exception as exc:  # noqa: BLE001 - anything the tool raises is told to the model, not thrown
            return {"error": str(exc)[:150]}
