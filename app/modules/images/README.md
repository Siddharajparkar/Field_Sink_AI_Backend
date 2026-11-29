# images

**Owner:** M5

## What it does
Uploads, Blob storage, vision, similar-image search, retention.

## Routes
`/uploads`, `/uploads/{id}`, `/uploads/{id}/link`

## Status
Phase 0: fixed answers.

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
