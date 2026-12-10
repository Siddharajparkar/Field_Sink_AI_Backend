# Decision Log

**Every team decision gets one row.** If it is not here, it was not decided. Write it the same day.

| ID | Date | Decision | Why | Decided by | Affects | Status |
|---|---|---|---|---|---|---|
| D-001 | 6 Dec 2026 | Deadline moved to 20 Dec 2026. All scope stays except the stretch list. | Team lead's choice | M1 | everyone | Active |
| D-002 | 6 Dec 2026 | Phase 0 built by M1 alone on Sun 6 Dec night. Others start Mon 7 Dec. | Unblock everyone | M1 | everyone | Active |
| D-003 | 29 Nov 2026 | M4 owns the whole frontend: customer, engineer, lead, admin. | Single owner | M1 | M4 | Active |
| D-004 | 29 Nov 2026 | Tasks stay with tracker v6 owners. No module split. | Keep plan simple | M1 | M2, M3, M5 | Active |
| D-005 | 29 Nov 2026 | M1 owns ingestion and retrieval. Ingestion code after Phase 0. | Lead owns shared pipeline | M1 | M1 | Active |
| D-006 | 29 Nov 2026 | Shell scripting only for CI and deployment, minimal. | Keep code readable | M1 | everyone | Active |
| D-007 | 29 Nov 2026 | CI is GitHub Actions. Every push reviewed by another teammate. | Quality | M1 | everyone | Active |
| D-008 | 29 Nov 2026 | One shared Azure PostgreSQL, one database for all five. | No local Postgres without Docker | M1 | everyone | Active |
| D-009 | 6 Dec 2026 | **Superseded by D-019.** (Was: no vectors in Postgres, Azure AI Search.) | Stack change | M1 | backend, ingestion | Superseded |
| D-010 | 29 Nov 2026 | Python 3.12, Node 22 LTS, pinned lock files. | Compatibility with future add-ons | M1 | everyone | Active |
| D-011 | 29 Nov 2026 | pytest, Vitest with React Testing Library, Playwright. | Standard tools | M1 | everyone | Active |
| D-012 | 29 Nov 2026 | Synthetic evaluation data. Teammates act as real engineers. | No real engineers | M1 | M5, M3 | Active |
| D-013 | 29 Nov 2026 | **Superseded by D-023.** | | M1 | | Superseded |
| D-014 | 29 Nov 2026 | Legal and HR review of location and retention is out of scope. | Not needed now | M1 | M2 | Active |
| D-015 | 29 Nov 2026 | Manuals, SOPs and bulletins already exist. Details later. | | M1 | M1, M3 | Active |
| D-016 | 6 Dec 2026 | M1 owns the SSOT. Integration days Sat 12 Dec and Wed 16 Dec. Freeze and demo Sun 20 Dec. | Sync | M1 | everyone | Active |
| D-017 | 6 Dec 2026 | No Docker on laptops and no containers anywhere. Shared Azure services instead. | Cost | M1 | everyone | Active |
| D-019 | 6 Dec 2026 | Stack: React+TS, Python+FastAPI, Azure PostgreSQL, pgvector, PG full-text, Foundry (LLM+embeddings), Prompt Shields, Content Safety, RBAC+RLS, Blob. All behind swappable adapters. | Manager and TPM direction | M1 | everyone | Active |
| D-020 | 6 Dec 2026 | Estimate flow: model builds with working, Pydantic + Python check, retry max 2, then draft needs review. Calculator tool added. | TPM approved | M1 | M2, M3 | Active |
| D-021 | 6 Dec 2026 | No containers. Frontend build copied into backend, one server (VM or other native host, target open). | Cost | M1 | M2, M5 | Active |
| D-023 | 6 Dec 2026 | No Azure Communication Services, SMTP, OTP or SMS. In-app notification + alert; customer submits stars + review + fixed yes/no; no review in 48 h closes the job. Customer login: registered phone + email. Separate entry per role, no role cards. | Simpler, no external cost | M1 | M2, M3, M4, M5 | Active |
| D-022 | 6 Dec 2026 | Ingestion upload page in the main web app, admin and lead only. | Simple ingestion | M1 | M1, M4 | Active |
| D-018 | 29 Nov 2026 | Phase 0 is change-proof for this project only (no reusable template). Foundation and domain layers, extension points, six change drills. Foundation changes need M1 and a version tag. | Major manager changes must not reopen Phase 0 | M1 | everyone | Active |
| D-024 | 8 Dec 2026 | For task 720, update C2 to PostgreSQL `kb.chunks` with `vector(1536)`, generated `tsv`, HNSW and GIN indexes; treat it as a breaking contract change and obtain consumer approvals before merge. | Align C2 with D-019 and task 720; 1,536 dimensions selected by M1. | M1 Siddharaj | Backend, ingestion and retrieval consumers | Active; consumer approvals pending |

