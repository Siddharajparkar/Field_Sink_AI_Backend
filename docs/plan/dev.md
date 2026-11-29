# FieldServe AI: how we build it (dev.md)

**Owner:** M1 Siddharaj. **Deadline:** Sun 6 Dec 2026. **Written:** Mon 30 Nov 2026, after Phase 0 (backend).
This is the one page that tells **every person which phase they are in and exactly what to do, where, and how**.
Each person's own guide (`GUIDE_M1` to `GUIDE_M5`, same folder) carries the same task list. The task tables below are
**copied from the guides by a program**, so they are the same. If this file and a guide ever differ, tell M1 the same day.

Sources: `FieldServe_Master_Plan.md` (Parts 1 to 7), `FIELDSERVE_FOLDER_STRUCTURE_FINAL.md`, the five guides, `team/SSOT.md`.

## Contents
1. Phase 0: where we are
2. The phases and what finishes each one
3. Who is in which phase
4. Working method for everybody (end to end)
5. Backend cheat sheet: where code goes and how to add things
6. M1 Siddharaj
7. M2 Gauri
8. M3 Fatema
9. M4 Priyanshu
10. M5 Deepali
11. Integration days, freeze and demo
12. Where the guides and the plan differ from what was built

---

## 1. Phase 0: where we are
Phase 0 is M1's work on Sun 29 Nov. It builds the base so nobody waits on anyone. Checked against Part 4.3 of the plan.

**Backend (`fieldserve-backend`): built and tested. 252 tests pass, `ruff` is clean.**
| Item (plan) | State |
|---|---|
| B1 folder structure, one README per module | Done (`docs/plan/FIELDSERVE_FOLDER_STRUCTURE_FINAL.md` section 1) |
| B2 FastAPI app, settings, JSON logs, RFC 7807 errors, `/health` | Done |
| B3, B4 database roles, schemas, one migration with every table | Done: `scripts/db_init.py`, migration `0001` (58 tables). Tested on a scratch Postgres. **Not yet run on the shared database** (it does not exist yet) |
| B5 config service | Done: typed, bounded, versioned, audited, reloads within 60 s |
| B6 ports and Fake adapters | Done for all 8 ports. Azure adapters built for Blob, OpenAI chat and embeddings (unit-tested with stub clients, **not yet against real Azure**) |
| B7 OTP service | Done: random code, only a hash stored, length 6 |
| B8 startup guard | Done: production refuses any Fake or mock adapter and missing secrets |
| B9, B10 endpoints from fixtures, dev login | Done: all 59 contract operations answer, roles come from the contract file. Phone and email login with a one-time code works |
| B11, B12 graph shells, MCP stubs, worker | Done |
| B13 tests and CI | Done: unit, integration, contract, graphs, drills; `.github/workflows/ci.yml` |
| B14, B15 fixtures and contracts | Done (C1 to C5, C7, C9). **C4 states and the sms-mcp tool names are a DRAFT** |
| B16 README and `.env.example` | Done |
| B17 extension points, six change drills | Done: drills (a) to (d) and (f) pass with no foundation file changed; (e) is a frontend drill |

**Still to finish before the tag `phase0-v1` (M1):**
1. Frontend base F1 to F9 (separate repo) and the minimal ingestion repo.
2. First commit and push of the backend; protect `main` on all repos ("Require review from Code Owners" on); tag `phase0-v1`; send the hand-off message (Part 4.5).
3. Run `scripts/db_init.py`, then `alembic upgrade head`, then `scripts/setup_checkpointer.py` on the shared Postgres once it exists (README, section "When the shared Postgres exists").
4. Decide D-025 (PyJWT, token lifetimes 15 min and 7 days) and D-026 (draft states and tool names) in `team/DECISIONS.md`.
5. Fill `team/SSOT.md` section 8 (Azure names) and the private contact note.

Nobody starts Day 1 tasks until the tag exists and the hand-off message is sent. After that every person works from this file and their own guide.

---

## 2. The phases and what finishes each one
| Phase | Dates | Goal | Gate (everything below is true) |
|---|---|---|---|
| **0** | Sun 29 Nov | M1 builds the base | Part 4.3: tag `phase0-v1`, CI green, contracts and fixtures in the repos |
| **1** Build on the contracts | Mon 30 Nov, Tue 1 Dec | Everyone builds against contracts and fixtures. Azure ready. Ingestion starts | Day 1 and 2 tasks Done and merged; Azure names in SSOT section 8; expanded fixtures merged; seed loaded and mock service API answers; ingestion repo split with the index adapter; no contract PR open; everyone posted a 2-minute "what I built" |
| **2** Core modules real | Wed 2 Dec, Thu 3 Dec | Login, seeds, mock service system, webhook, Triage, Intake, approvals, Copilot endpoint, chat and lead screens | Day 3 and 4 tasks Done; **Integration Day 1, Thu 3 Dec 15:00 to 18:00**, result in SSOT section 10; failed steps have owner and time in section 11; no migration waiting; M1 notes the backup time |
| **3** Full flow wired | Fri 4 Dec, Sat 5 Dec | Real index, cited answers, finish and sign-off, learning starts, offline basics | Day 5 and 6 tasks Done; **Integration Day 2, Sat 5 Dec**, from a clean pull on two laptops; real index loaded (FSA-546); bugs have owners. After 18:00 only bug fixes and Day 7 tasks |
| **4** Fix, freeze, demo | Sun 6 Dec | Fix bugs, freeze, rehearse, demo | 12:00 code freeze; 14:00 rehearsal of all scenarios; 17:00 M1 tags `release-6dec` and writes the final status |
| After 6 Dec | Mon 7 Dec to Wed 16 Dec | Rest of the scope, same order | Each guide lists its remaining tasks by date |

**Every day:** 09:30 stand-up, 09:40 pull `main`, 13:30 pull again, 18:00 merge window closes, 18:30 end-of-day update, 18:45 M1 posts `MAIN GREEN` or `MAIN RED <why>`.

---

## 3. Who is in which phase
Everyone is in every phase from Phase 1 on; what changes is the work. M1 alone is in Phase 0.


| Person | Phase 0 | Phase 1 (Day 1 to 2) | Phase 2 (Day 3 to 4) | Phase 3 (Day 5 to 6) | Phase 4 (Day 7) | After 6 Dec |
|---|---|---|---|---|---|---|
| M1 Siddharaj | Builds the whole base | 12 SP, 6 tasks | 12 SP, 7 tasks | 12 SP, 6 tasks | 6 SP, 4 tasks | 49 SP, 29 tasks |
| M2 Gauri | Waits for the tag | 14 SP, 7 tasks | 14 SP, 7 tasks | 14 SP, 7 tasks | 7 SP, 3 tasks | 45 SP, 26 tasks |
| M3 Fatema | Waits for the tag | 14 SP, 8 tasks | 14 SP, 7 tasks | 14 SP, 6 tasks | 7 SP, 4 tasks | 48 SP, 27 tasks |
| M4 Priyanshu | Waits for the tag | 14 SP, 7 tasks | 14 SP, 6 tasks | 14 SP, 6 tasks | 7 SP, 3 tasks | 34 SP, 19 tasks |
| M5 Deepali | Waits for the tag | 14 SP, 6 tasks | 14 SP, 9 tasks | 14 SP, 9 tasks | 7 SP, 3 tasks | 48 SP, 23 tasks |

What each person is doing in each phase, in one line:

| Person | Phase 1 | Phase 2 | Phase 3 | Phase 4 |
|---|---|---|---|---|
| M1 | Ingestion repo, loader, parser, index adapter, acceptance targets | Chunker, embedder, upserter; hybrid retrieval; Copilot fix path | Provider adapters, cited answers, ACL tagging, knowledge MCP, bulk ingest | Retrieval design, query rewrite and re-check, learn trigger |
| M2 | Auth, sms-mcp schemas, svc schema and seeds, mock SMS API | Tool Gateway, approvals, config service, threshold limit, audit, Settle, sign-off OTP | Backend CI/CD, settings, reopen logic, MCP client, sms-mcp server, config values | Undo, SMS client port, policy rules as data |
| M3 | Job queue, graph state and tracer, notes and visit log, RBAC, notifications, Copilot API | Webhook, corpus handover, state machine, Triage nodes, assign engineer, threshold router | Diagnose, policy module, safety guard, Ticket 360 API, customer sign-up, self-healing design | Estimator, approval timers, Copilot intents, action proposals |
| M4 | Engineer jobs and visit pack, Finish wizard, approvals queue, design system, live status, upload widget | Copilot UI, wireframes, runtime config, admin, customer chat, SSE hook | Lead board, PWA offline shell, device tests, frontend tests, local drafts | Metric tiles, after-photo capture, sync engine |
| M5 | Azure, catalogue, installed base, 300 work orders, labelled tickets | Email domain, engineers, customer APIs, Intake graph, severity, eval design | Language mirroring, release checklist, privacy design, vision checks, held-out eval, runbook, duplicates | Observability, eval harness, upload API |

---

## 4. Working method for everybody (end to end)
**Before you start any task:** read its row in your section below (what, where, done-when, needs). If it "needs" another person's task, use fixtures until their `HANDOVER` arrives. Never wait idle.

**The loop for one task (backend):**
```
git checkout main
git pull
git checkout -b feature/FSA-123-short-name        # one branch per task
uv sync --frozen                                   # only when pyproject.toml or uv.lock changed
# ... write the code in YOUR folder, plus a test ...
uv run ruff check .
uv run pytest -q
git add <your files>
git commit -m "FSA-123: what changed"
git push -u origin feature/FSA-123-short-name      # open a pull request with the template
```
Frontend: the same loop with the commands in the frontend README (install, lint, type-check, test, build).

**A task is Done only when all of these are true (Part 2.5):**
1. Its "Done when" check in your row passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. One teammate who is **not** the author approved the pull request and you merged it (reviewer answers within 2 hours).
4. README or docs updated if how something is used changed.
5. Your row is added to `team/CHANGELOG.md` (only your own row, at the end).
6. The task is set to Done in `team/SSOT.md` section 6.
7. If anyone depends on it, you posted `HANDOVER FSA-123 merged. Use: <one line>. Contract change: none.` The receiver answers `GOT IT` or `PROBLEM <what>` within 2 hours.

**Blocked?** Within 30 minutes post `BLOCKED FSA-<n> by <who or what>. I need <what> by <time>.` The person named answers within 1 hour; M1 decides within 2 hours. Meanwhile switch to fixtures or mock mode or take the next task. Write it in SSOT section 11.

**Rules that never bend:**
- One owner per folder (SSOT section 2, `.github/CODEOWNERS`). Need a change in someone else's folder? Open a pull request and ask the owner to review.
- **Foundation paths** (`docs/FOUNDATION.md`): only M1. Need one changed? Post `FOUNDATION CHANGE: what, why`. M1 answers within 2 hours. Domain work never waits: use the registry, a Fake or a stub.
- **Contracts** change only by Part 6.4: own pull request, labelled `contract`, announce first with `CONTRACT CHANGE <ID>: what, why, who is affected`, merge the contract before the code. A new endpoint must be added to `contracts/openapi/fieldserve.v1.yaml` first: the contract test fails on any route that is not in the file and on any file entry that is not built.
- **Migrations** (shared database, Part 3.4): new file at the end of the chain, never edit an older one; pull `main` right before you create it; apply only from an up-to-date `main` with Alembic, then post `MIGRATED <revision>`. Never drop or delete what you did not create. Seeds are idempotent. Test rows start with `[T-<your initials>]`; automated tests use `test_` ids or a rolled-back transaction.
- **New package** (`pyproject.toml`, `package.json`): only with M1's approval, logged in `team/DECISIONS.md`. Never regenerate a whole lock file.
- **No shell scripts** (`.sh`, `.bat`, `.ps1`, Makefile): Python or Node programs only. Workflow files: one tool call per `run` line.
- **No vectors in Postgres.** **No fixed one-time code anywhere.** No hard-coded business numbers or messages: use `config/registry.yaml` and templates. Mocks only in dev; production refuses them.
- **Never commit** secrets, `.env`, keys, or real customer, phone or email data. The repo holds placeholders only.
- Never force-push `main`. Pull `main` at 09:40 and 13:30 and merge it into your branch before you open a pull request.

---

## 5. Backend cheat sheet: where code goes and how to add things
Run it: `uv sync --frozen`, `uv run pytest -q`, `uv run uvicorn app.main:app --reload`, open `/health` and `/docs`.
Dev and test run on fixtures and Fake adapters; with no `DATABASE_URL` the config, OTP and audit stores are in memory.

