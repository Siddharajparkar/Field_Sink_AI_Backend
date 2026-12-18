# knowledge-mcp server

**Owner:** M1 (task 393). Tools and inputs match `contracts/mcp/knowledge-mcp.json` (C3).

| Tool | What it does |
|---|---|
| `search_documents` | Hybrid search (keywords + vectors, merged by rank fusion) over active documents the caller's role may read |
| `get_section` | One section by chunk id. A section the caller may not read looks exactly like one that does not exist |
| `similar_work_orders` | Closed work orders and **active** resolved cases for a fault, best match first |
| `propose_kb_entry` | Stores a **candidate**. A candidate is never a chunk and is never returned until the automatic gates pass |

## Who is asking
Every tool acts for the caller in `app.modules.mcp.acting_as`. The MCP client (task 391, M2) sets it from the acting-as token.
With none set the server acts as `anonymous`: public knowledge only, and it may not propose entries.

## Two modes
- **With `DATABASE_URL`:** the tools use `app/modules/retrieval/service.py` on PostgreSQL (the access rule is in the SQL and again in row-level security).
- **Without it (dev and tests):** the tools read `fixtures/kb_chunks.json` and `fixtures/resolved_cases.json` with the same access rule.

Mounted at `/mcp/knowledge/mcp` in dev and test only.

## Test
```
uv run pytest -q tests/unit/test_mcp_stubs.py tests/integration/test_knowledge_mcp.py
```