## Task 720 — end-to-end execution log

**Purpose:** Keep a chronological, evidence-based record of the pgvector migration work, including failed checks and outstanding gates. This log is being recorded retrospectively on 8 Dec 2026 at 12:58 IST from the available session history. Earlier exact action times were not retained; do not infer them from the order below. CC-002 separately records its contract-log timestamp as 12:31 IST.

### Actions taken

1. **Confirmed task and project context.** Re-read `AGENT_CONTEXT_M1_Siddharaj.md` (core version `CORE v1.0 - 6 Dec 2026`), the task 720 entry in `GUIDE_M1_Siddharaj.md`, the task and contract rows in `SSOT.md`, this decision log, and C2 (`contracts/index_schema.json`). Task 720 requires an Alembic up/down migration and one row returned by both vector and keyword search.
2. **Inspected the existing backend baseline.** Reviewed `app/db/migrations/versions/0001_initial.py`, the database integration tests, fixtures, and `tests/conftest.py`. Migration `0001` already creates `kb.documents` and a minimal `kb.chunks` table with a same-schema `doc_id` foreign key; it does not create chunk text, embeddings, or full-text search data. The existing tests asserted that pgvector was absent. The default `pgserver` fixture does not install pgvector.
3. **Recorded the implementation choices from M1.** M1 approved proceeding contract-first, selected 1,536 embedding dimensions, and asked that the test database capability be checked before claiming the migration works.
4. **Changed the C2 contract and version metadata.** Replaced the Azure AI Search description in `contracts/index_schema.json` with the PostgreSQL `kb.chunks` shape, `vector(1536)`, generated `tsv`, HNSW and GIN index requirements, and the existing `kb.documents.doc_id` link. Updated the shared contract version to `2.0.0` in `contracts/VERSION`, `contracts/jobs.yaml`, both MCP contract JSON files, the OpenAPI contract metadata, `config/registry.yaml`, and `spec/states.yaml` to satisfy the repository's shared-version test. Added breaking-change entry CC-002 in `team/CONTRACT_LOG.md`; consumer approvals remain pending and no contract PR has been opened.
5. **Added the new migration.** Created `app/db/migrations/versions/0002_kb_pgvector.py`, dependent on `0001`. Upgrade enables the `vector` extension, adds `chunk_text`, `embedding public.vector(1536)`, and generated `tsv`, then creates an HNSW cosine index and a GIN index. Downgrade drops those indexes and columns but leaves the extension installed because it may be shared. The historical `0001` migration was not edited.
6. **Updated focused tests.** Changed `tests/integration/test_database.py` to assert the extension and index definitions and to insert one chunk and query it with both vector distance and full-text search. Updated `tests/contract/test_contract_files.py` for the PostgreSQL C2 shape. Removed the now-unused `Path` import from the database test.
7. **Checked available database tooling.** The environment was Python 3.14.8 rather than the project's Python 3.12 target; `uv`, `pgserver`, `psql`, `postgres`, and `pg_config` were unavailable, and `TEST_DATABASE_URL` was unset. A previous attempt to install `pgserver==0.1.4` failed because the configured package index had no matching distribution. No shared or production database was used.
8. **Ran initial validation and recorded dependency failures.** `git diff --check`, Python AST parsing for the changed Python files, and JSON parsing of `contracts/index_schema.json` passed. The first contract-test run failed because `pytest` was not installed. After installing test tools to a temporary directory, collection failed because `psycopg` was missing; the PostgreSQL driver was then installed into that same temporary directory. These were environment setup failures, not test assertion failures.
9. **Ran available tests and lint.** `python -m pytest -q tests/contract/test_contract_files.py` passed: **26 passed**. `python -m ruff check app/db/migrations/versions/0002_kb_pgvector.py tests/contract/test_contract_files.py tests/integration/test_database.py` passed: **All checks passed**. The first attempt to invoke Ruff by a guessed executable path failed; invoking it as a Python module succeeded.
10. **Checked whether migration SQL could be generated offline.** Read `app/db/migrations/env.py`; it explicitly raises `RuntimeError` in offline mode. Therefore an offline Alembic migration check was not available.
11. **Cleaned the temporary validation dependencies.** Removed the task-specific temporary dependency directory after validation.
12. **Recorded current plan status.** `SSOT.md` still marks task 720 To Do and lists C2 as `1.0.0`; those rows were not changed during this logging task. Reconcile them only after the contract version and approval path are resolved.
13. **Updated this decision log.** Added D-024 and this chronological task record on 8 Dec 2026 at 12:58 IST. The final document check verifies its newline and trailing-whitespace formatting.

