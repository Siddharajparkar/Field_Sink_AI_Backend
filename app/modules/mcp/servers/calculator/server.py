"""calculator MCP tool set (task 724, decision D-020): exact arithmetic for estimates.

The model must not do maths alone. Deterministic, no side effects, allow-listed for Triage only.
Tool names and inputs follow contracts/mcp/calculator-mcp.json.
"""
import builtins
from datetime import datetime

from mcp.server.mcpserver import MCPServer


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value)  # Python 3.11 reads the trailing Z


def build() -> MCPServer:
    server = MCPServer("calculator-mcp")

    @server.tool()
    def sum(numbers: list[float]) -> dict:
        """Add numbers."""
        return {"result": builtins.sum(numbers)}

    @server.tool()
    def multiply(a: float, b: float) -> dict:
        """Multiply two numbers."""
        return {"result": a * b}

    @server.tool()
    def percent(value: float, percent: float) -> dict:
        """Percent of a value, for example 18 percent of 1200."""
        return {"result": value * percent / 100}

    @server.tool()
    def hours_to_sla(opened_at: str, sla_hours: float, now: str) -> dict:
        """Hours left until the SLA deadline (negative if late)."""
        elapsed = (_time(now) - _time(opened_at)).total_seconds() / 3600
        return {"hours_left": sla_hours - elapsed}

    return server
