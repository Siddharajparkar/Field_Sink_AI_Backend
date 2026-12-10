# kb_admin

**Owner:** M1 (task 727 upload API), M2 (task 552 admin APIs), M4 (upload page, task 728).

## What it does
The knowledge upload page's backend (admin and lead only): store a file, register the document, queue an `ingest_run` job, show ingestion status. The ingestion pipeline itself stays in the ingestion repo.

## Routes
`POST /kb/uploads`, `GET /kb/ingestion-runs`. (`/kb/documents`, `/kb/sections/{chunk_id}` and `/kb/retrieval-logs` are in `retrieval`.)

## Status
Phase 0: fixed answers. Real flow: Blob store, `kb.documents` row, `ingest_run` job.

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
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
