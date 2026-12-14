# mcp

**Owners:** M2 (client, `servers/sms`), M1 (`servers/knowledge`, `servers/calculator`, `servers/toolbox`).

## What it does
MCP (Model Context Protocol) servers are the only way an agent reads or changes data. `registry.py` lists the servers
(a new server is a folder under `servers/` plus one line there). `acting_as.py` carries who a tool call acts for.

## Servers
| Server | Contract | State |
|---|---|---|
| `sms` | `contracts/mcp/sms-mcp.json` | stub (M2 replaces it, tasks 392 and 141) |
| `knowledge` | `contracts/mcp/knowledge-mcp.json` | real, with a database (task 393); see its README |
| `calculator` | `contracts/mcp/calculator-mcp.json` | real (exact arithmetic, no side effects) |
| `toolbox` | none | read-only helper (`get_server_time`) |

## Rules
- Foundation code never imports this module.
- Servers are mounted at `/mcp/<name>/mcp` in dev and test only, never in production profile.
- Test: `uv run pytest -q tests/unit/test_mcp_stubs.py tests/integration/test_knowledge_mcp.py`
