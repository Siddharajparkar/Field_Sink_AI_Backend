# kb_admin

**Owner:** M1 (task 727 upload API), M2 (task 552 admin APIs), M4 (upload page, task 728).

## What it does
The knowledge upload page's backend (admin and lead only): store a file, register the document, queue an `ingest_run` job, show ingestion status. The ingestion pipeline itself stays in the ingestion repo.

## Routes
`POST /kb/uploads`, `GET /kb/ingestion-runs`. (`/kb/documents`, `/kb/sections/{chunk_id}` and `/kb/retrieval-logs` are in `retrieval`.)

## Status
- **Done (task 727):** `POST /kb/uploads` checks the file, stores it in Blob (`kb/uploads/<doc_id>/<name>`), queues an `ingest_run` job and answers `pending`. The same file twice gives one document and one job. Default access is staff only (`acl_role` = engineer).
- **Done:** `GET /kb/ingestion-runs` shows the state of each ingestion job (pending, running, done, failed).
- The API never writes `kb.*`; the ingestion worker (task 545) registers the document and its chunks.
- **Open:** the file fields are a proposed contract change (CC-003); the 25 MB limit should become a config key.
- Without a database (dev) a metadata-only request keeps answering the Phase 0 record.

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
