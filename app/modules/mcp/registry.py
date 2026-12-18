"""MCP registry. A new MCP server is a new folder under servers/ plus ONE line in SERVERS below.

Every server module exposes build() and returns an MCPServer.
"""
import importlib

SERVERS = {
    "sms": "app.modules.mcp.servers.sms.server",
    "knowledge": "app.modules.mcp.servers.knowledge.server",
    "calculator": "app.modules.mcp.servers.calculator.server",
    "toolbox": "app.modules.mcp.servers.toolbox.server",
}


def build_server(name: str):
    return importlib.import_module(SERVERS[name]).build()