| To add | Do (no foundation edit) | Test it with |
|---|---|---|
| Endpoint | Add it to `contracts/openapi/fieldserve.v1.yaml` first (contract PR). Then the route in your module's `router.py`, with `dependencies=guard("<operationId>")` so roles come from the contract | `uv run pytest -q tests/contract` |
| Module | Folder `app/modules/<name>/` with `router.py` (found by folder name) and a README | contract and skeleton tests |
| Config value | One entry in `config/registry.yaml` (type, bounds, default, owner). Read it with `get_config_service().get("key")` | `tests/unit/test_config_service.py` as a model |
| Outside service | One file `app/providers/<port>/<name>.py` with `IS_FAKE` and `create()`; select with `ADAPTERS__<PORT>=<name>` | `tests/unit/test_ports.py` |
| Graph | Folder under `app/modules/agents/graphs/` with `graph.py` (`build(llm, checkpointer=None)`) and one line in `app/modules/agents/registry.py` | `tests/graphs` with `FakeLLM` |
| MCP server | Folder under `app/modules/mcp/servers/` with `server.py` (`build()`) and one line in `app/modules/mcp/registry.py`; tool names must match `contracts/mcp/*.json` | `tests/unit/test_mcp_stubs.py` |
| Job type | Handler `app/jobs/handlers/<type>.py` with `handle(payload)` plus one entry in `contracts/jobs.yaml` | `tests/integration/test_jobs_and_checkpointer.py` |
| Table | New migration at the end of the chain (`app/db/migrations/versions/`), with upgrade and downgrade | `tests/integration/test_database.py` (every table needs a primary key, no foreign key across schemas, no vector column) |
| Role | A row in the role data (`fixtures/roles.json` now, `app.roles` later) plus an entry in the endpoint's `x-roles` in the contract | `tests/unit/test_auth_flows.py` |
| Ticket state | Edit `spec/states.yaml` (contract C4; M3, M2, M4, M1 approve) | `tests/contract/test_contract_files.py` |

**Shared services you call (foundation, built in Phase 0):**
- Config: `from app.core.deps import get_config_service` (`get`, `require`, `set`). Audit: `get_audit_writer()`. OTP: `get_otp_service()` (`issue`, `verify`, `verify_latest`). Ports: `from app.providers import registry; registry.get_adapter("llm")`.
- Roles on a route: `guard("<operationId>")` from `app.core.contract`. Current user: the claims returned by `contract_roles(...)` (`sub`, `role`, `name`).
- Page lists with `paginate(items, limit, cursor)` from `app.core.fixtures`; errors are `raise HTTPException(status, "message")` (becomes RFC 7807).
- Agents never write SQL: modules expose Python functions in `service.py`; other modules call those, never another module's tables.

**Phone and email login:** `POST /api/v1/auth/otp/request` then `/auth/otp/verify`. Delivery goes through the OTP-delivery port: Fake in dev (the code is printed in the backend window as `FAKE OTP for <identifier>`; in tests read it with `registry.get_adapter("otp_delivery").last_code(identifier)`), an email adapter on the Azure test domain later, an SMS adapter when a provider is chosen (D-020). One file plus one config value.

**Browser access (CORS):** the backend allows the Vite dev server (`http://localhost:5173` and `http://127.0.0.1:5173`) with cookies. For any other address start the backend with `CORS_ORIGINS=["https://your-address"]`. Production allows nothing unless `CORS_ORIGINS` is set.

**Set-up for a new person, step by step:** the root `README.md` (install tools, clone, run the backend, take the contracts into the frontend, run both together).

---


## 6. M1 Siddharaj

**Your guide:** `GUIDE_M1_Siddharaj.md`. **Your tasks:** 52, 91 SP. **Planned by 6 Dec:** 42 SP.

**Scope.** Lead and integrator. After Phase 0: the whole **ingestion repo**, **retrieval** (hybrid search, knowledge MCP server, citations), the **learning loop** and **self-healing logic**, the contracts, the SSOT, the integration days and the demo.

**You own.** Ingestion repo (everything). Backend: `app/modules/retrieval/`, `app/modules/learning/`, `app/modules/feedback/`, `app/modules/mcp/servers/knowledge/`, `contracts/index_schema.json`, `contracts/openapi/` (until Phase 0 ends), `app/providers/*/interface.py`, **all foundation paths** (`docs/FOUNDATION.md`), `team/`.

**Start here.**
1. Phase 0 leftovers (section 1 of this file): frontend base (F1 to F9), the ingestion repo base, answer open decisions D-025 and D-026, push, protect `main`, tag `phase0-v1`, send the hand-off message.
2. Day 1 tasks 524, 540, 541 (tables below). The ingestion repo has `contracts/index_schema.json` as the **source of truth**; the backend holds a pinned read-only copy (`contracts/index_schema.json`). Change it only by Part 6.4.
3. Retrieval, the knowledge MCP server and the learning loop live in the backend modules you own. Replace the stub in `app/modules/mcp/servers/knowledge/server.py` (tool names and inputs must keep matching `contracts/mcp/knowledge-mcp.json`; `tests/unit/test_mcp_stubs.py` checks it).
4. The real VectorStore and Embedder adapters go in `app/providers/vectorstore/azure.py` (the Embedder one exists). Azure AI Search needs an SDK package: you approve it yourself and log it in `team/DECISIONS.md`.
5. Every day: 09:30 stand-up, review contract and migration PRs, 18:45 `MAIN GREEN` or `MAIN RED`.

**Your tests.** `uv run pytest -q` (backend), `pytest` in the ingestion repo. First-run check: guide section 8.


### 6.1 Phase 1: Build against the contracts (Mon 30 Nov to Tue 1 Dec): 12 SP


**Day 1: Mon 30 Nov**, 6 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 524 | 2 | A | Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS; shared contracts (index schema, OpenAPI) | backend: see module in SSOT | Three repos exist with README, CI stub and owners |  | the backend repo has the final folder structure, CODEOWNERS (all five handles), the pull request template, CI and every contract file. Left: create the two other repos with README, CI stub and owners, and copy the contracts in. |
| 540 | 2 | A | Ingestion repo bootstrap: package layout, config, CLI (ingest run), Dockerfile, lint + test CI, Fake providers | ingestion: repo root, ingest/cli.py, ingest/config.py | ingest run --dry-run works locally with fakes | After your own: 524 | the ingestion repo base is only README, `contracts/index_schema.json`, CI placeholder and folder list. Left: package layout, config, CLI, lint and test CI, Fake providers. A Dockerfile is not needed on laptops (D-017); the deploy Dockerfile is task 600. |
| 541 | 2 | A | Source loader: read corpus from Blob / local folder, manifest per document (doc_id, product_id, acl_role, version) | ingestion: ingest/loaders | Every corpus file appears once in the manifest with its ACL role | Depends: use fixtures until 155 (M3, Day 3) After your own: 540 |  |

**Day 2: Tue 1 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 165 | 2 | A | Ingestion repo: VectorStore interface + Azure AI Search index (fieldserve-kb) + FakeVectorStore; index schema is the contract shared with the backend | ingestion: ingest/providers | Index created from code; search via interface works with Fake and Azure | Depends: needs 101 (M5, Day 1) | the backend has the VectorStore port (`app/providers/vectorstore/interface.py`) and an in-memory `FakeVectorStore`. Left: the ingestion copy of the interface and the Azure AI Search adapter (`azure.py` is a stub; the SDK needs your approval, log it in `team/DECISIONS.md`). |
| 542 | 3 | A | Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes | ingestion: ingest/parsers | Every section has a stable section_ref; sample of 10 sections checked by hand | After your own: 541 | nothing yet: the ingestion repo has no code. |
| 676 | 1 | B | Acceptance criteria with the manager: measurable targets (diagnosis accuracy on the real-engineer set, auto-triage rate, safety refusals) and the demo scenarios | docs/ (one-page note in the repo) | Targets and scenarios signed off |  |  |

### 6.2 Phase 2: Core modules real, first joined run (Wed 2 Dec to Thu 3 Dec): 12 SP


**Day 3: Wed 2 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 543 | 2 | A | Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL) | ingestion: ingest/chunking | No chunk crosses a section; overlap verified by test | After your own: 542 |  |
| 544 | 2 | A | Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake embedder for tests | ingestion: ingest/embedding | Run with Azure and with Fake gives the same chunk ids | After your own: 543, 165 |  |
| 545 | 2 | A | Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register kb.documents and an ingest run record | ingestion: ingest/store | Running twice changes nothing; stale chunks removed on re-run | After your own: 544, 165 |  |

**Day 4: Thu 3 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 162 | 2 | A | Hybrid retrieval via Azure AI Search: one request = BM25 + vector + ACL filter, native RRF; Postgres re-check of doc_id; computed confidence inputs | backend: app/modules/retrieval | Top-4 contains the gold section for ≥ 90 % of the 40 dev Q&A; restricted docs never returned to the wrong role | After your own: 545 | `app/modules/retrieval/router.py` serves `/kb/documents`, `/kb/sections/{chunk_id}` and `/kb/retrieval-logs` from the fixture chunks. Keep those response shapes (contract C1); the `Embedder` and `VectorStore` ports and their Fakes exist. |
| 164 | 1 | A | Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved cases from the KB through hybrid search | backend: app/modules/retrieval | Returns ≥ 3 similar closed WOs for a seeded fault | Depends: needs 154 (M5, Day 2) | `similar_work_orders` exists in the knowledge MCP stub and answers from `fixtures/resolved_cases.json`. |
| 182 | 1 | A | Copilot vision_extract for error-screen / label photos (attachment_id) | backend: app/modules/agents/graphs/copilot | Error code read correctly on sample photos | Depends: needs 156 (M5, Day 2) |  |
| 183 | 2 | A | Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source | backend: app/modules/agents/graphs/copilot + app/modules/retrieval | Out-of-corpus question → explicit “no reliable source” | After your own: 162 | the knowledge MCP stub (`app/modules/mcp/servers/knowledge/server.py`) and its contract (`contracts/mcp/knowledge-mcp.json`) exist; `tests/unit/test_mcp_stubs.py` checks names and inputs. The copilot graph is a shell in `app/modules/agents/graphs/copilot/`. |

### 6.3 Phase 3: Full flow wired, second joined run (Fri 4 Dec to Sat 5 Dec): 12 SP


**Day 5: Fri 4 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 166 | 2 | A | Provider adapters (LLM, Embedder, VectorStore, Guard, Notifier, OTP delivery, Blob) + 10 s timeout / 3-failure switch + /healthz + degraded flag | backend: app/providers (adapters) and ingestion: ingest/providers | /healthz shows active providers; degraded banner appears when one is down | After your own: 165 | Fake adapters exist for all 8 ports; Azure adapters exist for Blob, OpenAI chat and embeddings (tested with stub clients only, not against real Azure). The plan's `Mailer` is the `Notifier` and `OtpDelivery` ports. Left: Azure VectorStore, Guard, Notifier and OtpDelivery adapters, the 10 s timeout and 3-failure switch, `/healthz`, the degraded flag. |
| 184 | 3 | A | Copilot cited_answer with [S#] citations + verifier + canary scan | backend: app/modules/agents/graphs/copilot + app/modules/retrieval | Zero unverifiable citations on 40-question set | After your own: 183 |  |
| 549 | 1 | A | ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in restricted bulletins | ingestion: ingest/tagging | Leakage canary never appears in a customer-role search | After your own: 543 | chunk fields `acl_role`, `product_id`, `doc_type` are in `contracts/index_schema.json` and the fixture chunks. |

**Day 6: Sat 5 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 393 | 2 | A | knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry | backend: app/modules/mcp/servers/knowledge | Uncertified token never receives restricted chunks | After your own: 162 | the stub server answers the four tools from the fixtures and is mounted at `/mcp/knowledge/mcp` in dev and test only. Replace the stub; keep the tool names and inputs (contract test). |
| 523 | 2 | A | Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and continuous learning flow with the duplicate rule (fingerprint + semantic threshold) | docs/ (design note in the ingestion repo) | Flow diagram + duplicate-rule decision table agreed with Fatema and Gauri |  |  |
| 546 | 2 | A | Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolved cases into dev; validation report (counts, orphans, 10 spot searches) | ingestion: ingest/pipeline.py (run once, result in reports/) | Report shows 0 orphans and the 10 spot searches return the right section | Depends: needs 154 (M5, Day 2) After your own: 545 |  |

### 6.4 Phase 4: Fix, freeze, demo (Sun 6 Dec): 6 SP


**Day 7: Sun 6 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 522 | 2 | B | Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF), top-8 to top-4, citations, confidence formula | docs/ (design note) | One page per step with inputs, outputs and failure path |  |  |
| 550 | 2 | A | Query rewrite + embed query + Postgres re-check that each hit is still an active document the role may read | backend: app/modules/retrieval | A document deactivated in Postgres never reaches the answer | After your own: 162, 166 |  |
| 560 | 1 | B | Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks it up (retries, dead-letter) | backend: app/modules/learning | Closing a work order enqueues exactly one learn_case job | Depends: needs 193 (M2, Day 4); needs 116 (M3, Day 1) | job type `learn_case` is in `contracts/jobs.yaml` with a stub handler (`app/jobs/handlers/learn_case.py`); the queue and worker are built (`app/jobs/runner.py`). |
| 612 | 1 | B | Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow comparison | docs/ (one-page note in the repo) | Decision table for hit / miss / blocked | After your own: 522 |  |

### 6.5 After 6 Dec: the rest of the scope: 49 SP


**Day 8: Mon 7 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 547 | 1 | B | Incremental re-ingest: only changed documents (content hash), single-document mode used by the KB admin re-ingest button | ingestion: ingest/pipeline.py | Changed document re-indexed in under 1 min; unchanged documents skipped |  |
| 561 | 2 | B | Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix steps, parts, hours) with personal data removed | backend: app/modules/learning | Summary passes schema validation; no names, phones or emails in the text |  |
| 562 | 1 | B | Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same fingerprint means the case is NOT ingested again | backend: app/modules/learning | Second identical case is skipped; fingerprint stored with the existing entry |  |
| 563 | 2 | B | Semantic near-duplicate check: embed the case, search resolved cases of the same model + fault code; similarity at or above the threshold (default 0.92, admin-tunable)... | backend: app/modules/learning | A reworded copy of an existing case is detected as duplicate |  |

