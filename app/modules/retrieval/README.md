# retrieval

**Owner:** M1

## What it does
Query rewrite, hybrid search, re-check in Postgres, citations. KB admin routes.

## Routes
`/kb/documents`, `/kb/sections/{chunk_id}`, `/kb/retrieval-logs` (the upload page routes are in `kb_admin`)

## Status
Phase 0: answers come from the fixture chunks.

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
