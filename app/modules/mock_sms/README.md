# mock_sms

**Owner:** M2

## What it does
The mock service system: system of record for tickets and work orders (schema `svc`).

## Routes
none yet (used through the ServiceSystem port and the sms MCP server)

## Status
Phase 0: empty. The Fake service system adapter reads the fixtures.

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k ports
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