### Current status and remaining steps

- **Implementation present in the worktree; acceptance criteria not yet verified.** No PostgreSQL migration up/down or live vector/keyword search has been run. The integration test in `tests/integration/test_database.py` remains unverified because a disposable PostgreSQL 16 database with pgvector is unavailable.
- **Process gap to resolve before merge:** C2 contract changes and migration/test changes currently coexist in the working tree. Project rules require a contract-only PR to be approved and merged before code relies on the changed contract. No PR, review, merge, or HANDOVER has happened. Do not treat the combined working-tree changes as merge-ready.
- **Next:** obtain required approvals for breaking C2 from M1 and all affected consumers; separate and merge the contract change first; provision an isolated PostgreSQL 16 + pgvector test database and privately set `TEST_DATABASE_URL`; run `python -m pytest -q tests/integration/test_database.py` and verify migration upgrade, downgrade, and re-upgrade plus both searches; then open the migration/code PR, get the required review(s), merge, update the changelog and SSOT, and post HANDOVER to downstream owners.
- **Logging rule for continuation:** append each future Task 720 action here with its actual IST timestamp, exact command or file changed, outcome, and any blocker. If an earlier action must be added retrospectively, label it as such rather than inventing a timestamp.

## Python 3.12–3.14 setup support — execution log

**Decision:** D-059 in `team/DECISIONS.md`. Preserve the Python 3.11 minimum; make local dependency setup usable through Python 3.14. The CI matrix was intentionally left unchanged per the requested local-only scope.

**Log recorded:** 10 Dec 2026, 13:06 IST. Actions below are in order; command outcomes are recorded as observed.

