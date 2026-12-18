"""toolbox MCP STUB: small general tools. The plan has no contract file for it yet (optional, cut first)."""
from datetime import UTC, datetime

from mcp.server.mcpserver import MCPServer


def build() -> MCPServer:
    server = MCPServer("toolbox")

    @server.tool()
    def get_server_time() -> dict:
        """Current server time in UTC (ISO 8601)."""
        return {"now": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}

    return server