**Day 9: Tue 8 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 600 | 2 | B | Ingestion repo CI/CD: build image, push to ACR, run as an on-demand Container Apps Job | ingestion: .github/workflows | Merge to main builds the job; a manual run starts from the portal or CLI |  |
| 630 | 2 | B | Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top 2 alternatives + success rate shown | backend: app/modules/retrieval/fastpath | Wrong-fault-code case is not returned as the answer |  |
| 631 | 2 | B | Fast path tier 2: one vector search over active (gate-passed) resolved cases only, threshold and gate (active, good record, no failure flag) | backend: app/modules/retrieval/fastpath | Unapproved or failed cases never come back |  |

**Day 10: Wed 9 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 601 | 1 | B | Run the initial bulk ingestion on the deployed environment and smoke-test retrieval | ingestion: jobs/ + Azure (record result in SSOT) | Deployed API answers 5 sample questions with citations |  |
| 624 | 2 | B | reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied cause and fix; lesson without engineer facts is held, never published | backend: app/jobs + app/modules/feedback | Lesson matches the engineer text; invented cause is rejected by the check | job type `reflect_failure` is in `contracts/jobs.yaml` with a stub handler. |
| 625 | 2 | B | Entry scoring: success / failure counts, caution flag after 1 attributed failure, demotion only after repeated failures, confidence penalty | backend: app/modules/feedback | One failure never demotes a good fix |  |
| 628 | 1 | B | Retrieval returns worked AND failed cases and exposes an "already tried" block to the graphs | backend: app/modules/retrieval | Failed entry appears with its failure note |  |

**Day 11: Thu 10 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 632 | 2 | B | Staleness: cases store source document versions; a changed document marks them stale; automatic re-validation job | backend: app/modules/retrieval/fastpath | Updated bulletin makes dependent cases stale within one run |  |
| 633 | 2 | B | Shadow mode: run full RAG in the background for fast-path hits, compare and log disagreement and timings | backend: app/modules/retrieval/fastpath | Disagreement rate and latency visible per tier |  |
| 700 | 2 | B | Automatic gates for learning (no human): evidence gate, safety classifier (safety-critical lessons are stored as advisory notes next to the official SOP and never change... | backend: app/modules/feedback (gates) | Safety-critical lesson never alters an SOP step; contradictions resolve without a person |  |

**Day 12: Fri 11 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 163 | 1 | B | Section viewer API (ACL-checked) behind citation chips | backend: app/modules/retrieval + the module's `router.py` | Forbidden section → 404 (not 403) to avoid existence leak | `GET /kb/sections/{chunk_id}` already answers 404 for an unknown chunk (fixtures). Left: the ACL check and 404 for a forbidden section. |
| 548 | 2 | B | Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fake vs Azure parity | ingestion: tests/ | Tests run in the ingestion repo CI and pass |  |
| 672 | 1 | C | Contract tests: index schema and chunk id checked in both the ingestion and backend CI | backend: .github/workflows + infra/ | Schema change fails the other repo build | `scripts/check_contract_versions.py` and the CI step exist in the backend (they skip when no copy is present). Left: the ingestion CI side. |
| 698 | 2 | B | Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the database; ingestion registers new ones; no code deploy | ingestion: ingest/store + backend: app/modules/core (catalogue tables) | New fault code appears in retrieval and vision checks after ingestion only |  |

**Day 13: Sat 12 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 194b | 1 | C | Settle to ingestion path: publish a gate-passed KB entry: embed + upsert into Azure AI Search and register in kb.documents (backend continuous-ingestion pipeline) | backend: app/modules/learning (publish) + app/providers | Approved entry is retrievable by hybrid search within 1 min; failure leaves the entry pending | port `VectorStore` and `Embedder` Fakes exist; `kb.documents` and `kb.chunks` tables exist (migration 0001). |
| 564 | 1 | B | Duplicate outcome: do not ingest; link the work order to the existing entry and raise its occurrence count. Novel outcome: create a candidate entry; automatic gates... | backend: app/modules/learning | Duplicate leaves the index unchanged; novel case appears in the approvals queue |  |
| 565 | 2 | B | Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix, parts, occurrence count) when the same issue comes again | backend: app/modules/agents + app/modules/retrieval | Second ticket with the same fault shows the earlier fix as a cited recommendation |  |
| 643 | 2 | B | Index gate-passed image cases (caption + text embedding, doc_type image_case) and similar-case lookup by photo description | backend: app/modules/images + app/modules/learning | Lookup returns earlier cases with photos |  |

**Day 14: Sun 13 Dec**, 6 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 354 | 2 | C | Phase 2 deploy, demo, retro | backend: .github/workflows + infra/ | Demo: offer accept/reject + SMS Happy OTP |  |
| 566 | 2 | C | Continuous-ingestion tests: same case twice ingests once, reworded case is not ingested, new case ingests only after it passes the automatic gates | backend: tests/ (continuous ingestion) | All three cases pass in CI |  |
| 681 | 2 | C | Fast-path tests: wrong-fault-code case, stale case, failed case blocked, shadow disagreement | backend: tests/ (fast path) | All four cases pass |  |

**Day 15: Mon 14 Dec**, 4 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 231 | 2 | C | Architecture diagram + decision records (ADRs): as-built update after Phase 1 | docs/ (one-page note in the repo) | Reviewed by whole team |  |
| 635 | 2 | B | Calibrate duplicate threshold on auto-generated labelled pairs, start strict, ambiguous band goes through the policy engine; duplicates still update stats (parts, hours) | backend: app/modules/learning (threshold calibration) | Precision target met on the pair set; threshold stored in settings |  |

**Day 16: Tue 15 Dec**, 3 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 585 | 1 | C | Bug triage and fixes before Phase 1 demo (own area) | backend: app/modules/agents | No open blocker in own area |  |
| 703 | 2 | C | Outcome monitor and circuit breaker: per-lesson repeat-fault and failure rates; automatic disable and quarantine; global learning freeze that resumes when evaluation... | backend: app/modules/feedback (monitor, breaker) | Injected bad lesson is quarantined without a person |  |

### 6.6 Who you coordinate with

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 182, they need 393, they need 566, they need 632, they need 633, they need 635 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 162, they need 166, they need 183, they need 184, they need 545, they need 628 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 545, they need 564, they need 612, you need 193, you need 620, you need 626 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 162, they need 565 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

---


## 7. M2 Gauri

**Your guide:** `GUIDE_M2_Gauri.md`. **Your tasks:** 50, 94 SP. **Planned by 6 Dec:** 49 SP.

**Scope.** **Core backend:** login and roles, the config service values and admin, the mock service system, the Tool Gateway, the `sms-mcp` server, approvals, audit and undo, the Settle job, OTP sign-off, the sync API, privacy and the policy engine.

**You own.** Backend: `app/modules/auth/`, `mock_sms/`, `tool_gateway/`, `sync/`, `mcp/` (client and `servers/sms`), `app/modules/core/` (config admin, policy rules, catalogue), `config/registry.yaml`, `contracts/mcp/sms-mcp.json`.

**Start here.**
1. Your code is in `app/modules/auth`, `core`, `mock_sms`, `tool_gateway`, `sync`, `mcp` (each has a README with routes, status and test command).
2. **Auth (113):** phone or email login with a one-time code already works (fixtures for users). Replace `fixtures/users.json` lookups in `app/modules/auth/service.py` with `app.users`; add password login with argon2 (new package: ask M1 first). The access and refresh token code is in `app/core/security.py` (foundation: ask M1 if it must change).
3. **Config (690, 115, 691):** the service is built (`app/core/config_service`, typed, bounded, versioned, audited, reloads within 60 s). You own the **values**: fill the `TODO-M1` keys in `config/registry.yaml` and the admin endpoints in `app/modules/core/router.py` (`GET/PUT /admin/config/{key}` already work).
4. **svc schema (121, 122):** all `svc.*` tables exist. Write the idempotent seed loader (Python) with M5's data, then make `app/modules/mock_sms` answer from the tables, through the `ServiceSystem` port (Fake in `app/providers/service_system/fake.py`).
5. **Tool Gateway and sms-mcp (141, 392a, 392):** the stub is `app/modules/mcp/servers/sms/server.py`; tool names are a DRAFT in `contracts/mcp/sms-mcp.json`: confirm or change them first (contract PR). The cost-threshold rule (409 without approval_ref) is already in the stub.
6. **Sign-off OTP (331):** the OTP service is built (`app/core/otp`); `POST /jobs/{id}/request-signoff` and `/signoff` already use it with a fresh random code per work order. Wire it to the real contact and the Settle job (193).

**Your tests.** `uv run pytest -q -k auth_flows`, `-k config`, `-k contract`, `-k mcp`. First-run check: guide section 8.


### 7.1 Phase 1: Build against the contracts (Mon 30 Nov to Tue 1 Dec): 14 SP


**Day 1: Mon 30 Nov**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 102 | 2 | A | Dockerfile for the api and the worker, built in CI only. No local Docker and no docker-compose. The mock service system runs inside the backend | backend: Dockerfile at repo root + .github/workflows | CI builds the image from the Dockerfile. No docker-compose file exists in the repo |  | CI exists (`.github/workflows/ci.yml`: install, `ruff`, `pytest`, contract version check). Left: the image build. Add `deploy/Dockerfile` and a workflow job; new workflow files need M1's approval (`.github/` is foundation). |
| 113 | 3 | A | Auth: login, refresh (httpOnly cookie), logout, /me; argon2 hashing; lockout after 5 fails | backend: app/modules/auth | Access token 15 min, refresh 7 d, rotation on refresh |  | login by phone number or email plus a one-time code works end to end, plus refresh cookie, logout, `/me` and dev-login (`app/modules/auth`, token code in `app/core/security.py`; lifetimes 15 min and 7 days and lockout 5 are config keys). Left: users from `app.users` instead of `fixtures/users.json`, argon2 password login (new package: ask M1), lockout, refresh rotation. |
| 392a | 1 | A | sms-mcp tool schemas + stub server with fixtures (contract-first) | backend: contracts/mcp + app/modules/mcp/servers/sms | All teams code against the same schemas from D2 |  | the stub server (`app/modules/mcp/servers/sms/server.py`) and DRAFT tool schemas (`contracts/mcp/sms-mcp.json`) exist and are tested against each other. Left: confirm the tool names with M3 and M5 in a contract PR (D-026). |
| 613 | 1 | B | Design approval automation: which decisions auto-approve, thresholds, probation, sampling, and the short list that always needs a human | docs/ (one-page note in the repo) | Policy matrix signed off by Siddharaj |  |  |

**Day 2: Tue 1 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 121 | 3 | A | svc schema + migrations + staged idempotent seed loader (catalogue + assets D2 am; WOs D2 pm) | backend: app/db/migrations | Seed loads 120 assets, 300 WOs, stock for 3 depots | Depends: needs 151 (M5, Day 1); needs 152 (M5, Day 1) | all `svc.*` tables exist (migration 0001, empty). Left: the staged idempotent seed loader in `scripts/seed/` with M5's data. |
| 122 | 3 | A | Mock SMS REST API: assets, history, contracts, stock, engineers, tickets, work orders | backend: app/modules/mock_sms | OpenAPI published at /docs; contract tests pass | After your own: 121 | the `ServiceSystem` port and `FakeServiceSystem` (reads the fixtures) exist; `app/modules/mock_sms` is empty. Left: the real service on the `svc` tables. |
| 526 | 1 | B | Tool Gateway design: scopes, policy, inverse-operation table, idempotency keys, undo rules | docs/ (design note) | Inverse operation defined for every write tool |  |  |

### 7.2 Phase 2: Core modules real, first joined run (Wed 2 Dec to Thu 3 Dec): 14 SP


**Day 3: Wed 2 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 141 | 2 | A | Tool Gateway module: schema, policy, idempotency, before snapshot (runs inside sms-mcp) | backend: app/modules/tool_gateway | No agent write bypasses the gateway (lint rule + test) | After your own: 122 | `app.idempotency_keys` and `app.audit_log` tables exist, `app/core/audit` has the writer, and `app/core/idempotency` is an empty package (foundation: ask M1 before changing it). The sms-mcp stub already refuses a work order above the cost threshold without an approval reference. |
| 144 | 2 | A | Approvals: 144a create approval + due time (D3); 144b approve / reject (re-scope, hold, decline) + resume (D5) | backend: app/modules/tickets (approvals) + the module's `router.py` | 144a: draft WO creates an approval row with due time; 144b: all three reject paths land in the right state | After your own: 141 | `GET /approvals` and `POST /approvals/{id}/decide` answer fixed data from `app/modules/tickets/router.py` (M3's folder). Agree with M3 where the real approval logic lives; the `app.approvals` table exists. |
| 690 | 3 | A | Config service: typed schema with bounds, versioned values in the database, scopes (global / product / model), validation, hot reload within 60 s, audit, CLI and API | backend: app/modules/core (config service) + config/registry.yaml | A changed value takes effect without a deploy; every change is versioned and reversible |  | the config service is built (`app/core/config_service`): typed values with bounds from `config/registry.yaml`, versioned (`app.config_values`, `app.config_history`), hot reload within 60 s, audited, with `GET` and `PUT /admin/config/{key}`. Left: scopes (only global exists) and wiring to the shared database. The code is foundation; you own the values and the admin endpoints. |

