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
