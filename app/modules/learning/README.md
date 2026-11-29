# learning

**Owner:** M1

## What it does
Case builder, duplicate check, automatic gates, publish. The read-only learning report.

## Routes
`/learning/report`

## Status
Phase 0: counts come from the fixture cases.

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
