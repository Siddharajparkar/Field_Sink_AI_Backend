# Task 121 + Task 122 implementation report

## Source packages
- Backend source archive supplied by the user.
- M5 seed package for Tasks 151, 152, 153, 154 and 156.
- M3 Task 171 agent-tracer package.

## Task 121 – seed loader integration
Status: **Integrated in source; fixture validation passed; PostgreSQL runtime validation not run.**

- Preserved the existing staged, idempotent seed loader and the five M5 fixture files.
- Confirmed all five fixture metadata blocks match their configured task IDs and per-table counts.
- Confirmed all 19 configured expected table counts match the supplied JSON fixture rows.
- Reordered the seed stages to match PROCESS.md: 151 catalogue, 152 installed base, 154 work-order history, 156 labelled tickets, 153 engineers/users.
- Kept optional detail tables optional where migration 0001 does not contain them.
- No duplicate migration was added; the existing schema migration 0001 remains the schema source.
- The original raw dataset directory (`fieldserve_synthetic_data_v3`) was not supplied, so deterministic rebuild from raw CSVs was not verified.

## Task 122 – Mock SMS REST service
Status: **Implementation added; runtime/database/contract approval validation pending.**

Implemented in `app/modules/mock_sms/`:
- Allow-listed DB-backed reads for assets, work-order history, contracts, stock, engineers, tickets and work orders.
- Asset detail lookup.
- Ticket creation with customer/asset/fault reference checks and a `created` ticket event.
- Work-order creation with ticket/engineer reference checks.
- Transactional audit records with inverse metadata for create operations.
- Required `Idempotency-Key` handling, request-hash conflict detection, replay response and per-key advisory transaction locking.
- Actor-scoped idempotency keys.
- Pagination and allow-listed filters.
- Explicit 503 response when the database is not configured; no silent fake fallback.

## Contract governance
The proposed Task 122 API operations are recorded in:
`contracts/proposals/C1_mock_sms_task122.yaml`

The canonical C1 contract and `contracts/VERSION` were left unchanged because the supplied project rules require C1 owner, M4 and M1 approval. The proposal must be approved and then merged into the canonical contract and frontend copy before the endpoints can be considered contract-complete.

## Checks performed in this environment
- Python AST syntax parse across all backend Python files: passed.
- OpenAPI YAML parse: passed for the canonical contract.
- Seed metadata checks for all five stages: passed.
- Configured seed row counts: passed for all 19 expected-count entries.
- Targeted pytest could not start: the runtime is Python 3.13 and `psycopg` is not installed in this execution environment. No pytest, Ruff, PostgreSQL migration, DB seed, or API integration pass is claimed.

## Remaining verification on the project machine
Use Python 3.12 and the locked environment:
```powershell
uv sync --frozen -p 3.12
uv run ruff check .
uv run pytest -q tests/seed tests/mock_sms tests/contract
uv run pytest -q
uv run python -m scripts.seed --list
```
Then run the seed dry-run and seed against the approved development database, run the API and exercise `/docs` and all `/api/v1/mock-sms/*` endpoints.

## Additional closure work (14 Dec 2026)
- Task 122's additive M2 route set is now included in FastAPI's generated OpenAPI, so it is visible in `/docs` for local integration. Canonical C1 v2.0 is not modified.
- The proposal is upgraded to a structured review artifact: operation IDs, role matrix, required headers, pagination, success/error semantics and optimistic concurrency are explicit.
- Added contract tests requiring exact route/method/operation-ID parity with the proposal and an explicit M1/M4 review gate. Existing canonical C1 tests allow only these explicitly proposed paths as additive endpoints.
- This completes M2's implementation-side dependency work for absent M1/M4 reviewers; it does not fabricate their formal approval.
- The sole skipped fixture-builder test is `test_rebuild_is_identical`. It requires the original `fieldserve_synthetic_data_v3` raw CSV/schema/image dataset. That dataset is not present in the supplied project archives or working tree. The committed fixture counts, metadata, key uniqueness, references, held-out labels and photo hashes remain independently checked; a byte-identical raw rebuild cannot honestly be claimed without that input.

## Completion statement
Task 121: fixture integration and all available fixture validations are complete; raw-source deterministic rebuild and PostgreSQL seed/idempotency verification remain blocked by missing raw dataset and PostgreSQL/psycopg.
Task 122: implementation and local proposal/OpenAPI contract are complete for M2 ownership; PostgreSQL-backed API integration and formal M1/M4 contract approval remain pending.
Neither task is marked officially merged or fully database-verified.