1. Checked the current environment: only CPython 3.14.8 is installed (`py -0p`); `uv` was initially unavailable. Confirmed the repository declares `requires-python = ">=3.11"`; the old setup note and D-056 incorrectly said 3.13+ were refused.
2. Read the `pgserver==0.1.4` entries in `uv.lock`: its Windows wheels are CPython 3.11 and 3.12 only. Reviewed the official Python What's New pages and relevant removal/deprecation/porting notes for [3.12](https://docs.python.org/3.12/whatsnew/3.12.html), [3.13](https://docs.python.org/3.13/whatsnew/3.13.html), and [3.14](https://docs.python.org/3.14/whatsnew/3.14.html). Scanned `app/`, `tests/`, and `scripts/` for the removed standard-library modules/functions described there; no matching imports/usages were found.
3. Updated `pyproject.toml` to install `pgserver` only when `python_version < '3.13'`. Kept the Python minimum and Ruff target unchanged. Regenerated `uv.lock` with `python -m uv lock --python 3.14`; the lock now records the same marker.
4. Updated `tests/conftest.py` so database-dependent tests skip with an actionable message if `pgserver` is absent, unless `TEST_DATABASE_URL` is configured. Other import errors are re-raised rather than hidden.
5. Updated `docs/SETUP.md` and `README.md` to explain interpreter selection, the pgserver version limit, skipped DB tests, and the disposable `TEST_DATABASE_URL` option. Marked D-056 superseded and recorded D-059 in `team/DECISIONS.md`.
6. Temporarily installed `uv==0.12.3` outside the repository. `python -m uv sync --frozen --python 3.14` succeeded and installed 87 packages; `python -m uv lock --check --python 3.14` succeeded. Python 3.14 imports of FastAPI, psycopg, and SQLAlchemy succeeded.
7. Validation on Python 3.14: `pytest -q tests/integration/test_database.py` -> **1 passed, 7 skipped**, as expected without pgserver or `TEST_DATABASE_URL`; `pytest -q tests/contract/test_contract_files.py::test_index_schema` -> **1 passed**; `ruff check tests/conftest.py` -> **passed**.
8. Broader checks exposed existing worktree blockers, not version-specific failures: full `pytest -q` cannot collect because `app/db/session.py` is deleted and `request_settings` is missing from `app.core.settings`; contract tests report **24 passed, 3 failed** due missing API paths/config/jobs in the current contracts; full Ruff reports three import-order errors in existing integration tests. These files were not changed to avoid expanding scope. `langsmith` also emitted its `asyncio.iscoroutinefunction` deprecation warning under 3.14; no dependency version was guessed or changed.
9. Python 3.11–3.13 could not be tested because those interpreters are not installed. Therefore Python 3.14 package installation and database-test skip behavior are verified, but end-to-end app compatibility and complete test-suite success are **not certified** until the unrelated worktree inconsistencies are resolved and the missing interpreters / database test environment are available.
10. Rechecked the official release notes after writing this log: the reviewed 3.12–3.14 releases emphasize removed/deprecated stdlib APIs and, in 3.14, deferred annotation evaluation. The project source scan found no use of the removed APIs listed in those notes; full runtime compatibility still requires the pending interpreter and suite tests above.
11. Cleanup initially could not remove the generated `.venv` because Windows reported a locked `adodbapi/apibase.py`; the first removal attempt left dependencies incomplete. Restored the environment with `python -m pip install --target <TEMP>\fieldserve-uv-bootstrap uv==0.12.3` and `python -m uv sync --frozen --python 3.14`. Rechecked core imports, `python -m uv run --python 3.14 pytest -q tests/integration/test_database.py` (**1 passed, 7 skipped**), `python -m uv run --python 3.14 ruff check tests/conftest.py` (**passed**), and `python -m uv lock --check --python 3.14` (**passed**). Removed the temporary uv bootstrap and retained the now-working project `.venv`.

## Uvicorn startup follow-up — execution log

**Recorded:** 10 Dec 2026, 15:40 IST. Actions below summarize the subsequent startup investigation in order; individual action times were not captured.

