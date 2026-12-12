# FieldServe AI: how we build it (dev.md)

**Owner:** M1 Siddharaj. **Plan version 2.0 (6 Dec 2026). Deadline: Sun 20 Dec 2026.** Read next to the root `README.md`.
This page says **which phase each person is in, what Phase 0 already built for them, and how to work end to end**.
The task lists are NOT copied here any more: they live in each person's guide (`GUIDE_M1` to `GUIDE_M5`, same folder),
which are the same files everybody was given. Task counts below are read from those guides.

Sources: `FieldServe_Master_Plan.md` (Parts 1 to 7), `AGENT_CONTEXT_M1_Siddharaj.md`, the five guides, `team/SSOT.md`, `team/DECISIONS.md`.
Why Phase 0 is built this way, with the answers to the usual questions: `PHASE0_EXPLAINED.md`.

---

## 1. Where we are
**Dates:** Day 1 = Mon 7 Dec ... Day 14 = Sun 20 Dec. Integration Day 1 = Sat 12 Dec, Integration Day 2 = Wed 16 Dec, freeze Sun 20 Dec 12:00, rehearsal 14:00, tag `release-20dec` 17:00.
Today (10 Dec) is Day 4: the first day of Phase 2.

### Phase 0 against the plan (Part 4.1 and 4.3)
| Item | State |
|---|---|
| B1 folder structure, READMEs, no Docker | Done |
| B2 FastAPI app, settings, JSON logs, RFC 7807, `/health` | Done |
| B3 database roles and per-request user context | Done: five roles (`app`, `agent`, `worker`, `ingest`, `migrator`) in `scripts/db_init.py`; per-transaction context in `app/db/rls.py` |
| B4 one migration with every table | Done: `0001` creates the tables; `0002` pgvector `kb.chunks`; `0003` review columns; `0004` row-level security (FORCE). Tested on a throwaway PostgreSQL 16 with pgvector. **Not yet run on the shared database** |
| B5 config service | Done: typed, bounded, versioned, audited, reloads within 60 s |
| B6 ports and Fakes (7 ports, Notifier is in-app only) | Done. Real adapters: Blob, OpenAI chat and embeddings (stub-tested), pgvector VectorStore, in-app Notifier |
| B7 review endpoint stub and the 48-hour rule | Done: `request-review`, `review`, config `review.deadline_hours` (48), job `review_deadline` (stub handler) |
| B8 startup guard | Done: production refuses Fakes and a missing `JWT_SECRET`; fixture users cannot log in on production |
| B9, B10 endpoints from fixtures, dev login | Done: all 59 operations of C1 answer, roles come from the contract file |
| B11, B12 graph shells, MCP stubs, worker | Done |
| B13 tests and CI | Done: 274 tests; `.github/workflows/ci.yml` |
| B14, B15 fixtures and contracts C1 to C9 | Done as version 2.0.0 (**not merged yet**: breaking change CC-002 waits for consumer approvals). C4 states and sms-mcp names are a DRAFT |
| B16 README, `.env.example` | Done |
| B17 extension points, change drills | Done: drills (a) to (d) and (f) pass; (e) is the frontend drill |

**Still open before the tag `phase0-v1` (M1):** frontend base F1 to F9, the minimal ingestion repo (README, `contracts/kb_chunks.md`, CI placeholder), merging the contract PR, branch protection with Code Owners, the hand-off message, running `db_init.py` and `alembic upgrade head` on the shared Postgres once M5 creates it (task 101), and SSOT section 8.

