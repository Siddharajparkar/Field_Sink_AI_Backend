# core

**Owner:** M2

## What it does
Runtime config for the app, the config admin endpoints, and admin users, certifications and contacts.

## Routes
`/config/runtime`, `/admin/config/{key}`, `/admin/users`, `/admin/certifications`, `/admin/contacts`

## Status
Phase 0: config endpoints are real (typed, versioned, audited). Admin lists answer from fixtures. Not the same as `app/core/` (foundation).

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k config
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
