# Testing

Everything below was run on 28 December 2026 unless it says otherwise.

## 1. Automatic tests (no Azure, no secrets)

| Where | Command | Covers | Result |
|---|---|---|---|
| Backend | `uv run ruff check .` | style and imports | clean |
| Backend | `uv run pytest -q` | 1,383 tests: unit, API, database (a real PostgreSQL is started for each), graphs, contract, seed, drills; about 16 minutes | all pass |
| Backend | `uv run pytest tests/integration/test_ticket_view_fixes.py -q` | person, company and site on tickets; no engineer on an offered ticket; "Fixed before" fallback; set-up and travel time | 5 tests |
| Backend | `uv run pytest tests/integration/test_engineer_qualifications.py -q` | seed, backfill of qualifications and of the engineer of each earlier repair | 3 tests |
| Frontend | `npm run lint`, `npm run typecheck`, `npm run check:api` | code style, types, the generated client matches the contract | clean |
| Frontend | `npm test` | 346 unit and screen tests (mock data) | all pass |
| Frontend | `npm run build` | production build | builds |
| Frontend | `npm run test:e2e` (set `CI=1` as the CI does) | 29 browser tests in mock mode; the tests that need a real backend are skipped | all pass |

The CI of each repository runs exactly these steps on every pull request. The backend CI also checks the contract version
(`scripts/check_contract_versions.py`).

## 2. Against the real backend (no Azure)

```powershell
$env:SEED_DEMO_PASSWORD = "<any password for this test>"
$env:FIELDSERVE_DB_DIR = "C:\temp\fs-test-db"     # a new folder
$env:PORT = "8892"
uv run python -m app
```

Then the frontend browser tests against it, from the frontend folder:

```powershell
$env:SMOKE_PROXY_TARGET = "http://localhost:8892"
$env:REAL_API_PASSWORD = "<the same password>"
npx playwright test
```

## 3. Against the real Azure services

Needs `az login` and access to the Key Vault ([CONNECTIVITY.md](CONNECTIVITY.md)).

| Check | Command |
|---|---|
| Every service answers (model, embeddings, safety, vision, storage) | `uv run python -m scripts.azure_check` |
| Pictures through Vision and Content Safety | `uv run python -m scripts.vision_check` |
| Every backend feature used like a person would | `uv run python -m scripts.e2e_real_azure` |
| Search quality of the held-out questions | `uv run python scripts/retrieval_check.py` |
| Answers are built from the retrieved passages | `uv run python scripts/eval_answers.py` |
| The 120-day refresh (real PostgreSQL: ranking, replaced marks, the daily job, batch, off switch, migration 0021 up and down) | `uv run pytest tests/integration/test_learning_refresh.py` |
| MCP servers and the learning loop on a running backend | `uv run python -m scripts.audit_mcp_learning` (29 checks) |
| One ticket through the whole job, real logins | `uv run python scripts/walkthrough.py` (backend started by `scripts/local_demo.py`) |
| First setup and re-run with real services | start `uv run python -m scripts.run_local_azure` on a new `FIELDSERVE_DB_DIR`; stop it; empty `svc.work_orders_history.engineer_id`; start it again on the same folder; every repair shows an engineer (this is how the 28 December backfill was verified) |

Real-Azure runs use an empty `CORPUS_DIR` unless you want to wait for the document embedding. Search with the real
embeddings over the full corpus has therefore not been re-tested since the corpus changed.

## 4. Manual checks by role (after any release)

| Role | Check |
|---|---|
| Customer | chat creates a ticket; the ticket's Activity lists only Ticket created, Ticket allocation in progress, Status: Accepted, Status: Scheduled |
| Lead | board lane **Allocation in progress** holds only tickets nobody accepted, each showing "Offered to ..." or "Waiting for an engineer"; cards show person, company and site; Ticket 360 shows the same |
| Lead | Knowledge has two tabs at the top, **Knowledge base** and **Self learning** (also `/lead/knowledge?view=self-learning`); the second shows the pipeline, waiting fixes with Approve and Reject, learned fixes, the fast path and the state legend; approving updates the counts |
| Engineer | job shows the customer, company and site; repair time reads like "18 min" or "1 h 30 min"; set-up and travel time and distance show; Activity has no "taken" or "broadcast" lines and keeps Status: Accepted; "Fixed before" names an engineer |

## 5. Not tested

The three optional Azure adapters (email, service system, AI Search), passkeys on real Windows Hello, a real phone, and
load. Migration 0020 on the shared Azure database (take a backup first).
