# knowledge MCP server (stub)

Reads the fixtures. Tool names and inputs match `contracts/mcp/knowledge-mcp.json`. M1 replaces it with the real server.
It is mounted at `/mcp/knowledge/mcp` in dev and test only.
Test: `uv run pytest -q tests/unit/test_mcp_stubs.py`