### What Phase 0 already built that the plan schedules later (starting points for the owners)
These are working stubs with the right names. The owner reviews, replaces the inside and keeps the contract. Nobody has to start from zero.
| Task | Owner | What already exists |
|---|---|---|
| 690, 691 config service and values | M2 | `app/core/config_service` (foundation code); `config/registry.yaml` has the keys, 20 values are still `TODO-M1` |
| 724 calculator tool set | M2 | `app/modules/mcp/servers/calculator` (`sum`, `multiply`, `percent`, `hours_to_sla`) and `contracts/mcp/calculator-mcp.json` |
| 721 RLS design note | M1 | `docs/RLS.md` |
| 722 RLS roles, context, policies | M2 | Roles in `db_init.py`; policies and FORCE in migration `0004` (kb first, then tickets, chat, uploads, location log); `app/db/rls.py`. Left: set the context on every API request, policies for the agent tables |
| 723 RLS leakage tests | M5 | `tests/integration/test_rls_and_adapters.py` (customer, engineer, lead, agent, ingest, no caller) |
| 726 serve the built frontend | M2 | `app/core/static.py` and the `FRONTEND_DIST` setting. Left: the CI step that downloads and copies the build |
| 331, 332, 193 customer review | M2 | `POST /jobs/{id}/request-review` (in-app notice, 48 h deadline) and `/review` (stars, text, fixed yes or no; yes closes, no reopens); job type `review_deadline`. Left: database writes, the real job, Settle |
| 117, 341 notifications | M3 | `Notifier` port, Fake, and the real in-app adapter `app/providers/notifier/inapp.py`; `/notifications` routes answer fixed data |
| 301 customer login | M3 | `POST /auth/login`: customer = registered phone AND email; staff = email and password (scrypt, no new package); role entry check. Left: users from `app.users`, registering contacts |
| 114 RBAC dependency | M3 | Roles from the contract file (`guard("<operationId>")`), roles are data |
| 171, 116 graph state, job queue | M3 | Four graph shells with the Postgres checkpointer; queue and worker (`app/jobs/runner.py`) |
| 725 estimate node | M3 | Calculator tool exists; the node is M3's |
| 720 pgvector migration | M1 | `0002_kb_pgvector.py`; C2 is `contracts/kb_chunks.md` (version 2.0.0) |
| 165, 162 vector store and hybrid search | M1 | `VectorStore` port with `search` (pgvector) and `search_keyword` (full text); Fake and `pgvector.py` adapters; the Fake embedder gives 1,536 numbers |
| 727 upload API | M1 | `app/modules/kb_admin`: `POST /kb/uploads`, `GET /kb/ingestion-runs`; job type `ingest_run` (stub) |
| 393 knowledge-mcp | M1 | Stub server at `app/modules/mcp/servers/knowledge`, contract tested |
| 392a sms-mcp | M2 | Stub server and DRAFT tool names; a work order at or above the cost threshold needs an approval reference |

---

## 2. The phases
| Phase | Dates | Goal | Gate |
|---|---|---|---|
| **0** | Sun 6 Dec night | M1 builds the base | Part 4.3 true, tag `phase0-v1` |
| **1** Build on contracts | Mon 7 to Wed 9 Dec (Day 1 to 3) | First blocks against contracts and fixtures. Azure ready. Ingestion starts | Day 1 to 3 tasks Done and merged; Azure names in SSOT 8; fixtures grown; seed loaded; no contract PR open |
| **2** Core real | Thu 10 to Sat 12 Dec (Day 4 to 6) | Login, seeds, mock service system, webhook, Triage, Intake, approvals, Copilot endpoint, chat and lead screens | Day 4 to 6 Done; **Integration Day 1 Sat 12 Dec 15:00 to 18:00**; no migration waiting; M1 notes the backup time |
| **3** Full flow | Sun 13 to Wed 16 Dec (Day 7 to 10) | Real knowledge base, cited answers, finish and customer review, learning starts, offline basics | Day 7 to 10 Done; **Integration Day 2 Wed 16 Dec** from a clean pull on two laptops |
| **4** Learning, fix, freeze, demo | Thu 17 to Sun 20 Dec (Day 11 to 14) | Learning, self-healing, proof, offline, hardening; bugs first | Freeze 12:00; rehearsal 14:00; tag `release-20dec` 17:00 |

**Every day:** 09:30 stand-up, 09:40 pull `main`, 13:30 pull again, 18:00 merge window closes, 18:30 end-of-day update, 18:45 M1 posts `MAIN GREEN` or `MAIN RED <why>`.

## 3. Who is in which phase
Everyone works all 14 days. Totals: M1 83 SP and 47 tasks, M2 90 SP and 48 tasks, M3 96 SP and 50 tasks, M4 94 SP and 46 tasks, M5 90 SP and 47 tasks.

