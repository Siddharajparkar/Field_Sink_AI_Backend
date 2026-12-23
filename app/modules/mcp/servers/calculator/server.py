"""calculator MCP tool set (task 724, decision D-020): exact arithmetic for estimates.

The model must not do maths alone. Deterministic, no side effects, allow-listed for Triage only.
Tool names and inputs follow contracts/mcp/calculator-mcp.json. Numbers are added and multiplied as decimals,
so 0.1 + 0.2 is 0.3. `places` rounds half up to that many decimal places.
"""
import builtins
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from mcp.server.mcpserver import MCPServer


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value)  # Python 3.11 reads the trailing Z


def _number(value) -> Decimal:
    return Decimal(str(value))


def _result(value: Decimal, places: int | None) -> dict:
    if places is not None:
        value = value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return {"result": float(value)}


def build() -> MCPServer:
    server = MCPServer("calculator-mcp")

    @server.tool()
    def sum(numbers: list[float], places: int | None = None) -> dict:
        """Add numbers."""
        return _result(builtins.sum((_number(n) for n in numbers), Decimal(0)), places)

    @server.tool()
    def multiply(a: float, b: float, places: int | None = None) -> dict:
        """Multiply two numbers."""
        return _result(_number(a) * _number(b), places)

    @server.tool()
    def divide(a: float, b: float, places: int | None = None) -> dict:
        """Divide a by b, for example total hours by the number of jobs."""
        if _number(b) == 0:
            raise ValueError("cannot divide by zero")
        return _result(_number(a) / _number(b), places)

    @server.tool()
    def percent(value: float, percent: float, places: int | None = None) -> dict:
        """Percent of a value, for example 18 percent of 1200."""
        return _result(_number(value) * _number(percent) / 100, places)

    @server.tool()
    def hours_to_sla(opened_at: str, sla_hours: float, now: str) -> dict:
        """Hours left until the SLA deadline (negative if late)."""
        elapsed = (_time(now) - _time(opened_at)).total_seconds() / 3600
        return {"hours_left": sla_hours - elapsed}

    return server
