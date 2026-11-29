# sms MCP server (stub)

Reads the fixtures. Tool names and inputs match `contracts/mcp/sms-mcp.json`. M2 replaces it with the real server.
It is mounted at `/mcp/sms/mcp` in dev and test only.
Test: `uv run pytest -q tests/unit/test_mcp_stubs.py`