**Day 4: Thu 3 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 123 | 2 | A | Server-side threshold hard limit (409), optimistic versioning, Idempotency-Key on writes | backend: app/modules/mock_sms | WO ≥ threshold without approval_ref is rejected even if called directly | After your own: 122 | every write endpoint accepts an `Idempotency-Key` header but nothing enforces it yet. The 409 rule for a cost at or above `approval.cost_threshold` is in the sms-mcp stub; the key itself is `TODO-M1` in the registry. |
| 142 | 2 | A | audit_log writer + inverse-operation registry for every write tool | backend: app/modules/tool_gateway | 100 % of write tools register an inverse | After your own: 141 | `MemoryAuditWriter` and `PgAuditWriter` exist and config changes are audited with an inverse operation. `/audit` and `/audit/{id}/undo` answer fixed data in `app/modules/tool_gateway/router.py`. Left: the inverse-operation registry for every write tool. |
| 193 | 1 | A | Settle job: on OTP verified or 48 h → close WO, consume parts, asset history, ticket COMPLETED → CLOSED | backend: app/jobs (Settle) + app/modules/tickets | “Not satisfied” leaves WO open, stock unchanged, no KB proposal | After your own: 141, 331 | job type `settle_work_order` is in `contracts/jobs.yaml` with a stub handler in `app/jobs/handlers/` (M3 reviews that folder). |
| 331 | 2 | A | Sign-off OTP: on work done, generate a random OTP, store only its hash, deliver it through the OTP delivery port (channel from config) and show the proof screen first.... | backend: app/jobs + app/modules/auth (OTP service) | OTP hashed; 5 tries; ticket → COMPLETED | Depends: needs 117 (M3, Day 2); needs 311 (M5, Day 3) | the OTP service is built (`app/core/otp`: random 6-digit code from a secure source, only a hash stored, expiry 600 s, 5 attempts, a new code replaces the old one, optional per work order). `POST /jobs/{id}/request-signoff` and `/signoff` already use it through the OTP-delivery port (Fake: the code is printed in the backend window). Left: the real contact lookup, the delivery adapter, the Settle trigger. |

### 7.3 Phase 3: Full flow wired, second joined run (Fri 4 Dec to Sat 5 Dec): 14 SP


**Day 5: Fri 4 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 103 | 3 | A | Backend CI/CD: ruff + pytest → build → push ACR (SHA tag) → new Container Apps revision | backend: app/modules/images | Merge to main deploys dev in < 10 min; failed tests block deploy | Depends: needs 101 (M5, Day 1) After your own: 102 | CI for lint and tests exists. Left: build, push to ACR and the new revision (workflow files need M1). |
| 115 | 1 | A | Settings service: cost threshold (admin-only, audited, cached 60 s) | backend: app/modules/core (settings) + the module's `router.py` | Threshold change appears in audit_log | Depends: needs 114 (M3, Day 2) | `PUT /admin/config/approval.cost_threshold` already works, admin only and audited (the key exists; its value is `TODO-M1`). Left: set the value and prove the audit entry and the 60 s cache. |
| 332 | 1 | A | Not satisfied → REOPENED; deadline job → deemed COMPLETED (flagged) | backend: app/jobs + app/modules/tickets | Lead notified on both paths | After your own: 331 | work-order statuses follow `spec/states.yaml` (DRAFT). |
| 391 | 2 | A | MCP client wrapper: allow-lists per graph, acting-as token minting, tracing | backend: app/modules/mcp | A graph cannot list or call a tool outside its allow-list | Depends: needs 171 (M3, Day 1) | `app/modules/mcp/client.py` is an empty file; the stub servers are mounted at `/mcp/<name>/mcp` in dev and test only. |

**Day 6: Sat 5 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 174 | 2 | A | build_visit_pack + check_spares (nearest depot with stock) | backend: app/modules/agents | Visit pack has procedure ref, steps, tools, parts, hours | Depends: needs 173 (M3, Day 5) |  |
| 392 | 3 | A | sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping mock-sms; Tool Gateway inside; annotations | backend: app/modules/mcp/servers/sms | Every write tool audited with an inverse | After your own: 122, 141 | start from the stub in `app/modules/mcp/servers/sms/server.py`; keep the tool names and inputs from the contract. |
| 691 | 2 | A | Move business values into config: cost threshold, SLA and approval timers, priority policy, retry and backoff, retention, budgets, similarity and gate thresholds | backend: app/modules/core (config) + config/registry.yaml | Search of policy modules finds no business number in code | After your own: 690 | the registry already holds the keys the plan names (cost threshold, SLA and approval timers, retry and backoff, retention, budgets, similarity, OTP, token lifetimes). Many values are `TODO-M1`: fill them with M1. |

### 7.4 Phase 4: Fix, freeze, demo (Sun 6 Dec): 7 SP


**Day 7: Sun 6 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 143 | 3 | B | Undo endpoint with version-conflict detection; undo is itself audited | backend: app/modules/tool_gateway | Undo of WO create/close/stock move works; conflicts → 409 | After your own: 142 |  |
| 673 | 2 | B | SMS client port + written contract so the mock can be swapped for the real system by config; notifier port (email now, SMS / WhatsApp later) | backend: app/providers (Notifier, ServiceSystem ports) | Notifier and service-system ports with a written contract; provider chosen by config; mock adapters allowed in dev only | After your own: 122 | the `ServiceSystem` and `Notifier` ports exist with Fakes (`app/providers`). |
| 694 | 2 | B | Policy rules as data (rule format + evaluator) and the safety taxonomy as data; used by the policy engine and Copilot | backend: app/modules/core (rules) | New rule added by config only | After your own: 690, 613 | tables `app.policy_rules` and `app.safety_tags` exist (migration 0001). |

### 7.5 After 6 Dec: the rest of the scope: 45 SP