1. Restored the tracked `app/db/session.py` from the current branch after the user's approval. Added `request_settings(request)` to return `request.app.state.settings` and an optional `frontend_dist` setting so the app factory and auth router can import together.
2. Synchronized the local C1/C5/C9 2.0.0 contract files with the already-recorded D-049/D-052 and CC-002 decisions: added the knowledge-base routes and ingestion job, replaced obsolete OTP/sign-off operations with review operations, and added the review/estimate config and job definitions. These are local changes only; consumer approval and the contract-first PR/merge gate remain outstanding.
3. Fixed the auth token construction failure observed after startup: `token_response()` already supplied `customer_id` and `engineer_id`, but `Claims` did not accept or serialize them. Added optional identity claims to `Claims`, JWT encoding, and token decoding, with a round-trip test.
4. Removed the production startup requirement for `OTP_HASH_SECRET`. D-034 and D-043 explicitly remove the OTP secret and OTP flow; production still requires `JWT_SECRET` and non-fake adapters.
5. Verified imports and startup on Python 3.14.8:
   - `py -3.14 -m uv run --python 3.14 python -c "from app.main import app; print(app.title); print(len(app.routes))"` -> **passed** (`FieldServe AI`, 25 routes).
   - Launched Uvicorn on `127.0.0.1:8765` and requested `/health` with `curl.exe` -> **HTTP 200**, `{"status":"ok"}`. The smoke-test server was stopped afterward. An initial PowerShell `Invoke-WebRequest` harness reported a false timeout despite Uvicorn logging HTTP 200; the subsequent curl probe confirmed the response.
6. Validation:
   - `py -3.14 -m uv run --python 3.14 pytest -q tests/contract/test_contract_files.py` -> **27 passed**.
   - `py -3.14 -m uv run --python 3.14 pytest -q tests/contract/test_contract_files.py tests/unit/test_startup_guard.py tests/unit/test_auth_flows.py::test_access_tokens_preserve_optional_customer_and_engineer_ids tests/unit/test_skeleton.py::test_health_ok` -> **35 passed**.
   - `py -3.14 -m uv run --python 3.14 pytest -q tests/contract/test_api_contract.py` -> **117 passed, 1 failed**. The remaining `reviewJob` role test's fixture customer has no matching customer ownership data for the work order, so the route returns 403 from its ownership guard; the generic test classifies every 403 as a role refusal.
   - `py -3.14 -m uv run --python 3.14 pytest -q tests/unit/test_auth_flows.py` -> **12 passed, 7 failed**. Remaining failures are in fixture-backed login/customer association, staff credentials, notification identity, and review ownership expectations; they are outside the startup/import fix and remain unresolved.
   - Targeted Ruff checks and `git diff --check` -> **passed**.

**Current outcome:** Local Uvicorn startup and `/health` are verified. This does not certify every auth/review flow or the complete suite; resolve the seven auth-flow fixture mismatches and correct the `reviewJob` contract-test setup before claiming end-to-end feature coverage. Do not commit, push, open, or merge the local contract bundle until required consumer approvals are obtained.

## CI workflow update — execution log

**Decision:** D-060 in `team/DECISIONS.md`. The previous D-059 choice to leave CI on Python 3.11 is superseded for CI; the local `pgserver` limitation remains unchanged.

**Recorded:** 10 Dec 2026, 17:12 IST.

1. Updated `.github/workflows/ci.yml` to run for pull requests and all branch pushes, with a Python 3.11–3.14 matrix, a PostgreSQL 16 + pgvector service for database integration tests, and `uv sync --locked`.
2. Updated `docs/SETUP.md` to distinguish local database-test skips on Python 3.13/3.14 from CI, where the database service runs for every matrix version.
3. Verified `py -3.14 -m uv sync --locked --python 3.14` (**passed**), workflow YAML parsing (**passed**), `git diff --check` (**passed**), `ruff check .` (**passed**), and `scripts/check_contract_versions.py` (**passed**).
4. `pytest --collect-only -q tests/contract/test_api_contract.py` (**118 tests collected**) confirms the pasted `requestSignoff` collection error is gone in the current worktree; the route uses the contract's `requestReview` operation ID.
5. Full local `pytest -q` collected and ran successfully but reported **19 failed, 238 passed, 30 skipped**. Failures include outdated OTP tests and unresolved auth/review fixture expectations already noted above. Therefore this workflow change is not yet a green CI result; fix those test/code mismatches and verify the hosted Python/database matrix before claiming CI passes.
