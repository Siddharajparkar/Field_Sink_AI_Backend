# retrieval

**Owner:** M1

## What it does
Query rewrite, hybrid search, re-check in Postgres, citations. KB admin routes.

## Routes
`/kb/documents`, `/kb/sections/{chunk_id}`, `/kb/retrieval-logs` (the upload page routes are in `kb_admin`)

## Status
- **Done (task 162):** `service.search(engine, ctx, query, embedder, ...)` runs hybrid search on `kb.chunks`: one SQL gives the keyword
  list and the vector list, both filtered by role, active document, product and document type; `fuse()` merges them (RRF);
  the top 8 come back with chunk ids. Every search is written to `app.retrieval_logs`. Defaults come from `retrieval.top_k` (8)
  and `retrieval.min_score` (0).
- **Done (task 550):** `rewrite_query(llm, question, history)` makes a short search query with the LLM port (prompt in `prompts/retrieval/query_rewrite.v1.txt`); `run_search(..., llm=..., history=...)` uses it. Any failure keeps the original question. The caller (the Copilot) decides whether to rewrite.
- **Done (task 163):** `GET /kb/sections/{chunk_id}` reads one chunk with the same access rule; forbidden, inactive and missing all answer 404. Without a database it reads the fixtures with the same rule.
- **Not yet:** similar work orders (164, needs the seed data). `/kb/documents` and `/kb/retrieval-logs` still answer from the fixtures.
- **Open:** the target "top 4 holds the gold section for 90 % of the 40 dev questions" needs the eval set (task 157, M3).

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k contract
```

## Rules
- The caller's role comes from `RlsContext`. Run searches inside `rls_transaction` (the `search` helper does): the database then repeats the access rule.
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.

## Cases and fast path (565, 628, 630 to 633)
- `cases.py`: `case_advice` (worked, failed, already tried) and `recommend` (best earlier fix, with a citation once published).
- `fastpath/service.py`: see `docs/FASTPATH.md`.
