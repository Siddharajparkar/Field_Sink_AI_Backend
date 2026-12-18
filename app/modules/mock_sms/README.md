# mock_sms

**Owner:** M2

## What it does
The mock service system: system of record for tickets and work orders (schema `svc`).

## Routes
none yet (used through the ServiceSystem port and the sms MCP server)

## Status
No routes. With a database, `service.py` reads the service tables; the Fake adapter (fixtures) is for tests only.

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
# mock_sms

**Owner:** M2

## What it does

The mock Service Management System is the system of record for service data in the `svc` schema. Other modules call the Python facade in `service.py`; they do not query `svc` tables directly. The sms-mcp server is a separate transport layer and will wrap these service functions as part of Task 392.

## Service functions

`service.py` provides database-backed reads for assets, contracts, stock, engineers, tickets, ticket events, active work orders and historical work orders, plus ticket creation. It uses the shared database engine from `app.core.deps`. When `DATABASE_URL` is not configured, the Phase 0 `FakeServiceSystem` remains available for the existing ticket/asset/work-order lookups.

It also runs as its own web server, the stand-in for a client's service software:

    python -m app.modules.mock_sms        (needs DATABASE_URL and SERVICE_SYSTEM_API_KEY; port 8100)

Open `/docs` on that server for the API: assets, history, contracts, stock, engineers, tickets, work orders.
With `SERVICE_SYSTEM_URL` set, FieldServe's asset, contract and stock look-ups (the agent tools) go through it.
Screens, triage and assignment still read the database directly: connecting a real system means moving those too.

## How to test
```
uv run pytest -q -k ports
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
# mock_sms

**Owner:** M2

## What it does

The mock Service Management System is the system of record for service data in the `svc` schema. Other modules call the Python facade in `service.py`; they do not query `svc` tables directly. The sms-mcp server is a separate transport layer and will wrap these service functions as part of Task 392.

## Service functions

`service.py` provides database-backed reads for assets, contracts, stock, engineers, tickets, ticket events, active work orders and historical work orders, plus ticket creation. It uses the shared database engine from `app.core.deps`. When `DATABASE_URL` is not configured, the Phase 0 `FakeServiceSystem` remains available for the existing ticket/asset/work-order lookups.

There are intentionally **no standalone HTTP routes** in this module. The application API is defined by Contract C1 and the service functions are consumed internally. The API's OpenAPI document is served by FastAPI at `/docs`.

## How to test

```powershell
uv run pytest -q tests/integration/test_mock_service_system.py
uv run pytest -q tests/seed
uv run pytest -q
