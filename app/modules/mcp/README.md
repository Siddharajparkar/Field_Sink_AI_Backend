# mcp

**Owners:** M2 (client, `servers/sms`), M1 (`servers/knowledge`, `servers/calculator`, `servers/toolbox`).

## What it does
MCP (Model Context Protocol) servers are the only way an agent reads or changes data. `registry.py` lists the servers
(a new server is a folder under `servers/` plus one line there). `acting_as.py` carries who a tool call acts for.

## Servers
| Server | Contract | State |
|---|---|---|
| `sms` | `contracts/mcp/sms-mcp.json` | real: reads and writes the database under the caller's rights; every write goes through the Tool Gateway |
| `knowledge` | `contracts/mcp/knowledge-mcp.json` | real, with a database (task 393); see its README |
| `calculator` | `contracts/mcp/calculator-mcp.json` | real (exact arithmetic, no side effects) |
| `toolbox` | none | read-only helper (`get_server_time`); no agent calls it |

## Who calls them
Agents call the servers in this process (no network): the FIXORA fix path uses `search_documents` and `get_section` of `knowledge`
(`agents/graphs/copilot/tools.py`, narrowed by the setting `agents.copilot_tools`), and Triage uses `sum`, `multiply`, `divide` and
`percent` of `calculator` (`agents/graphs/triage/tools.py`). `sms` and `toolbox` are reachable over HTTP in dev and test only.
An HTTP caller carries no sign-in, so it acts as `anonymous`: public knowledge only, no writes.

## Live audit
`uv run python -m scripts.audit_mcp_learning` against a running backend (see its docstring) lists every server's tools against
the contract, runs the calculator, checks the safe defaults, and reads the learning loop.

## Rules
- Foundation code never imports this module.
- Servers are mounted at `/mcp/<name>/mcp` in dev and test only, never in production profile.
- Test: `uv run pytest -q tests/unit/test_mcp_stubs.py tests/integration/test_knowledge_mcp.py`
