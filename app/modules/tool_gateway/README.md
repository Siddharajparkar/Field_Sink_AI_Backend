# tool_gateway

**Owner:** M2

## What it does
The only safe way for agents to change data: schema, scope, policy, idempotency, audit, undo.

## Routes
`/audit`, `/audit/{id}/undo`

## Status
Phase 0: the two audit routes answer a fixed entry.

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k contract
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