| Person | Phase 1 (Day 1 to 3) | Phase 2 (Day 4 to 6) | Phase 3 (Day 7 to 10) | Phase 4 (Day 11 to 14) |
|---|---|---|---|---|
| M1 Siddharaj | 18 SP, 9 tasks | 18 SP, 9 tasks | 24 SP, 15 tasks | 23 SP, 14 tasks |
| M2 Gauri | 21 SP, 11 tasks | 21 SP, 11 tasks | 28 SP, 15 tasks | 20 SP, 11 tasks |
| M3 Fatema | 21 SP, 11 tasks | 21 SP, 10 tasks | 28 SP, 15 tasks | 26 SP, 14 tasks |
| M4 Priyanshu | 21 SP, 10 tasks | 21 SP, 10 tasks | 28 SP, 14 tasks | 24 SP, 12 tasks |
| M5 Deepali | 21 SP, 10 tasks | 21 SP, 13 tasks | 28 SP, 15 tasks | 20 SP, 9 tasks |

| Person | Phase 1 | Phase 2 | Phase 3 | Phase 4 |
|---|---|---|---|---|
| M1 | Ingestion repo, loader, parser, pgvector migration, RLS note, vector store, chunker, embedder | Hybrid retrieval, upserter, Copilot fix path and cited answer, provider adapters, bulk ingest | Knowledge MCP, upload API, retrieval design, learning trigger and duplicate checks, fast path | Settle-to-ingestion, self-healing, scoring, packaging, ingestion tests, catalogue |
| M2 | Personas, config service and values, calculator tools, settings, svc schema and seeds, mock SMS API, Tool Gateway, approvals | CI/CD, Settle, customer review, 48-hour rule, audit, MCP client, RLS roles and policies, sms-mcp, serve the frontend | Undo, visit pack, policy rules, sync API, reservations, consent, policy engine, cost guard | SSO, deploy, proof enforcement, retention, security review, load test |
| M3 | RBAC, notifications, safety set, graph state, job queue, Copilot API, visit log, webhook, Triage nodes, estimate node | Corpus handover, estimate checker, assign engineer, state machine, threshold router, safety guard, diagnose, policy module, timers | Ticket 360, customer login, eval sets, Copilot intents, failure capture, offers prep, language | Prompt store, graph wiring, fast path wiring, offers, graph tests, in-app notifications, self-healing sim |
| M4 | Engineer jobs, Finish wizard, upload widget, CI, design system, approvals queue, role entries, wireframes, SSE hook, notification bell | Copilot UI, admin, live status, runtime config, lead board, customer chat with login, device tests, PWA, local drafts | After-photo, sync engine, review data, tests, knowledge upload page, escalations, consent, KB admin page | Offers inbox, proof and review screen, offline tests, demo script, admin panel, accessibility |
| M5 | Azure, catalogue, installed base, work-order history, labelled tickets, deployment design, engineers, customer APIs, Intake graph | Site contacts, severity, upload API, image design, privacy design, telemetry, eval design, release checklist, held-out eval, eval harness, RLS leakage tests | IaC, language mirroring, duplicates, hardening, runbook, network lock-down, MCP contract tests, tuning, private Blob, anomalies | Evaluation report, regression gate, acceptance report, gates, chaos tests, end-to-end tests, nightly automation |

---

## 4. Working method for everybody
**Before a task:** open its row in your guide (Why, How, Done when, Needs). If it needs someone's task, use fixtures until their `HANDOVER`. Never wait idle.

**One task, backend:**
```
git checkout main
git pull
git checkout -b feature/FSA-123-short-name        # one branch per task
uv sync --frozen                                   # only when pyproject.toml or uv.lock changed
# ... write the code in YOUR folder, with a test ...
uv run ruff check .
uv run pytest -q
git add <your files>
git commit -m "FSA-123: what changed"
git push -u origin feature/FSA-123-short-name      # open a pull request with the template
```
**Done means (Part 2.5):** the Done-when check passes; a test is written and green locally and in CI; one teammate who is not the author approved and you merged; docs updated if usage changed; your row added to `team/CHANGELOG.md`; the task set to Done in `team/SSOT.md` section 6; `HANDOVER FSA-123 merged. Use: <one line>. Contract change: none.` if anyone depends on it.

**Blocked?** Within 30 minutes post `BLOCKED FSA-<n> by <who>. I need <what> by <time>.` The person answers in 1 hour, M1 decides in 2. Meanwhile use fixtures or the next task.