**Day 8: Mon 7 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 552 | 1 | B | retrieval_logs writer + KB admin APIs (document list, status, trigger re-ingest job) | backend: app/modules/retrieval | Every search is logged with trace id; re-ingest trigger enqueues a job | `/kb/*` routes answer from fixtures in `app/modules/retrieval/router.py` (M1's folder). |
| 620 | 2 | B | Migration: recommendations, recommendation_outcomes, lessons, images, consents, location_access_log; entry stats (occurrence, success, failure, fingerprint, source... | backend: app/db/migrations | Migration runs up and down; no cross-schema foreign keys | migration 0001 already created `recommendations`, `recommendation_outcomes`, `lessons`, `consents`, `location_access_log` and `uploads`. Left: only the extra columns (success and failure counts) in a new migration at the end of the chain. |
| 655 | 2 | B | Consent records and privacy notice versions (what, why, how long) stored per user | backend: app/modules/core (privacy) | No photo or location saved without a consent record | the `app.consents` table exists. |
| 662 | 2 | B | Idempotent endpoints, conflict handling and resumable uploads for the offline queue | backend: the module's `router.py` + app/modules/sync | Replaying the same request twice changes nothing | `POST /sync/batch` answers every operation as applied (`app/modules/sync/router.py`). |

**Day 9: Tue 8 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 361 | 3 | B | SMS OTP for phone login + Happy OTP over SMS (Infobip via ACS Messaging Connect, or a DLT-registered Indian provider) | backend: app/modules/auth (text OTP, pending Q1) | Delivery receipts logged; DLT template approved | login with a code already works for phone numbers through the OTP-delivery port (Fake now). Left: the real text-message adapter and provider (an adapter file plus `ADAPTERS__OTP_DELIVERY=<name>`). |
| 674 | 1 | B | MCP deploy-mode flag (servers can run standalone) + test that no write can bypass the Tool Gateway | backend: app/modules/mcp | Direct write attempt is rejected |  |
| 711 | 3 | B | Sync API: batch apply, state-machine validation, superseded responses, server time authoritative with clock-skew handling | backend: app/modules/sync | Ticket reassigned while offline gives a superseded answer, not an error | `POST /sync/batch` answers every operation as applied (`app/modules/sync/router.py`). |

**Day 10: Wed 9 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 396 | 2 | B | [Phase 2] Reservation lifecycle: stock_reservations, reserve / release / consume + inverses, HELD for drafts | backend: app/modules/mock_sms (stock reservations) | Two WOs race for the last part: one RESERVED, one told | no `stock_reservations` table exists yet: add it in a new migration. |
| 604 | 1 | B | Deploy backend Phase 1 to the deployed environment: api, worker, mock-sms; smoke test | backend: .github/workflows + infra/ | Health and ready checks green; one ticket flows end to end |  |
| 646 | 2 | B | Proof enforcement in Finish: after photo required, tamper and EXIF checks, lead-only location API with a view log (engineer and customer never receive it) | backend: app/modules/images + app/modules/agents/graphs/finish_settle | Engineer token cannot read location; each lead view is logged |  |
| 656 | 2 | B | Retention job (12 months) and erasure on request: photo, index entry, rows; automated and audited | backend: app/jobs (retention, erasure) | Erasure request removes everything within one run | job type `retention` is in `contracts/jobs.yaml` with a stub handler; config key `retention.months` is 12. |

**Day 11: Thu 10 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 362 | 2 | B | Entra ID SSO for staff roles (engineer, lead, admin) | backend: app/modules/auth | Staff log in with company accounts |  |
| 580 | 2 | B | Backend unit + integration test baseline (auth, RBAC, mock service system, Tool Gateway, undo) with coverage report | backend: tests/ | Coverage report published; no failing tests on main | a baseline of 255 tests exists (unit, integration, contract, graphs, drills). Extend it for your modules. |
| 623 | 2 | B | Repeat-fault detector + reopen signal; attribution rule decides whether a signal counts against an entry | backend: app/modules/feedback | Reopen for a late visit is not counted as a failed fix |  |
| 684 | 1 | B | Privacy tests: erasure, retention, consent missing, location access log | backend: tests/ (privacy) | All four pass |  |

**Day 12: Fri 11 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 001 | 1 | C | Azure OpenAI quota request + model and India-region check (R6, R7) | Azure portal (no code). Record result in SSOT section 8 | Quota approved or escalated; models deployable in Central/South India confirmed |  |
| 158b | 1 | C | 30 scripted customer personas with slot truth | backend: scripts/seed + fixtures/ | Persona set committed |  |
| 158c | 1 | C | 30 Copilot record questions generated from seed data | backend: scripts/seed + fixtures/ | Exact-match answers available |  |
| 343 | 2 | C | Log retention + PII redaction in prompts/logs | backend: app/core (logging, redaction) | Phone/email masked in App Insights |  |
| 670 | 2 | C | Cost guard: per-ticket and daily budget, automatic switch to the mini model, alert when reached | backend: app/modules/tickets | Budget breach degrades gracefully, never fails the run |  |

**Day 13: Sat 12 Dec**, 4 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 352 | 2 | C | Load test (Locust) + scale-rule tuning | backend: .github/workflows + infra/ | 50 concurrent chats, p95 first token < 4 s |  |
| 353 | 2 | C | Security review: OWASP ASVS L1 checklist, upload checks, rate limits | backend: app/modules/images | No high findings open |  |

**Day 14: Sun 13 Dec**, 5 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 626 | 3 | B | Policy engine: money, safety and legal decisions go to a named human; every learning decision (new case, lesson) uses automatic gates only, with probation, audit and undo | backend: app/modules/core (policy engine) | Rule set in config; every auto-approval is audited and reversible |  |
| 627 | 1 | C | Weekly transparency report (read-only, no action needed) and the exception queue for money, safety, legal and proof flags only | backend: app/jobs + the module's `router.py` | Digest generated; queue contains exceptions only |  |
| 701 | 1 | B | Candidate state: a new case or lesson is not retrievable until the automatic gates pass; replaces the human approval step for learning | backend: app/modules/feedback (candidate state) | Candidate never appears in a search |  |

**Day 16: Tue 15 Dec**, 1 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 586 | 1 | C | Bug triage and fixes before Phase 1 demo (own area) | backend: app/modules/agents | No open blocker in own area |  |

### 7.6 Who you coordinate with

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 103, they need 122, they need 141, they need 158b, they need 158c, they need 392 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 113, they need 121, they need 122, they need 141, they need 144, they need 193 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 143, they need 144, they need 331, they need 361, they need 627, they need 646 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 193, they need 620, they need 626, they need 690, they need 694, you need 545 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

---


## 8. M3 Fatema

**Your guide:** `GUIDE_M3_Fatema.md`. **Your tasks:** 52, 97 SP. **Planned by 6 Dec:** 49 SP.

**Scope.** **Agents and ticket lifecycle:** the Triage, Copilot and Finish-and-Settle graphs, the ticket state machine, the job queue and handlers, RBAC, notifications, engineer offers and availability, the Copilot safety guard, the prompt store, failure capture.

**You own.** Backend: `app/modules/agents/` (graphs, nodes, policy), `tickets/`, `notifications/`, `app/jobs/handlers/`, `spec/states.yaml`, `contracts/jobs.yaml`, `prompts/`.

**Start here.**
1. Your code is in `app/modules/agents`, `tickets`, `notifications` and `app/jobs/handlers` (module READMEs list routes and test commands).
2. **State machine (170):** `spec/states.yaml` is a DRAFT of 12 states written because the plan does not list them. Review it with M2, M4 and M1 first; then build the transition engine that reads it. The file has property tests (no dead ends, all reachable).
3. **Graphs (171 to 177, 181, 191, 192):** shells exist for `intake`, `triage`, `copilot`, `finish_settle` in `app/modules/agents/graphs/<name>/graph.py`. Keep `build(llm, checkpointer=None)`. Run with `registry.get_graph(name, llm=FakeLLM())` in tests (`tests/graphs`). Postgres checkpoint tables are created once by `scripts/setup_checkpointer.py`.
4. **Jobs (116):** the queue and worker are built (`app/jobs/runner.py`, `python -m app.jobs.runner`, claim with `FOR UPDATE SKIP LOCKED`). Job types live in `contracts/jobs.yaml`; a handler is `app/jobs/handlers/<type>.py` with `handle(payload)`. Retry and backoff keys are `TODO-M1`.
5. **Webhook (124):** the `ticket.created` payload and HMAC header are in `contracts/jobs.yaml`. The receiving route is **not** in the API contract yet: open a contract PR (additive, C1 minor version) before you add it, because the contract test fails on undocumented routes.
6. **Notifications (117):** `/notifications` and the SSE stream answer fixed data; replace with the table and a real stream.

**Your tests.** `uv run pytest -q tests/graphs`, `-k jobs`, `-k contract`. First-run check: guide section 8.


### 8.1 Phase 1: Build against the contracts (Mon 30 Nov to Tue 1 Dec): 14 SP


**Day 1: Mon 30 Nov**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 116 | 2 | A | Postgres job queue (jobs table, FOR UPDATE SKIP LOCKED, retries, dead-letter) + worker runner | backend: app/jobs | Two workers never take the same job |  | the queue and worker are built: `app/jobs/runner.py` (`enqueue` checks the type and payload against `contracts/jobs.yaml`, claims with `FOR UPDATE SKIP LOCKED`, marks done or failed, retries with backoff when `retry.max_attempts` and `retry.backoff_base_seconds` are set), `python -m app.jobs.runner`, table `app.jobs`. Foundation: ask M1 to change the runner. Left: dead-letter handling, the retry values (`TODO-M1`), your handlers. |
| 157a | 1 | A | Seed safety set: 10 unsafe + 5 benign prompts | backend: scripts/seed + fixtures/ | Set committed; used by FSA-181 |  |  |
| 171 | 2 | A | LangGraph state, Postgres checkpointer, agent_runs/agent_steps tracer, token cost meter | backend: app/modules/agents | Every node writes a step row with tokens and latency |  | the graph registry and the four graph shells run with LangGraph state and the Postgres checkpointer wired (`app/modules/agents/checkpointer.py`; `scripts/setup_checkpointer.py` creates the tables in schema `app`). Left: the `agent_runs` and `agent_steps` tracer and the token cost meter. |
| 191 | 2 | A | structure_notes + draft_visit_log | backend: app/modules/agents/graphs/finish_settle | Draft from rough notes in < 20 s | After your own: 171 | `POST /jobs/{id}/notes`, `/draft-log` and `/confirm-log` answer fixed data in `app/modules/tickets/router.py`. |

**Day 2: Tue 1 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 114 | 2 | A | RBAC dependency (customer, engineer, lead, admin) + cert lookup + admin user/cert APIs | backend: app/modules/auth | Unauthorised role → 403; tests per route | Depends: needs 113 (M2, Day 1) | role checks on every endpoint already come from the contract (`x-roles`, `guard()`), and roles are data (`fixtures/roles.json`). Admin users, certifications and contacts answer from fixtures in `app/modules/core/router.py` (M2's folder). Left: certification lookup and real admin APIs, with M2. |
| 117 | 2 | A | Notifications table + SSE stream + “ticket done / approval needed / escalation” events | backend: app/modules/notifications | Lead sees in-app notification within 3 s | After your own: 114 | `GET /notifications` and `GET /notifications/stream` answer one fixed notification (`app/modules/notifications/router.py`); the `Notifier` port, its Fake and `app.notifications` exist. Left: real events and the stream. |
| 185 | 1 | A | Engineer Copilot API: SSE endpoint, ticket scope check, session persistence | backend: app/modules/agents | First token < 3 s p50 | Depends: needs 113 (M2, Day 1) | `/copilot/sessions`, `/messages` and `/stream` answer fixed data with one citation (`app/modules/agents/router.py`). Left: the real session, scope check and stream. |
| 192 | 2 | A | engineer_review interrupt + confirm API (edit before close) | backend: app/modules/agents/graphs/finish_settle + the module's `router.py` | Graph resumes from checkpoint after confirm | After your own: 191 | `POST /jobs/{id}/confirm-log` answers fixed data; the engineer review step is not built. |

### 8.2 Phase 2: Core modules real, first joined run (Wed 2 Dec to Thu 3 Dec): 14 SP


**Day 3: Wed 2 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 124 | 2 | A | ticket.created webhook (HMAC-signed) → api receiver → enqueue triage job | backend: app/modules/mock_sms | Bad signature → 401; job created exactly once | Depends: needs 122 (M2, Day 2) After your own: 116 | the `ticket.created` payload and HMAC headers are in `contracts/jobs.yaml`, and the job type `triage_ticket` has a stub handler. The receiving route is NOT in the API contract: add it to `contracts/openapi/fieldserve.v1.yaml` first in a contract PR (the contract test fails on undocumented routes). |
| 155 | 3 | A | Corpus: hand over the existing manuals, SOPs and bulletins to M1 (ingestion corpus folder), mark the gold sections for evaluation, restricted bulletins carry canaries.... | ingestion: corpus/ and historical_work_orders/ | Every gold procedure section exists exactly once | Depends: needs 151 (M5, Day 1) |  |
| 170 | 2 | A | spec/states.yaml + transition engine + property tests (no dead ends, all reachable) | backend: spec/states.yaml + app/modules/tickets | Every non-terminal state has an exit; diagram generated |  | `spec/states.yaml` is a DRAFT of 12 states (the plan never lists them) with property tests for dead ends and reachability. Review it with M2, M4 and M1 first, then build the transition engine. |

**Day 4: Thu 3 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 172 | 3 | A | Nodes: load_context, extract_signals (vision), parallel retrieval fan-out | backend: app/modules/agents | Runs on 5 sample tickets | Depends: needs 122 (M2, Day 2); needs 392a (M2, Day 1) After your own: 171 | the triage graph shell and the sms and knowledge MCP stubs exist (`/mcp/<name>/mcp`, dev and test only). |
| 176 | 1 | A | assign_engineer rule (skill, cert, depot distance, load) | backend: app/modules/agents | Restricted procedure → certified engineer | Depends: needs 153 (M5, Day 3) |  |
| 177 | 2 | A | threshold_router → create WO or draft + approval row via repository stub (real API wired D5) + notify | backend: app/modules/agents | < ₹50,000 → WO OPEN; ≥ → DRAFT + approval with due time by priority | Depends: needs 141 (M2, Day 3); needs 144 (M2, Day 3) | `GET /approvals` and the decision route answer fixed data; the sms-mcp stub enforces the cost-threshold rule. |
| 178 | 1 | A | End-to-end: webhook → job → graph → WO on deployed dev | backend: tests/ (end-to-end on the dev environment) + app/modules/agents | M1 milestone demo | After your own: 124, 177 |  |

### 8.3 Phase 3: Full flow wired, second joined run (Fri 4 Dec to Sat 5 Dec): 14 SP


**Day 5: Fri 4 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 173 | 3 | A | diagnose + validate_evidence (structured output, ≤ 2 retries, needs_review path) | backend: app/modules/agents | Cited evidence ids all exist in retrieved set | Depends: use fixtures until 162 (M1, Day 4) After your own: 172 | all four graphs are shells that call the LLM port once per node (`app/modules/agents/nodes/shell.py`); `FakeLLM` takes scripted replies for tests. |
| 175b | 2 | A | Shared policy module: priority with customer safety flag, approval due times, computed confidence (0.5A + 0.3M + 0.2C) | backend: app/modules/agents | Ticket with the flag triages CRITICAL even for a minor fault | After your own: 170 | the priority and SLA keys exist in the registry as `TODO-M1`. |
| 181 | 2 | A | Copilot safety_guard (Content Safety + rules + mini classifier) → refuse + escalation + lead notify | backend: app/modules/agents | Refuses all 10 seed unsafe prompts and passes the 5 benign ones (full 25 + 15 run in FSA-222) | After your own: 171, 157a |  |

**Day 6: Sat 5 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 118 | 3 | A | Ticket 360 timeline API: ticket_events + agent_steps + chat + audit merged by trace_id | backend: app/modules/tickets (timeline) + the module's `router.py` | Lead can replay a ticket end to end | After your own: 171 | `GET /tickets/{id}/timeline` answers two fixed events from the fixtures. |
| 301 | 3 | A | Customer sign-up + login by phone number or email plus a one-time code (allow-listed contacts; email adapter on the Azure test domain, Fake adapter locally) | backend: app/modules/auth | OTP hashed, 10-min expiry, 5 tries, rate-limited; unknown email gets the same reply | Depends: needs 113 (M2, Day 1); needs 303 (M5, Day 3) | a customer can already log in with a phone number or email plus a one-time code (D-020; allow-listed contacts are the fixture users). Left: sign-up and real contacts, with an email adapter on the Azure test domain (Mailpit and Docker are dropped, D-017). Locally the code is printed in the backend window. |
| 610 | 1 | B | Design self-healing: failure signals, attribution rule (count a failure only if the recommendation was followed), lesson schema, probation policy | docs/ (one-page note in the repo) | One page; rules testable; reviewed by Siddharaj and Gauri |  |  |

### 8.4 Phase 4: Fix, freeze, demo (Sun 6 Dec): 7 SP


**Day 7: Sun 6 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 175 | 2 | A | Estimator & priority engine (pure Python, 100 % unit-tested) | backend: app/modules/agents | Golden tests for 10 hand-calculated cases |  |  |
| 176b | 2 | A | Approval timers: due by priority, CRITICAL fast lane, escalation chain | backend: app/modules/agents | CRITICAL ₹3.2 lakh draft pages the lead at t = 0 and escalates at 15 min | Depends: needs 144 (M2, Day 3) After your own: 175b | the approval timer keys (`approval.timer_minutes_by_priority`, `approval.escalation_chain`) exist in the registry as `TODO-M1`. |
| 186 | 2 | A | Copilot job intents: route_intent, list_my_jobs / get_ticket / get_work_order / visit pack via sms-mcp, answer_from_records, summarise_history | backend: app/modules/agents/graphs/copilot | Engineer gets correct record answers for own tickets only | Depends: needs 392 (M2, Day 6) After your own: 185 |  |
| 187 | 1 | A | action_proposals + confirm endpoint (Copilot proposes start visit / open Finish wizard / escalate; engineer confirms) | backend: app/modules/agents | No write happens without a confirm tap | Depends: needs 392 (M2, Day 6) |  |

### 8.5 After 6 Dec: the rest of the scope: 48 SP


**Day 8: Mon 7 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 321 | 2 | B | Engineer availability calendar API (slots, leave) | backend: app/modules/tickets | Availability used by assignment | table `svc.engineer_availability` exists (migration 0001). |
| 322 | 2 | B | Candidate filter + scoring engine | backend: app/modules/tickets | Deterministic, unit-tested |  |
| 606 | 1 | B | Release config for the graphs: checkpointer tables migrated, MCP allow-lists and prompts frozen, worker settings checked in the deployed environment | backend: app/modules/agents + app/db/migrations | Graph worker runs a full ticket on the deployed environment | `scripts/setup_checkpointer.py` creates the checkpoint tables; the startup guard and the worker settings are in place. |
| 665 | 2 | B | High-voltage safety: tag critical procedures in the corpus; Copilot shows the official SOP section + lockout checklist verbatim; refuse when there is no source | backend: app/modules/agents (safety) + corpus tags | No paraphrased safety step; refusal when source missing |  |

**Day 9: Tue 8 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 002 | 1 | C | DLT entity, sender ID and template registration kick-off (needed in Phase 2) | backend: docs/ | Registration submitted with the manager |  |
| 527 | 2 | B | LangGraph design: Triage, Intake, Copilot, Finish / Settle - state, nodes, interrupts, parallel fan-out, retries | docs/ (design note) | One diagram per graph with node-wise flow and interrupt points |  |
| 622 | 2 | B | Failure capture API: engineer "fix did not work" with required fields (followed the recommendation? what was done, what worked, why it failed) | backend: app/modules/feedback | Cannot submit without the required fields | job type `reflect_failure` has a stub handler; `POST /jobs/{id}/fix-failed` answers fixed data. |
| 669 | 2 | B | Language detect + reply in the same language (English, Hindi, Marathi) in Intake and Copilot; store original + English copy | backend: app/modules/agents + app/core | Hindi complaint creates an English ticket with the original kept |  |

**Day 10: Wed 9 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 621 | 2 | B | record_recommendation: save which KB entry, which tier and which fix was shown, for every ticket | backend: app/modules/feedback | Every work order links to its recommendation |  |
| 634 | 1 | B | Wire fast path into Triage and Copilot: show as a suggestion with stats, never auto-apply | backend: app/modules/agents + app/modules/retrieval/fastpath | Card shows fix, success rate and alternatives |  |
| 692 | 2 | B | Versioned prompt store with variants (A/B) and a loader used by every graph; prompts never live in code | backend: prompts/ + app/modules/core | Prompt change needs no deploy; each run records the prompt version | the `prompts/` folder is empty and the `app.prompts` table exists. |
| 693 | 2 | B | Data-driven graph wiring: tool allow-lists, routing rules and the state machine loaded from config and spec files | backend: app/modules/agents + config/ | Changing an allow-list needs no code change |  |

**Day 11: Thu 10 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 118b | 1 | C | Outbox with 60 s grace + correction notices on undo | backend: app/modules/tickets (outbox) | Undo at 30 s sends nothing; at 5 min sends a correction |  |
| 323 | 3 | B | Offers: accept / reject with reason, 30-min timeout, reassign, escalate after 3 | backend: app/modules/tickets | No ticket left unassigned silently | `POST /engineer/offers/{id}/accept` and `/reject` answer fixed data; the `app.offers` table exists. |
| 581 | 2 | B | Graph tests with Fake LLM: Triage, Finish / Settle paths, interrupts and retries | backend: tests/graphs | Every graph has a happy path and a failure path test | `tests/graphs` already runs every graph once with `FakeLLM` and the in-memory checkpointer; `tests/integration` runs the Postgres checkpointer. |
| 629 | 1 | B | Triage and Copilot prompts use "already tried, did not work" and propose a refined fix | backend: prompts/ + app/modules/agents | Second ticket with a failed first fix gets a different recommendation |  |

**Day 12: Fri 11 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 157 | 2 | C | Eval sets: 40 on-site Q&A with gold sections, 30 leakage, 25 unsafe + 15 benign-safety prompts | backend: scripts/seed + fixtures/ | Reviewed by a second member |  |
| 194 | 2 | C | Settle: a closed work order creates a CANDIDATE KB entry. Automatic gates decide (no lead approval). Dedupe and publish are FSA-562 to FSA-564 and FSA-194b | backend: app/modules/learning | Approved entry is searchable within 1 min; deemed completions flagged |  |
| 341 | 2 | B | Email/SMS notifications via ACS + in-app; manager “job done” alerts | backend: app/modules/notifications | Templates for 6 events |  |
| 394 | 1 | C | [Phase 2] MCP Toolbox container: tools.yaml, read-only role, safe views (catalogue, fault codes, stock) | backend: app/modules/mcp | No execute-SQL tool loaded |  |

**Day 13: Sat 12 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 222 | 2 | C | Runners: Q&A + citation correctness, leakage, unsafe refusal + false-refusal | backend: eval/ | Leakage gate wired into CI |  |
| 420 | 3 | C | [Phase 2] Open-source fallbacks: Qdrant VectorStore, Ollama LLM + embedder, Llama Guard | backend: .github/workflows + infra/ | Switch test passes with each primary disabled |  |
| 666 | 2 | B | Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from a taxonomy; red-team script runs in CI | backend: tests/ (safety red-team) | All unsafe prompts refused; false-refusal rate reported |  |

**Day 14: Sun 13 Dec**, 1 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 668 | 1 | C | Multilingual eval set (Hindi, Marathi, Hinglish) and checks | backend: scripts/seed + fixtures/ | Pass rate reported per language |  |

**Day 15: Mon 14 Dec**, 2 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 680 | 2 | C | Self-healing simulation: scripted failed fix leads to a lesson, probation, and a different next recommendation | backend: tests/ (self-healing simulation) | Scenario passes without manual steps |  |

**Day 16: Tue 15 Dec**, 1 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 587 | 1 | C | Bug triage and fixes before Phase 1 demo (own area) | backend: app/modules/agents | No open blocker in own area |  |

**Day 17: Wed 16 Dec**, 2 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 704 | 2 | C | Autonomy tests: poisoned lesson, contradicting lessons, safety-critical lesson, breaker trip and resume | backend: tests/ (autonomy) | All five scenarios pass with no manual step |  |

### 8.6 Who you coordinate with

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 155, they need 171, they need 178, they need 222, they need 301, you need 151 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 114, they need 117, they need 155, they need 170, they need 171, they need 173 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 114, they need 117, they need 118, they need 185, they need 192, they need 301 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 116, they need 155, they need 194, they need 622, you need 162, you need 166 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

---


## 9. M4 Priyanshu

**Your guide:** `GUIDE_M4_Priyanshu.md`. **Your tasks:** 41, 83 SP. **Planned by 6 Dec:** 49 SP.

**Scope.** **The whole frontend:** customer chat, engineer screens (jobs, Copilot, Finish wizard, offers), lead screens, admin screens, the PWA, offline drafts and sync, accessibility and the frontend tests.

**You own.** Frontend repo (everything). `contracts/` in the frontend is a read-only copy. Co-owner (CODEOWNERS) of every backend domain path, so you are asked to review most backend pull requests; you must approve changes to C1 (API) and C4 (states).

**Start here.**
1. Your repo is `fieldserve-frontend`. Copy the contract files in first (`contracts/VERSION`, `openapi/fieldserve.v1.yaml`, `states.yaml`, `registry.yaml`, `fixtures/*.json`), then follow its README.
2. The API base is `/api/v1` on the backend host. Auth: login with phone number or email plus a one-time code (`POST /auth/otp/request`, then `/auth/otp/verify`), or dev login (`POST /auth/dev-login`, dev only). The access token stays in memory; the refresh token is an httpOnly cookie and is never readable by your code.
3. In mock mode the OTP form accepts a fixture code that exists **only in the frontend mock layer**. The real backend never has a fixed code.
4. SSE endpoints: chat, copilot, notifications. Event names: `token`, `message`, `citation`, `status`, `notification`, `ping`, `error`, `done`.
5. Never edit `contracts/`. To change a contract: post `CONTRACT CHANGE C1: what, why` in the channel (Part 6.4). Check your copy with `python scripts/check_contract_versions.py <frontend path> <backend path>` (run from the backend repo).
6. Languages, flags and limits come from `GET /config/runtime`: the language list is still `TODO-M1`, so do not hard-code it.
7. Run the backend next to the frontend (root `README.md`, sections 5 and 7). The backend allows `http://localhost:5173` with cookies; a phone or email login code is printed in the backend window as `FAKE OTP for <identifier>`.

**Your tests.** Vitest, Playwright smoke test (per the frontend README). First-run check: guide section 8.


### 9.1 Phase 1: Build against the contracts (Mon 30 Nov to Tue 1 Dec): 14 SP


**Day 1: Mon 30 Nov**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 202 | 3 | A | My jobs list + ticket detail with visit pack (procedure, parts, tools, hours, priority, SLA clock) | frontend: src/features/engineer | Mobile-first, works at 375 px |  | use `GET /api/v1/engineer/jobs` and `/engineer/jobs/{id}/visit-pack`; the fixture job is `wo-1`. |
| 204 | 2 | A | One Finish job wizard: notes → AI log review → request sign-off → OTP / customer unavailable | frontend: src/features/engineer/finish | Cannot reach IN_REVIEW without a confirmed visit log (API 409) | Depends: use fixtures until 192 (M3, Day 2); use fixtures until 331 (M2, Day 4) | the Finish endpoints answer: `/jobs/{id}/notes`, `/draft-log`, `/confirm-log`, `/request-signoff`, `/signoff`. Sign-off is real: the code goes to the customer's contact and the backend prints it in its window in dev. |
| 212 | 2 | A | Approvals queue: draft work orders over the cost threshold (money only), cost breakdown, one-click decide | frontend: src/features/lead (approvals) | Costly-ticket demo path works | Depends: use fixtures until 144 (M2, Day 3) | `GET /approvals` and `POST /approvals/{id}/decide` answer fixed data (lead role). |

**Day 2: Tue 1 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 104 | 2 | A | Frontend CI/CD: lint, type-check, build, deploy to Static Web Apps; env config | frontend: .github/workflows + staticwebapp.config.json | PR preview URL + main deploys SWA | Depends: use fixtures until 101 (M5, Day 1) | the frontend base and its CI are Phase 0 work done in the frontend repo; this task adds the deploy to Static Web Apps (`staticwebapp.config.json` is prepared, nothing is deployed). |
| 205 | 2 | A | Mobile-first design system: 360 px → desktop layouts, 44 px touch targets, bottom nav, PWA manifest | frontend: src/components + src/styles | All screens pass the device checklist |  |  |
| 316 | 1 | A | Live ticket status in chat (SSE): triaged, engineer assigned, in progress, done | frontend: src/features/customer-chat | Status changes appear within 3 s | Depends: use fixtures until 117 (M3, Day 2) | `GET /chat/threads/{id}/stream` is a short finite SSE stream with the events `token`, `message`, `done`. |
| 402 | 2 | A | Upload widget: camera / gallery / file / drag-drop / paste, client resize, progress, retry | frontend: src/features/images | Camera opens directly on Android Chrome and iOS Safari | Depends: use fixtures until 401 (M5, Day 7) | `POST /uploads` takes JSON metadata (kind, content type, size) and returns the upload record; `GET /uploads/{id}/link` returns a short-lived link. Bytes go to Blob later (M5, task 401). |

### 9.2 Phase 2: Core modules real, first joined run (Wed 2 Dec to Thu 3 Dec): 14 SP


**Day 3: Wed 2 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 203 | 3 | A | Engineer Copilot chat UI: ticket context chip, streaming, photo via upload widget, record / citation / action cards | frontend: src/features/engineer/copilot | Restricted citation never rendered for uncertified user | Depends: use fixtures until 185 (M3, Day 2) | `/copilot/sessions`, `/messages` and `/stream` answer fixed data with one citation. |
| 528 | 3 | A | UX wireframes: customer chat, engineer screen, lead dashboard, admin (360 px first) | frontend: docs/ (wireframes) | Wireframes for all screens reviewed by team |  |  |
| 697 | 1 | B | Runtime config endpoint consumed by the app: feature flags, languages, limits; no constants in the UI | frontend: src/api + src/lib (runtime config) | Flag change shows in the app without a build | Depends: use fixtures until 690 (M2, Day 3) | `GET /api/v1/config/runtime` returns `{flags, languages, limits}`; the language list is still `TODO-M1`. |

**Day 4: Thu 3 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 214 | 2 | A | Admin: users, certifications, customer contacts, cost threshold | frontend: src/features/admin | Threshold change is admin-only | Depends: use fixtures until 114 (M3, Day 2) | `/admin/users`, `/admin/certifications`, `/admin/contacts` and `GET`/`PUT /admin/config/{key}` answer (config is real, the rest is fixture data). |
| 315 | 3 | A | Customer chat UI: OTP login, streaming chat, quick-reply chips, photo, summary card, ticket cards | frontend: src/features/customer-chat | Works on a phone browser end to end | Depends: use fixtures until 301 (M3, Day 6) | login with a one-time code: `POST /auth/otp/request` then `/auth/otp/verify` (phone or email). In dev the code is printed in the backend window. The refresh token is an httpOnly cookie; call `POST /auth/refresh` with credentials. |
| 571 | 2 | A | Streaming hook (SSE) for chat, notifications and ticket status with reconnect and resume | frontend: src/api + src/hooks (useSSE) | Chat keeps streaming after a dropped connection |  | all three streams (`/chat/threads/{id}/stream`, `/copilot/sessions/{id}/stream`, `/notifications/stream`) send `id`, `event` and JSON `data`, then end with `done`. Build reconnect and resume on top. |

### 9.3 Phase 3: Full flow wired, second joined run (Fri 4 Dec to Sat 5 Dec): 14 SP


**Day 5: Fri 4 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 211 | 3 | A | Lead ticket board (priority, status, SLA risk filters) + Ticket 360 timeline view | frontend: src/features/lead | Lead can open any ticket’s full trace | Depends: use fixtures until 118 (M3, Day 6) | `GET /lead/board` and `/lead/exceptions` answer fixed data; `GET /tickets/{id}/timeline` gives two events. |
| 660 | 2 | B | PWA service worker: offline shell, prefetch assigned jobs and visit packs, offline banner | frontend: src/hooks/useOffline + src/lib (offline) | Open job loads with no network | After your own: 202 | `POST /sync/batch` answers every operation as applied. |
| 713 | 2 | B | Storage resilience: request persistent storage, quota guard, compression, crash-safe writes, automatic re-prefetch if the browser clears data | frontend: src/hooks/useOffline + src/lib (offline) | Draft survives a forced app kill | After your own: 660 |  |

**Day 6: Sat 5 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 403 | 1 | B | Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge — login, chat, upload, Copilot, close-out | docs/ (device test notes) + frontend tests | Checklist green on 3 devices | After your own: 205, 402 |  |
| 582 | 3 | B | Frontend tests: component tests + Playwright end-to-end for customer chat, engineer Finish job and lead cost approval | frontend: tests/ (unit and e2e) | Three end-to-end flows pass against the dev backend | After your own: 204, 212 |  |
| 661 | 3 | B | Local drafts for the Finish wizard + queued photo uploads and sends with background sync and retry | frontend: src/hooks/useOffline + src/lib (offline) | Draft survives reload; queue syncs when back online | After your own: 660, 204 | `POST /sync/batch` answers every operation as applied. |

### 9.4 Phase 4: Fix, freeze, demo (Sun 6 Dec): 7 SP


**Day 7: Sun 6 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 215 | 1 | B | [Phase 2] Metric tiles read the latest eval-run JSON | frontend: src/features/lead | Numbers match eval report | Depends: use fixtures until 221 (M5, Day 7) |  |
| 645 | 3 | B | After-photo capture in the app only (no gallery) + QR / serial scan that must match the ticket asset + capture details sent with the photo | frontend: src/features/engineer/finish | Gallery upload not offered for the after photo; wrong QR blocks submit | Depends: use fixtures until 641 (M5, Day 9) After your own: 402 |  |
| 712 | 3 | B | Sync engine: connectivity detection, exponential backoff with jitter, resumable chunked uploads, failure classification (retry or reject), automatic replay | frontend: src/hooks/useOffline + src/lib (offline) | Queue drains by itself after reconnect; permanent failures are classified | Depends: use fixtures until 711 (M2, Day 9) After your own: 661 | `POST /sync/batch` answers every operation as applied. |

### 9.5 After 6 Dec: the rest of the scope: 34 SP


**Day 8: Mon 7 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 213 | 2 | B | Escalations inbox + audit log view with Undo | frontend: src/features/lead | Undo visible and audited | `GET /audit` and `POST /audit/{id}/undo` answer fixed data. |
| 334 | 1 | B | Feedback capture (rating + remark) in chat; shown on Ticket 360 | frontend: src/features/customer-chat | Feedback stored with ticket | `POST /tickets/{id}/feedback` accepts a rating and a comment. |
| 363 | 2 | B | Customer phone + email linking, contact management by admin | frontend: src/features/admin | Customer can log in by either | phone and email already work as login identifiers; contact management is the admin endpoints above. |
| 648 | 2 | B | Finish wizard step: "fix did not work" form with the required fields | frontend: src/features/engineer/finish | Form maps one to one to the failure API |  |

**Day 9: Tue 8 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 168 | 2 | B | retrieval_logs + KB admin page (documents, status, re-ingest button) | frontend: src/features/lead | Lead sees which chunks the AI used for any answer | `/kb/documents`, `/kb/sections/{chunk_id}` and `/kb/retrieval-logs` answer from fixtures. |
| 382 | 2 | B | Bot analytics: drop-off per slot, completion time, CSAT trend | frontend: src/features/lead (analytics) + backend: the module's `router.py` | Tiles on lead dashboard |  |
| 572 | 1 | B | Recommendation card on ticket detail: earlier fix, parts and how many times the same issue came again | frontend: src/features/engineer (ticket detail) + src/features/learning | Second ticket with the same fault shows the earlier fix |  |
| 605 | 1 | B | Deploy frontend to Static Web Apps with environment config; smoke test on phone and laptop | frontend: .github/workflows + staticwebapp.config.json | Customer, engineer and lead screens load on the deployed URL |  |
| 657 | 1 | B | Consent line and privacy notice in upload and location permission flow | frontend: src/features/images | Consent captured before the first photo |  |

**Day 10: Wed 9 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 324 | 3 | B | Engineer UI: offers inbox + Kanban (To-do, In progress, Review, Done) | frontend: src/features/engineer | Reject requires reason |  |
| 647 | 2 | B | Customer proof screen at sign-off: before and after photos, parts used, engineer name, then the OTP | frontend: src/features/engineer/finish | Customer cannot enter the OTP before seeing the evidence |  |
| 710 | 2 | B | Deterministic conflict rules: notes, photos, chats and failure reports are append-only; drafts merge by field clock; state changes are server-authoritative; superseded... | frontend: src/hooks/useOffline + src/lib (offline) | Same input always gives the same result |  |

**Day 11: Thu 10 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 342 | 3 | B | Admin panel: users/roles, customer session trace (bot → agent → engineer) | frontend: src/features/admin | One screen tells the whole story |  |
| 650 | 3 | B | Lead exception queue (money, safety, legal, proof flags only) + read-only learning report; location visible here only | frontend: src/features/lead (exception queue, learning report) | Queue shows only exceptions; digest opens from the queue | `GET /lead/exceptions` and `GET /learning/report` answer fixed data. |
| 682 | 1 | C | Offline tests: draft survives reload, queue syncs, duplicate send does not duplicate | frontend: src/hooks/useOffline + src/lib (offline) | Three offline scenarios pass |  |

**Day 12: Fri 11 Dec**, 4 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 573 | 1 | C | Accessibility + performance pass on mobile (Lighthouse mobile score at least 90, 44 px targets, contrast) | frontend: src/components + src/styles | Report attached; blockers fixed |  |
| 588 | 1 | C | Bug triage and fixes before Phase 1 demo (own area) | frontend: your own area | No open blocker in own area |  |
| 683 | 2 | C | Proof tests: blurry photo, reused photo, wrong QR, far-away location | tests/ in backend + frontend | Each case is flagged or blocked as designed |  |

**Day 15: Mon 14 Dec**, 2 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 232 | 2 | C | Demo script (starts in the customer chat), 3 scenarios, two rehearsals | docs/ (one-page note in the repo) | Demo runs in < 12 min without edits |  |

### 9.6 Who you coordinate with

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 582, they need 712, they need 713, you need 101, you need 221, you need 223 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | you need 114, you need 117, you need 118, you need 185, you need 192, you need 301 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | you need 143, you need 144, you need 331, you need 361, you need 627, you need 646 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | you need 162, you need 565 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

---


## 10. M5 Deepali

**Your guide:** `GUIDE_M5_Deepali.md`. **Your tasks:** 50, 97 SP. **Planned by 6 Dec:** 49 SP.

**Scope.** **Data and platform:** Azure resources, seeds and fixtures, the Intake graph, uploads and images, evaluation and the nightly regression gate, the auto-tuner, CI/CD, observability.

**You own.** Backend: `fixtures/`, `scripts/seed/`, `app/modules/images/`, `app/modules/agents/graphs/intake/`, `eval/`, `infra/`, deploy workflows (new files in `.github/workflows/` need M1), `docs/ENVIRONMENTS.md` in each repo.

**Start here.**
1. **Day 1 first:** Azure resources (101) and the expanded fixtures (151, 152). Write names (never secrets) into `team/SSOT.md` section 8 and `docs/ENVIRONMENTS.md`.
2. **Fixtures:** `fixtures/*.json` are yours. The contract test now treats the counts as **minimums**, so growing them is fine. Every record must still match the C1 schemas (`tests/contract/test_contract_files.py`). Never commit real phone numbers or emails: contacts in the repo stay placeholders (`example.invalid`); real contacts go in the private note (Part 8, S-6).
3. **Seeds (121 with M2):** Python programs in `scripts/seed/`, idempotent (run twice, nothing changes). Test rows start with `[T-<initials>]`.
4. **Intake graph (311, 314):** `app/modules/agents/graphs/intake/graph.py` is a shell with the standard `build(llm, checkpointer)`. Tests in `tests/graphs` run it with the Fake LLM.
5. **Images (401, 402):** `app/modules/images/router.py` answers fixed data; replace with the real upload service on the `BlobStore` port (Azure adapter exists, tested only with stubs).
6. **CI/CD and deploy:** `.github/` is foundation. New workflow files (deploy, nightly eval) are fine but need M1's approval. Python only inside workflow files: one tool call per `run` line.

**Your tests.** `uv run pytest -q tests/contract tests/graphs`, `-k ports`. First-run check: guide section 8.


### 10.1 Phase 1: Build against the contracts (Mon 30 Nov to Tue 1 Dec): 14 SP


**Day 1: Mon 30 Nov**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 101 | 3 | A | Provision Azure RG (India regions): PG Flex 16, Azure AI Search (KB index), Blob, Key Vault, ACR, Container Apps env, App Insights, Content Safety, SWA | backend: app/modules/images | All resources live in one RG in an India region; Search index fieldserve-kb-dev exists; team can connect |  | put the resource names (never secrets) in `team/SSOT.md` section 8 and `docs/ENVIRONMENTS.md`. The names of the environment variables the backend reads are in `.env.example`. Backend tests need no Azure resource. |
| 151 | 2 | A | Product catalogue: 5 models, ~50 fault codes, root-cause catalogue with fixes, parts BOM | backend: scripts/seed + fixtures/ | Catalogue JSON reviewed by M2/M3 |  | the fixtures hold the Part 6.3 starter set (2 models, 10 fault codes, 3 customers, 6 assets). Grow it; the contract test treats those counts as minimums. A new fixture file also needs a line in `tests/contract/test_contract_files.py` (file to schema) so it is validated against C1. |
| 152 | 2 | A | Installed base: 30 sites, 120 assets, contracts + response times, 3 depots, stock | backend: scripts/seed + fixtures/ | Counts match brief; seeded RNG | After your own: 151 | same fixtures rule as task 151; `svc.depots`, `svc.stock`, `svc.contracts` tables exist but are empty. |

**Day 2: Tue 1 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 154 | 2 | A | 300 historical work orders generated from the root-cause catalogue | backend: scripts/seed + fixtures/ | Each WO has fault code, cause, parts, hours | After your own: 152 | table `svc.work_orders_history` exists (migration 0001); `fixtures/` has no history file yet. |
| 156 | 3 | A | 60 labelled tickets with ground truth (+ ~10 error-screen photos, 8 above threshold) | backend: scripts/seed + fixtures/ | No ticket text copied from historical WOs | Depends: use fixtures until 155 (M3, Day 3) After your own: 154 | `eval/` is empty; labelled tickets are yours. |
| 530 | 2 | A | Azure deployment design: environments, identity, Key Vault references, networking, CI/CD per repo | docs/ (design note) | Deployment diagram + environment matrix reviewed |  |  |

### 10.2 Phase 2: Core modules real, first joined run (Wed 2 Dec to Thu 3 Dec): 14 SP


**Day 3: Wed 2 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 003 | 1 | A | Azure Communication Services email domain set-up | Azure portal (no code). Record domain in SSOT section 8 | OTP email arrives from our domain | After your own: 101 | the OTP-delivery port, its Fake and an empty `azure.py` exist; an email adapter is one file under `app/providers/otp_delivery/` (the ACS SDK needs M1's approval). |
| 153 | 1 | A | Engineers (~15) with skills/certifications + demo users for all roles | backend: scripts/seed + fixtures/ | At least 2 uncertified engineers for the demo | After your own: 151 | `fixtures/users.json` and `fixtures/roles.json` hold the four dev users and roles (placeholders). Real contacts never go in the repo (`example.invalid` and `PLACEHOLDER-*` only). |
| 303 | 2 | A | svc.customer_contacts seed + customer-scoped read APIs (own assets / tickets only) | backend: scripts/seed + fixtures/ | Another customer's asset id → 404 | Depends: needs 122 (M2, Day 2) | `svc.customer_contacts` exists and `fixtures/contacts.json` holds placeholders. Customer-scoped read APIs are not in the API contract: add them with a contract PR first. |
| 311 | 3 | A | Customer Intake graph: route_intent, identify_asset, dynamic slot filling with interrupts | backend: app/modules/agents | All mandatory slots filled before a ticket is created | Depends: needs 171 (M3, Day 1) After your own: 303 | the intake graph shell is `app/modules/agents/graphs/intake/graph.py` (same `build(llm, checkpointer)` as every graph); `tests/graphs` runs it with `FakeLLM`. |

**Day 4: Thu 3 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 304 | 1 | A | svc.site_contacts + sign-off contact choice in Intake; happy_otps.recipient_contact_id | backend: app/modules/agents/graphs/intake | Only the chosen contact receives the OTP | After your own: 303 | `svc.site_contacts` does not exist in migration 0001: add it in a new migration at the end of the chain (M1 reviews). Sign-off codes already use `app.otp_challenges` and the OTP service; there is no `happy_otps` table. |
| 314 | 2 | A | classify_severity (rules first, model explains) + confirm_summary + create_ticket via gateway | backend: app/modules/agents | Ticket appears in mock SMS and triage starts | Depends: needs 141 (M2, Day 3); needs 392a (M2, Day 1) After your own: 311 | the `ServiceSystem` port creates tickets in memory (`FakeServiceSystem.create_ticket`); the sms-mcp stub has `create_ticket`. |
| 529 | 2 | B | Evaluation design: metrics, labelled-ticket schema, acceptance thresholds, test matrix | docs/ (design note) | Thresholds agreed; test matrix covers each graph and the RAG pipeline |  |  |
| 602 | 1 | A | Environment and secrets matrix per repo (Key Vault references, .env.example, who can read what) | docs/ENVIRONMENTS.md in each repo | No secret in any repo; each repo has .env.example | After your own: 530 |  |
| 611 | 1 | B | Design image memory + proof of work: storage, hashes, camera-only capture, QR check, geofence flag, lead-only location | docs/ (one-page note in the repo) | One page + sequence diagram; privacy points listed |  |  |

### 10.3 Phase 3: Full flow wired, second joined run (Fri 4 Dec to Sat 5 Dec): 14 SP


**Day 5: Fri 4 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 312 | 1 | B | [Phase 2] Language mirroring (store original + English copy) | backend: app/modules/agents/graphs/intake | Hindi/Marathi input → correct English ticket | After your own: 311 |  |
| 603 | 1 | B | Release checklist, rollback steps and smoke tests for all three repos | docs/ (one-page note in the repo) | Checklist used for the Phase 1 release | After your own: 530 | CI runs `ruff`, `pytest` and the contract-version check; the release checklist is yours. |
| 614 | 1 | B | Design privacy: data map (photos, location, contacts), consent, purpose, retention, erasure (DPDP Act) | docs/ (one-page note in the repo) | Data map + consent wording ready for legal review |  |  |
| 640 | 2 | B | Vision confidence + fault-code check against the catalogue; low confidence triggers an automatic "please confirm the code" prompt | backend: app/modules/images | Code not in catalogue is never used silently | Depends: needs 182 (M1, Day 4) After your own: 611 |  |
| 667 | 2 | B | Held-out evaluation: 20 tickets and 20 questions written by real engineers (human input) + automatic paraphrase, typo and Hinglish variants made by a different generator | backend: eval/ | Held-out set never used for tuning; scores reported separately | After your own: 529 |  |

**Day 6: Sat 5 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 233 | 1 | B | README, runbook, deployed URLs, credentials handover | docs/ (one-page note in the repo) | New member can run locally in 15 min |  | the root `README.md` and `docs/plan/dev.md` already hold the run steps; extend them with the deployed URLs. |
| 313 | 2 | B | [Phase 2] Duplicate check (same asset, open, same fault; semantic match = stretch) → remind_existing | backend: app/modules/agents/graphs/intake | Repeat complaint becomes a reminder, not a ticket | After your own: 311 |  |
| 381 | 3 | B | Semantic duplicate detection + customer FAQ answers from public docs only | backend: app/modules/agents/graphs/intake | Dedupe precision ≥ 0.9; no internal doc ever cited |  |  |
| 696 | 1 | C | No-hardcode checks in CI: flag business numbers and strings in policy modules, config coverage test, defaults must have bounds | backend: app/modules/core (config) + config/registry | CI fails when a business value is hard-coded; the production profile refuses to start if any mock adapter (SMS, OTP delivery, service system) is... | Depends: needs 690 (M2, Day 3) | `.github/` is foundation: a new CI check needs M1's approval. |

### 10.4 Phase 4: Fix, freeze, demo (Sun 6 Dec): 7 SP


**Day 7: Sun 6 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Needs | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|---|
| 106 | 2 | C | OpenTelemetry → App Insights; dashboards for latency, errors, tokens; 5xx alert | backend: app/core (telemetry) + Azure portal | One trace_id visible across api, worker, mock-sms | Depends: needs 103 (M2, Day 5) | the JSON log format is `app/core/logging.py` (foundation). |
| 221 | 3 | C | Eval harness: replay 60 tickets (40 dev / 20 hold-out) → diagnosis acc, hours MAE, routing, autonomy (spec/metrics.md), cost | backend: eval/ | Report shows dev and hold-out side by side; hold-out run once by M5 | Depends: needs 178 (M3, Day 4) After your own: 156 | `eval/` is empty; the `app.eval_runs` table exists. |
| 401 | 2 | C | Upload API & service: POST /uploads, magic-byte sniff, HEIC → JPEG, re-encode, strip EXIF, Blob + attachments table, SAS read | backend: app/modules/images | Phone HEIC and laptop PNG both stored as clean JPEG |  | `app/modules/images/router.py` answers `POST /uploads`, `GET /uploads/{id}` and `/link` with fixed data; the `BlobStore` port has a Fake and an Azure adapter (tested with stub clients only). Table `app.uploads` exists. |

### 10.5 After 6 Dec: the rest of the scope: 48 SP


**Day 8: Mon 7 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 158 | 1 | C | Data generation note (method, seeds, validation checks) | docs/ (one-page note in the repo) | Note in /docs |  |
| 302 | 2 | C | Session resume: latest chat thread + open-ticket summary on login | backend: app/modules/agents/graphs/intake | Returning customer sees open tickets first |  |
| 371 | 3 | C | VNet-integrated Container Apps + private endpoints for PG, Blob, OpenAI, Key Vault | backend: app/modules/images | No public data-plane endpoints |  |
| 395 | 1 | C | MCP contract tests (pytest over HTTP) + MCP Inspector checklist + scope tests | backend: app/modules/mcp | Runs in CI on every PR | `tests/unit/test_mcp_stubs.py` already checks tool names, inputs and one call per tool for the sms and knowledge stubs, in process and over HTTP. |

**Day 9: Tue 8 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 105 | 3 | C | [Phase 2] Bicep templates for every resource + managed identity + Key Vault references | backend: .github/workflows + infra/ | Fresh RG can be recreated from Bicep in one command |  |
| 641 | 2 | B | Private Blob storage by ticket, SHA-256 + perceptual hash, short-lived links | backend: app/modules/images | No permanent public URL; hash saved with every photo | table `app.uploads` has `sha256`, `phash`, `blob_path`, `location`. |
| 642 | 2 | B | Reuse and anomaly detection: same photo on another ticket, capture far from the site (geofence), time mismatch; flags go to the exception queue | backend: app/modules/images | Reused photo flagged automatically |  |

**Day 10: Wed 9 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 107 | 2 | C | Production hardening: min replicas, scale rules, CORS allow-list, rate limits, final URLs | backend: .github/workflows + infra/ | URLs listed in README; scale rules verified |  |
| 351 | 2 | C | P2 eval: assignment rule tests, SMS OTP security tests, chatbot regression set | backend: app/modules/auth | Report appended to eval doc |  |
| 372 | 2 | C | Front Door + WAF in front of SWA and api | backend: .github/workflows + infra/ | OWASP rule set on, bot protection |  |
| 715 | 1 | C | Late-synced photos: use claimed and server time together, lower trust automatically instead of raising a queue item | backend: app/modules/images | Late photo is accepted with lower trust |  |

**Day 11: Thu 10 Dec**, 2 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 714 | 2 | C | Chaos tests: network flapping, app killed mid-upload, duplicate sends, clock skew, superseded ticket | backend: app/modules/tickets | No lost, duplicated or corrupted item in 50 runs |  |

**Day 12: Fri 11 Dec**, 2 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 678 | 2 | C | Dashboards for the new features: fast-path hits and shadow disagreement, duplicate rate, lessons by status, repeat-fault rate, reuse flags, cost | backend: app/modules/auth | Every metric on one dashboard |  |

**Day 13: Sat 12 Dec**, 2 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 222b | 2 | C | Runners: simulated customer, record-answer exact match, chat → ticket timer | backend: eval/ | Runs from CLI; scores reproducible |  |

**Day 14: Sun 13 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 223 | 2 | C | Tuning loop with agent owners; freeze prompts; final run | backend: eval/ + prompts/ | Targets met or gaps explained |  |
| 224 | 2 | C | Evaluation report (metrics, failure analysis, cost per ticket) | backend: eval/ (report) + docs/ | Report in /docs and linked from README |  |
| 644 | 3 | C | [Stretch, cut first] Visual image embedding (Azure AI Vision) alongside the caption for true visual similarity | backend: app/modules/images | Visual match beats caption-only on 10 test photos |  |

**Day 15: Mon 14 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 583 | 2 | B | End-to-end scenario tests across all three repos: chat to ticket, triage, engineer visit, finish, settle, new case learned | backend: app/modules/agents | Three demo scenarios pass without manual steps |  |
| 677 | 2 | C | Acceptance report: one command computes every agreed target from the eval harness | backend: tests/ + eval/ | Report shows pass / fail per target |  |
| 702 | 3 | C | Regression gate (nightly): replay the evaluation and replay sets with candidates on and off; promote from probation or demote automatically | backend: app/modules/tickets | Candidate that lowers any score is demoted by itself |  |

**Day 16: Tue 15 Dec**, 7 SP

| Task | SP | Tier | What | Where | Done when | Phase 0 built (what is left) |
|---|---|---|---|---|---|---|
| 589 | 1 | C | Bug triage and fixes before Phase 1 demo (own area) | backend: app/modules/agents | No open blocker in own area |  |
| 671 | 3 | C | Nightly automation: eval run, stale-case revalidation, retention, audit digest, cost report, synthetic end-to-end canary ticket | backend: app/modules/tool_gateway | A failing canary raises an alert |  |
| 695 | 3 | C | Auto-tuner (nightly): tunes bounded parameters (duplicate threshold, fast-path gate, probation length, top-k) from outcomes; applies only if evaluation does not regress... | backend: app/modules/learning | A bad tuning run is rolled back by itself |  |

### 10.6 Who you coordinate with

| With | For what | How and when |
|---|---|---|
| M3 Fatema | they need 151, they need 153, they need 303, they need 311, they need 583, they need 603 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 101, they need 106, they need 151, they need 152, they need 311, they need 401 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 101, they need 221, they need 223, they need 401, they need 583, they need 603 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 101, they need 154, they need 156, they need 583, they need 641, they need 702 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

---


## 11. Integration days, freeze and demo
**Integration Day 1, Thu 3 Dec, 15:00 to 18:00.** M1 leads, all join. Stop at the first failure and log it in SSOT section 10; every failed step gets an owner and a fix time in section 11.
| Step | Owner |
|---|---|
| 1. Log in as customer, engineer, lead, admin on the real backend | M2 |
| 2. Customer describes a fault in chat; Intake asks for missing details and shows a summary | M5, M4 |
| 3. Ticket created, webhook fires, Triage creates a work order or a draft that needs approval | M3, M2 |
| 4. Lead sees the approval and decides | M4, M2 |
| 5. Engineer sees the job and opens the visit pack | M4, M3 |
| 6. Engineer asks the Copilot; an answer streams back | M3, M1 |
| 7. Engineer finishes in the wizard; the customer receives an OTP by the chosen channel | M3, M2, M4 |
Pass = steps 1 to 5 on real data. Steps 6 and 7 may use fixtures; write which.

**Integration Day 2, Sat 5 Dec, all day**, from a clean pull of `main` on two laptops: Copilot answers with citations from the real index and shows a safety procedure as written (M1, M3); customer OTP sign-off closes the work order (M2, M4); photo upload visible on the ticket (M5, M4); offline visit pack (M4); change one config value in the admin screen with no deploy (M2, M4); learning path: write "not yet" where it is not built.

**Sun 6 Dec:** 12:00 freeze (only approved bug fixes), 14:00 rehearsal (each scenario twice with no manual fix), 17:00 M1 tags `release-6dec`.

**Demo scenarios** (teammates play customers and engineers): S1 customer reports a fault, ticket and work order created, lead approves a high-cost one. S2 engineer asks the Copilot, gets a cited answer and a safety procedure as written. S3 engineer finishes, customer signs off with the OTP, work order closes. S4 same case twice, second linked and not ingested again (after 6 Dec if late). S5 failed fix becomes a lesson (after 6 Dec). S6 offline and sync (basic).

---

## 12. Where the guides and the plan differ from what was built
Use this table when a guide line looks wrong. Phase 0 changed these on purpose.
| Guide or plan says | What is true now |
|---|---|
| Python 3.12 (D-010) | **Python 3.11 or newer** (D-019). Node 22 LTS is unchanged |
| `app/api/v1/...` as the place for routes | Routes live in the module's `router.py`: `app/modules/<name>/router.py` (structure file, change 4). All routes are served under `/api/v1` |
| Dockerfile for the API and worker (task 102) | No Docker on laptops (D-017). A `deploy/Dockerfile` is built only in CI, later |
| `README steps 1 to 6`, "ask M1 for the `.env` values" | The backend README has exactly 6 steps and needs **no `.env`** to run in dev; real values are only for Azure and the shared database |
| Login by email OTP only (task 301) | Login by **phone number or email** plus a one-time code through the OTP-delivery port (D-020). OTP length is 6 (D-021) |
| "Do not run any migration, tables already exist" | True for the shared database once M1 has run `db_init.py` and `alembic upgrade head`. Local dev needs no database |
| "12 states" in the state machine (task 170) | The 12 states are a **DRAFT** in `spec/states.yaml` until M1, M2, M3 and M4 approve (D-026) |
| sms-mcp tool names | DRAFT names in `contracts/mcp/sms-mcp.json`; M2 confirms on Day 1 (D-026) |
| Business values (cost threshold, timers, retry, budgets, SLA) | Not in the plan: they are `TODO-M1` in `config/registry.yaml`. Known from the plan and guide task texts: OTP length 6 (M1), OTP expiry 600 s, OTP attempts 5, access token 15 min, refresh token 7 days and lockout after 5 failed logins (task 113), retention 12 months, duplicate threshold 0.92, chunk about 400 tokens, 15 % overlap, embed batch 16, config reload 60 s |
| Azure adapters for Blob and OpenAI | Built and unit-tested with stubs; not yet tried against real Azure. Other ports have a Fake only |
| Test database | Tests start their own throwaway PostgreSQL 16 with `pgserver` (D-022); no install, no Docker, no Azure needed |
| Fixture counts | The contract test treats the Part 6.3 counts as **minimums**; M5 may grow the data from Day 1 |
| Teammates' real contacts for OTP | Never in the repo. `fixtures` hold `PLACEHOLDER-*` and `example.invalid` values; the real contacts stay in a private note (Part 8, S-6) |
