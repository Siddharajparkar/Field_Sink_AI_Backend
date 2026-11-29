# mcp

**Owner:** M2 (client, sms server), M1 (knowledge server)

## What it does
Mounts the MCP servers inside this app at `/mcp/<name>/mcp`. Add a server: a folder under `servers/` plus one line in `registry.py`.

## Routes
`/mcp/sms/mcp`, `/mcp/knowledge/mcp`, `/mcp/toolbox/mcp` (not mounted in production: they are stubs)

## Status
Phase 0: three stub servers read the fixtures. Tool names and inputs match `contracts/mcp/*.json`.

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k mcp
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