**Rules that never bend:**
- One owner per folder (`.github/CODEOWNERS`). Foundation paths (`docs/FOUNDATION.md`): only M1; ask with `FOUNDATION CHANGE: what, why`.
- Contracts change only by their own pull request (Part 6.4). **A new endpoint goes into `contracts/openapi/fieldserve.v1.yaml` first**: the contract test fails on any route that is not in the file and on any entry that is not built.
- Migrations: new file at the end of the chain, never edit an older one; apply only from an up-to-date `main`, then post `MIGRATED <revision>`. Seeds are idempotent. Test rows start with `[T-<initials>]`.
- A new package needs M1's approval and a row in `team/DECISIONS.md`.
- No shell scripts. No hard-coded business number or message: use `config/registry.yaml` or the prompt store. Roles are data.
- **No containers, no Docker. No OTP, SMS or email: notifications are in-app (D-023).** Vectors only in `kb.chunks.embedding` (D-019). Mocks only in dev; production refuses them.
- Never commit secrets, `.env`, or real customer, phone or email data.

**Running on your laptop:** `uv sync --frozen`, `uv run pytest -q`, `uv run uvicorn app.main:app --reload`. The tests start their own throwaway PostgreSQL 16 **with pgvector** (`pgserver`, from your user folder, no install, no admin rights), so the whole database layer, row-level security and vector search can be tested locally. This is a documented exception to "no local Postgres" in D-017; the shared database stays on Azure. Use Azure only for what cannot run locally (Foundry, Content Safety, the shared dev environment).

---

## 5. Backend cheat sheet
| To add | Do (no foundation edit) | Test with |
|---|---|---|
| Endpoint | Add it to the C1 file first (contract PR), then the route in your module's `router.py` with `dependencies=guard("<operationId>")` | `uv run pytest -q tests/contract` |
| Module | Folder `app/modules/<name>/` with `router.py` (found by folder name) and a README | contract and skeleton tests |
| Config value | One entry in `config/registry.yaml`; read with `get_config_service().get("key")` | `tests/unit/test_config_service.py` |
| Outside service | One file `app/providers/<port>/<name>.py` with `IS_FAKE` and `create()`; select with `ADAPTERS__<PORT>=<name>` | `tests/unit/test_ports.py` |
| Graph | Folder under `app/modules/agents/graphs/` with `graph.py` (`build(llm, checkpointer=None)`) and one line in `app/modules/agents/registry.py` | `tests/graphs` with `FakeLLM` |
| MCP tool set | Folder under `app/modules/mcp/servers/` with `server.py` (`build()`), one line in `app/modules/mcp/registry.py`, and a contract file in `contracts/mcp/` | `tests/unit/test_mcp_stubs.py` |
| Job type | Handler `app/jobs/handlers/<type>.py` with `handle(payload)` and one entry in `contracts/jobs.yaml` | `tests/integration/test_jobs_and_checkpointer.py` |
| Table | New migration at the end of the chain with upgrade and downgrade | `tests/integration/test_database.py` |
| Policy on a table | Migration with `CREATE POLICY`, read `docs/RLS.md` first | `tests/integration/test_rls_and_adapters.py` |
| Role | A row in the role data plus an entry in the endpoint's `x-roles` | `tests/unit/test_auth_flows.py` |

**Foundation you call:** config `get_config_service()`; audit `get_audit_writer()`; ports `registry.get_adapter("llm")`; roles on a route `guard("<operationId>")`; the caller `Claims` (`sub`, `role`, `customer_id`, `engineer_id`); database with row-level security `rls_transaction(engine, RlsContext.from_claims(claims))` from `app.db.rls`; paging `paginate(items, limit, cursor)`; errors `raise HTTPException(status, "message")` (becomes RFC 7807).

**Login (D-023, no code):** a customer sends the registered **phone and email together**; staff send **email and password**; the optional `role` is the login entry used. Dev only: `POST /auth/dev-login`; the dev staff password is `fieldserve-dev` (fixtures only, never used on production, where fixture users cannot log in). **Review:** `POST /jobs/{id}/request-review` then `POST /jobs/{id}/review` with `stars`, `text`, `fixed`.

**Browser access:** dev allows the Vite dev server with cookies. In production the backend serves the built app itself (`FRONTEND_DIST`), so no CORS is needed.

---

## 6. Start here, per person
Open your guide, do its section 8 first-run check, then work the days in order. What Phase 0 gives you:

**M1 Siddharaj.** Finish Phase 0 (section 1). Day 1 to 3 tasks: 524, 540, 541, 542, 720 (done), 721 (done: `docs/RLS.md`), 165, 543, 544. Your open decisions (AGENT_CONTEXT section D): embedding size (1,536 is built in), RLS scope (kb first is built), hosting target, ingestion trigger (`ingest_run` is built), login strength, and one Python version.

**M2 Gauri.** Read `docs/RLS.md`, then 722: the roles, FORCE policies and `app/db/rls.py` exist; you add the context on every request and the agent-table policies. 724 calculator is built; 726 `app/core/static.py` is built. 331 and 332: the endpoints are stubs with the right rules.

**M3 Fatema.** 301: customer and staff login is built; you add registered contacts and sign-up. 117 and 341: use the in-app notifier adapter (`ADAPTERS__NOTIFIER=inapp`, needs `DATABASE_URL`). 725: call the calculator tools. 124 needs a contract entry before the route.

**M4 Priyanshu.** Copy the contract files (README section 5). One login entry per role: customer phone and email, staff email and password; no code step anywhere. Review form: `stars`, `text`, `fixed`. Knowledge page: `POST /kb/uploads`, `GET /kb/ingestion-runs`. Notifications come from `GET /notifications` and the stream.

**M5 Deepali.** Fixtures are yours (counts in the test are minimums). `docs/RLS.md` and `tests/integration/test_rls_and_adapters.py` are the start of 723. Secrets matrix (602): the variable names are in `.env.example`, including one database password per role.

---

## 7. Integration days, freeze and demo
**Integration Day 1, Sat 12 Dec 15:00 to 18:00.** M1 leads. Stop at the first failure and log it in SSOT section 10.
1. Log in as customer, engineer, lead, admin on the real backend (M2).
2. Customer chats; Intake asks for missing details and shows a summary (M5, M4).
3. Ticket created, webhook fires, Triage creates a work order or a draft that needs approval (M3, M2).
4. Lead sees the approval and decides (M4, M2).
5. Engineer sees the job and opens the visit pack (M4, M3).
6. Engineer asks the Copilot; an answer streams (M3, M1).
7. Engineer finishes; the customer gets an in-app alert and submits stars, review and "Is the problem fixed?" (M3, M2, M4).
Pass = steps 1 to 5 on real data; steps 6 and 7 may use fixtures (write which).

**Integration Day 2, Wed 16 Dec,** from a clean pull on two laptops: Copilot cites the real pgvector knowledge base and shows a safety procedure as written; review yes closes, no reopens, 48 hours without a review closes flagged "no review"; photos; offline visit pack; a config change in the admin screen takes effect with no deploy; learning steps marked "not yet" if not Done.

**Sun 20 Dec:** 12:00 freeze, 14:00 rehearsal (each scenario twice, no manual fix), 17:00 tag `release-20dec`.
Demo scenarios: S1 customer reports a fault, ticket and work order, lead approves a high-cost one. S2 Copilot cited answer and safety procedure as written. S3 engineer finishes, the customer submits the review in the app, the work order closes (a no-review case closes after 48 hours). S4 same case twice, linked and not ingested twice. S5 failed fix becomes a lesson. S6 offline and sync. S7 a lead uploads a manual on the Knowledge page, it is ingested and the Copilot cites it. S8 an estimate with a wrong sum is caught by the checker.

---

## 8. What the older text says that is no longer true
Old notes, old guides and tracker text may still mention these. Ignore them.
| Old | Now |
|---|---|
| Azure AI Search, vectors outside Postgres | pgvector in Postgres, table `kb.chunks`, contract `contracts/kb_chunks.md` (D-019) |
| OTP, SMS, email, Azure Communication Services | In-app notification and alert; customer review; login by registered contact (D-023) |
| Docker, Container Apps, ACR, Static Web Apps, Front Door | No containers; one server serves the API and the built frontend (D-017, D-021) |
| Azure OpenAI | Microsoft Foundry behind the `LLM` and `Embedder` ports |
| Two database roles | Five: `app`, `agent`, `worker`, `ingest`, `migrator`, with FORCE row-level security |
| `request-signoff` and `signoff` | `request-review` and `review` (stars, text, fixed) |
| Dates 30 Nov to 6 Dec | Dates 7 to 20 Dec |
