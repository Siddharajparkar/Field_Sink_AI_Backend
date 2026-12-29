# Backend: Contracts, Prompts, Seed Data, Evaluation, Tests and Team Records

## 1. What this part is, in simple words
Everything that is not "the running code" but keeps the code honest: the **contract** (the agreed list of API calls), the **prompts** (text given to the AI), the **seed data** (sample world), the **evaluation sets**, the **tests**, the **state rules** and the **team's change records**.

## 2. Diagram: how the pieces check each other
```mermaid
flowchart LR
  C["contracts/openapi/fieldserve.v1.yaml (v2.2.0)"] --> BE["Backend routes: operationId, x-roles"]
  C --> GEN["Frontend: npm run gen:api, typed client"]
  C --> TST["tests/contract: routes match contract"]
  J["contracts/jobs.yaml"] --> Q["enqueue validates payloads"]
  M["contracts/mcp/*.json"] --> MS["MCP servers"]
  S["spec/states.yaml"] --> SM["ticket state machine"]
  P["prompts/*"] --> AG["agents load text, no code change"]
  F["fixtures/*.json + fixtures/seed"] --> SD["scripts/seed to database; mock mode of frontend"]
  E["eval/*.json"] --> EV["retrieval_check, eval_answers"]
  CL["team/CONTRACT_LOG.md, DECISIONS.md"] --> HUM["people"]
```

## 3. Contracts (`contracts/`)
| File | Content |
|---|---|
| `openapi/fieldserve.v1.yaml` | the API: version 2.2.0, 94 `operationId`s, a role list per operation (`x-roles`) used by `contract_roles()` and `guard()` to protect routes |
| `jobs.yaml` | contract C9: job types and their payload schemas; also the webhook `ticket.created` and its signature |
| `mcp/sms-mcp.json`, `knowledge-mcp.json`, `calculator-mcp.json` | tool names and inputs for the MCP servers |
| `kb_chunks.md`, `index_schema.json` | the shape of knowledge chunks and the search index |
| `VERSION` | contract version, compared by `scripts/check_contract_versions.py` |
The frontend keeps a copy of the openapi file (LF line endings). Any API change = edit the backend YAML, copy, `npm run gen:api`, add a line to `team/CONTRACT_LOG.md` (last entry CC-057).

## 4. Prompts (`prompts/`)
Loaded by `app/core/prompts.py`. Folders: `assist`, `copilot` (`answer.md`, `cited_answer.v1.txt`, `sufficiency.v1.txt`, `vision_extract.v1.txt`), `dispatch`, `eval` (`faithfulness.v1.txt`), `intake`, `retrieval` (`query_rewrite.v1.txt`, `rerank.v1.txt`), `rework`, `scope`, `triage` (`diagnose.md`, `estimate.md`). A prompt can be changed without touching Python. The run row stores `prompt_version`.

## 5. State rules (`spec/states.yaml`)
Contract C4 v2.2.0: initial state `new`, terminal `closed` and `cancelled`. It lists every allowed move; the ticket service refuses any other (see the Tickets document).

## 6. Seed and fixtures
- `fixtures/*.json` (assets, contacts, customers, engineers, fault_codes, kb_chunks, product_models, resolved_cases, roles, safety_prompts, tickets, users, work_orders) drive endpoint answers without a database, the frontend mock mode and tests.
- `fixtures/seed/` (attachments, catalogue, engineers, installed_base, tickets_labelled, work_orders_history) is loaded into PostgreSQL by `scripts/seed`. Idempotent: a second run touches no row; rows are never deleted.
- `fixtures/safety_prompts.json`: 10 unsafe and 5 benign prompts the guard must refuse or allow (`scripts/seed/seed_safety.py` checks the set).

## 7. Evaluation (`eval/`, `docs/EVALUATION.md`)
`eval/ticket_ground_truth.json` holds held-out questions (split dev or test) with the right document; `eval/retrieval_report.json` is a saved report. `retrieval_check.py` measures whether the right document is found and its rank (rules reranker moved "right document in top 3" from 60% to 85%, per the registry note). `eval_answers.py` judges whether answers are built from the sources, about two model calls per question. `answer_quality.tracked` reads the verifier's own trace rows.

## 8. Tests (`tests/`)
Folders: `contract` (routes match the contract; role access), `unit` (44 files), `integration` (58 files, real database), `graphs` (intake, assist, copilot fix path, triage, tracing), `images`, `drills` (change drills), `seed`, `smoke` (real Azure, opt-in with `AZURE_SMOKE`). `conftest.py` and `support.py` give a built-in PostgreSQL. Run: `uv run pytest -q` (about 16 to 19 minutes). Lint: `uv run ruff check .`.
**Known state at the last full run:** 1386 passed, 5 skipped, 7 failed. All 7 are in `tests/integration/test_settle_and_ingest.py`: the ingestion CLI in the sibling folder has no `add` command.

## 9. Team records (`team/`, `docs/`)
`CONTRACT_LOG.md` (every API change), `DECISIONS.md`, `SSOT.md`, `CHANGELOG.md`, `MERGE_ORDER.md`, `STATUS_REPORT_2026-12-15.md`, `TASK_720_LOG.md`. `docs/` has ARCHITECTURE, CONNECTIVITY, END_TO_END_WORKFLOW, EVALUATION, FASTPATH, FOUNDATION, FRONTEND_INTEGRATION, HOSTING, PRIVACY, RETRIEVAL_DESIGN, RLS, SERVICE_SYSTEM, SETUP, STATUS, TESTING and `docs/plan/` (master plan and member guides). `docs/adr/` is empty.

## 10. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Route added without contract entry | test fails | `tests/contract/test_api_contract.py` |
| Role missing on an operation | access test fails | `tests/contract/test_role_access.py` |
| Backend and frontend contract differ | `npm run check:api` fails | frontend |
| Job payload wrong | refused at enqueue | `jobs.yaml` validation |
| Fixture column the migration lacks | loader reads columns from the live table | `scripts/seed/loader.py` |
| Safety prompts set broken | exit code 1 | `seed_safety.py` |
