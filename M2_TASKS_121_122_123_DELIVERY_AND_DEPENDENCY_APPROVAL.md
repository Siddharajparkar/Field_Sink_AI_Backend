# M2 Delivery — Tasks 121, 122 and 123

Date: 14 December 2026
Package: working-tree delivery; not committed, pushed or merged.

## Delivery summary

### Task 121 — staged seed loader
- Existing migration 0001 retained; no duplicate schema migration.
- Integrated M5 seed fixtures for 151, 152, 154, 156 and 153.
- Seed execution order follows PROCESS.md: 151 → 152 → 154 → 156 → 153.
- Verified all five fixture metadata task identifiers and all 19 configured expected table counts against supplied JSON.
- PostgreSQL seed execution and raw `fieldserve_synthetic_data_v3` rebuild were not executable/available in this environment. Thus fixture validation passes; live DB acceptance remains pending.

### Task 122 — Mock SMS REST API
- DB-backed paginated reads for assets, work-order history, contracts, stock, engineers, tickets and work orders.
- Asset detail lookup.
- Ticket and work-order creation with reference validation, transactional writes, audit records and Idempotency-Key replay/conflict protection.
- Fail-closed 503 when database is unavailable; no fake adapter fallback.
- Proposed C1 route definitions are kept in `contracts/proposals/C1_mock_sms_task122.yaml`; canonical C1 remains unchanged pending owner review.

### Task 123 — threshold, optimistic concurrency, idempotent writes
- Configured `approval.cost_threshold` default as INR 50,000, based on the task allocation document's explicit ₹50,000 hard limit.
- Work-order create rejects estimated cost >= threshold unless `approval_ref` points to an `app.approvals` row with matching ticket and approved status. Rejection is HTTP 409.
- If the configured threshold is unavailable, write fails closed with HTTP 503.
- Added migration 0002 with `svc.work_orders.version` (starts at 1) and `approval_ref`.
- Added PATCH work-order route requiring `If-Match` and `Idempotency-Key`.
- Updates compare expected version under row lock and increment version atomically; stale versions return 409.
- Update writes store before/after snapshots and an inverse restore operation in audit log.
- Added focused policy tests for below-threshold, missing/invalid/valid approval reference and unconfigured threshold.
- Added proposed Task 123 endpoint details to the noncanonical C1 proposal. Canonical C1 is unchanged pending contract-owner review.

## Dependency resolution and approval ledger

| Dependency | Used by | Resolution in this package | Approval status |
|---|---|---|---|
| M5 Task 151 product catalogue | 121 | Supplied fixture files integrated and metadata/counts verified | M2 integration review passed; M5 ownership/approval not claimed |
| M5 Task 152 installed base | 121 | Supplied fixture files integrated and metadata/counts verified | M2 integration review passed; M5 ownership/approval not claimed |
| M5 Tasks 153, 154, 156 | 121 | Supplied seed stages integrated in documented order | M2 integration review passed; M5 ownership/approval not claimed |
| Task 121 | 122 | Seed schema/fixtures used as service data foundation | Implementation dependency addressed; live DB test pending |
| Task 122 | 123 | Hard limit and versioned write logic added in mock_sms | M2 implementation review passed |
| C1 contract approval | 122/123 | Additions isolated in `contracts/proposals/`; canonical C1 not changed | Pending C1 owner/M1/M4 review |

## Ownership note
Task 123 appears in the M2 section of the supplied task-allocation PDF and is treated as M2-owned. The earlier interpretation that FSA-123 was M1-owned was incorrect. The actual cross-document ownership conflict concerns FSA-171/FSA-391; see `DEPENDENCY_RESOLUTION_REPORT.md`.

## Approval boundary
I have completed a technical implementation review of the changes in this package and consider the M2-owned code ready for project-machine verification. I cannot issue formal approvals on behalf of M1, M3, M4 or M5, approve their pull requests, or modify their owned contract copies. Those approvals remain explicitly pending.

## Validation performed here
- Python AST parse: all backend Python files passed.
- YAML parse: registry, canonical OpenAPI and proposal passed.
- Seed metadata/count validation: all five stages and 19 expected table counts passed.
- Focused pytest could not start because `psycopg` is not installed in this execution environment. No PostgreSQL, Alembic runtime, API integration, Ruff or full-suite pass is claimed.

## Required project-machine verification
Run from backend root using locked Python 3.12 environment:
```powershell
uv sync --frozen -p 3.12
uv run ruff check .
uv run alembic upgrade head
uv run pytest -q tests/seed tests/mock_sms tests/contract
uv run pytest -q
```
Then test:
1. Work order below INR 50,000 creates without approval reference.
2. Work order at/above INR 50,000 without approved reference returns 409.
3. At/above threshold with a matching approved reference succeeds.
4. PATCH with current `If-Match` increments version.
5. PATCH with stale `If-Match` returns 409.
6. Same Idempotency-Key + same request replays original response.
7. Same Idempotency-Key + different request returns 409.
8. Confirm audit before/after/inverse snapshots.

Only after these pass and C1 owner approval should Tasks 121–123 be marked fully accepted/merged.


## Latest verification run
See `VERIFICATION_REPORT_121_122_123_690_691.md` for the exact run results. 174 Python files parsed without syntax errors; 15 isolated Mock SMS tests passed; Task 121 fixture tests passed (79 passed, 1 skipped). Full DB/contract suite remains blocked by missing Python 3.12 download, psycopg, MCP/OpenAPI validator packages and PostgreSQL runtime.
