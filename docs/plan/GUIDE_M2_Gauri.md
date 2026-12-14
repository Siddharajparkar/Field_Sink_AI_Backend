# Guide for M2 Gauri

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 48 tasks, 90 SP. All of it is planned by Day 14 (Sun 20 Dec).
**Already done (Day 1 of the old plan):** 113 Auth, 392a sms-mcp schemas and stub, 613 approval-automation design. 102 (Dockerfile) is done but **dropped**: we do not use containers now. Merge your finished work onto the new Phase 0 skeleton in the first hour of Day 1.

## 1. Your scope
You own the **core backend**: login and roles, the config service, the mock service system (the system of record for tickets and work orders), the Tool Gateway (the only safe way for agents to change data), the `sms-mcp` server, approvals, audit and undo, the Settle job, customer review, the sync API, privacy and the policy engine.

## 2. What you own
**Folders:**
- backend: `app/modules/auth/`, `app/modules/mock_sms/`, `app/modules/tool_gateway/`, `app/modules/mcp/` (client and `servers/sms`), `app/core/` config, `app/modules/sync/`
- `config/registry.yaml`
- `contracts/mcp/sms-mcp.json`

**Tables:** `app.users`, `app.refresh_tokens`, `app.config_*`, `app.policy_rules`, `app.safety_tags`, `app.approvals`, `app.audit_log`, `app.idempotency_keys`, `app.signoffs`, `app.consents`, `svc.tickets`, `svc.work_orders`, `svc.work_order_parts`, `svc.depots`, `svc.stock`

**Contracts:** C1 (after Phase 0), C3 `sms-mcp`, C5 config registry

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

## 3. What you get from Phase 0
- Backend repo with the app, the migration with **every table already created**, ports with Fake adapters, the config service skeleton, endpoints answering from fixtures, graph shells, MCP stubs, worker entry, CI green.
- All contracts in `contracts/` and the fixtures in `fixtures/`.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 158b | 155 Corpus: hand over the existing manuals, SOPs and... | M3 Fatema | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 115 | 114 RBAC dependency (customer, engineer, lead, admin)... | M3 Fatema | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 121 | 151 Product catalogue: 5 models, ~50 fault codes... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 121 | 152 Installed base: 30 sites, 120 assets, contracts +... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 103 | 101 Provision Azure resource group (India regions)... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 331 | 117 Notifications table + SSE stream + “ticket done /... | M3 Fatema | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 331 | 311 Customer Intake graph: route_intent... | M5 Deepali | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 391 | 171 LangGraph state, Postgres checkpointer... | M3 Fatema | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 722 | 721 RLS design note: DB roles (app, agent, worker... | M1 Siddharaj | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 722 | 720 pgvector migration: extension, kb.chunks (text... | M1 Siddharaj | Day 2 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 662 | 401 Upload API & service: POST /uploads, magic-byte... | M5 Deepali | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 726 | 104 Frontend CI: lint, type-check, test, npm build... | M4 Priyanshu | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 174 | 173 diagnose + validate_evidence (structured output... | M3 Fatema | Day 6 (Sat 12 Dec) | Take the next task and raise a blocker |
| 552 | 545 Upserter: id doc:section:chunk, content-hash... | M1 Siddharaj | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 711 | 170 spec/states.yaml + transition engine + property... | M3 Fatema | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 620 | 610 Design self-healing: failure signals, attribution... | M3 Fatema | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 620 | 611 Design image memory + proof of work: storage... | M5 Deepali | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 620 | 612 Design fast path: tier 1 exact + symptom match... | M1 Siddharaj | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 655 | 614 Design privacy: data map (photos, location... | M5 Deepali | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 626 | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 626 | 564 Duplicate outcome: do not ingest; link the work... | M1 Siddharaj | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 670 | 171 LangGraph state, Postgres checkpointer... | M3 Fatema | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 670 | 106 OpenTelemetry → App Insights; dashboards for... | M5 Deepali | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 604 | 603 Release checklist, rollback steps and smoke tests... | M5 Deepali | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 646 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 646 | 192 engineer_review interrupt + confirm API (edit... | M3 Fatema | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 656 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 635 | 563 Semantic near-duplicate check: embed the case... | M1 Siddharaj | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 158b 30 scripted customer personas with slot truth | M5 Deepali | 222b | Day 1 (Mon 7 Dec) |
| 690 Config service: typed schema with bounds... | M3 Fatema | 692 | Day 1 (Mon 7 Dec) |
| 690 Config service: typed schema with bounds... | M3 Fatema | 693 | Day 1 (Mon 7 Dec) |
| 690 Config service: typed schema with bounds... | M5 Deepali | 696 | Day 1 (Mon 7 Dec) |
| 690 Config service: typed schema with bounds... | M4 Priyanshu | 697 | Day 1 (Mon 7 Dec) (they use fixtures first) |
| 690 Config service: typed schema with bounds... | M1 Siddharaj | 698 | Day 1 (Mon 7 Dec) |
| 690 Config service: typed schema with bounds... | M5 Deepali | 702 | Day 1 (Mon 7 Dec) |
| 724 Calculator tool set in the MCP layer: sum... | M3 Fatema | 725 | Day 1 (Mon 7 Dec) |
| 121 svc schema + migrations + staged idempotent seed... | M3 Fatema | 394 | Day 2 (Tue 8 Dec) |
| 122 Mock SMS REST API: assets, history, contracts... | M3 Fatema | 172 | Day 2 (Tue 8 Dec) |
| 122 Mock SMS REST API: assets, history, contracts... | M3 Fatema | 124 | Day 2 (Tue 8 Dec) |
| 122 Mock SMS REST API: assets, history, contracts... | M5 Deepali | 303 | Day 2 (Tue 8 Dec) |
| 141 Tool Gateway module: schema, policy, idempotency... | M3 Fatema | 177 | Day 3 (Wed 9 Dec) |
| 141 Tool Gateway module: schema, policy, idempotency... | M5 Deepali | 314 | Day 3 (Wed 9 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M3 Fatema | 176b | Day 3 (Wed 9 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M3 Fatema | 177 | Day 3 (Wed 9 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M3 Fatema | 194 | Day 3 (Wed 9 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M4 Priyanshu | 212 | Day 3 (Wed 9 Dec) (they use fixtures first) |
| 158c 30 Copilot record questions generated from seed... | M5 Deepali | 222b | Day 3 (Wed 9 Dec) |
| 103 Backend CI/CD (no containers): ruff + pytest... | M5 Deepali | 106 | Day 4 (Thu 10 Dec) |
| 193 Settle job: on review submitted or 48 h without... | M3 Fatema | 194 | Day 4 (Thu 10 Dec) |
| 193 Settle job: on review submitted or 48 h without... | M1 Siddharaj | 560 | Day 4 (Thu 10 Dec) |
| 193 Settle job: on review submitted or 48 h without... | M3 Fatema | 581 | Day 4 (Thu 10 Dec) |
| 331 Customer review at job end: in-app notification +... | M4 Priyanshu | 334 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 331 Customer review at job end: in-app notification +... | M4 Priyanshu | 204 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 391 MCP client wrapper: allow-lists per graph... | M3 Fatema | 693 | Day 5 (Fri 11 Dec) |
| 722 RLS roles + per-transaction context in the DB... | M5 Deepali | 723 | Day 5 (Fri 11 Dec) |
| 392 sms-mcp server (FastMCP, stateless Streamable... | M3 Fatema | 187 | Day 6 (Sat 12 Dec) |
| 392 sms-mcp server (FastMCP, stateless Streamable... | M5 Deepali | 395 | Day 6 (Sat 12 Dec) |
| 392 sms-mcp server (FastMCP, stateless Streamable... | M3 Fatema | 186 | Day 6 (Sat 12 Dec) |
| 143 Undo endpoint with version-conflict detection... | M4 Priyanshu | 213 | Day 7 (Sun 13 Dec) (they use fixtures first) |
| 694 Policy rules as data (rule format + evaluator)... | M5 Deepali | 700 | Day 7 (Sun 13 Dec) |
| 711 Sync API: batch apply, state-machine validation... | M4 Priyanshu | 710 | Day 8 (Mon 14 Dec) (they use fixtures first) |
| 711 Sync API: batch apply, state-machine validation... | M4 Priyanshu | 712 | Day 8 (Mon 14 Dec) (they use fixtures first) |
| 711 Sync API: batch apply, state-machine validation... | M5 Deepali | 715 | Day 8 (Mon 14 Dec) |
| 620 Migration: recommendations... | M3 Fatema | 621 | Day 9 (Tue 15 Dec) |
| 620 Migration: recommendations... | M3 Fatema | 622 | Day 9 (Tue 15 Dec) |
| 620 Migration: recommendations... | M1 Siddharaj | 625 | Day 9 (Tue 15 Dec) |
| 620 Migration: recommendations... | M5 Deepali | 641 | Day 9 (Tue 15 Dec) |
| 655 Consent records and privacy notice versions... | M4 Priyanshu | 657 | Day 9 (Tue 15 Dec) (they use fixtures first) |
| 626 Policy engine: money, safety and legal decisions... | M3 Fatema | 680 | Day 10 (Wed 16 Dec) |
| 627 Weekly transparency report (read-only, no action... | M4 Priyanshu | 650 | Day 10 (Wed 16 Dec) (they use fixtures first) |
| 627 Weekly transparency report (read-only, no action... | M5 Deepali | 671 | Day 10 (Wed 16 Dec) |
| 701 Candidate state: a new case or lesson is not... | M5 Deepali | 702 | Day 10 (Wed 16 Dec) |
| 646 Proof enforcement in Finish: after photo... | M4 Priyanshu | 650 | Day 11 (Thu 17 Dec) (they use fixtures first) |
| 656 Retention job (12 months) and erasure on request... | M5 Deepali | 671 | Day 11 (Thu 17 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 7 Dec (Phase 1), 7 SP
- **158b** (1 SP, tier C) 30 scripted customer personas with slot truth
  - Where: backend: scripts/seed + fixtures/
  - Done when: Persona set committed
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 155 (M3, Day 4)
- **690** (3 SP, tier A) Config service: typed schema with bounds, versioned values in the database, scopes (global / product / model), validation, hot reload within 60 s, audit, CLI and API
  - Where: backend: app/modules/core (config service) + config/registry.yaml
  - Done when: A changed value takes effect without a deploy; every change is versioned and reversible
  - Why: No business number may live in code.
  - How (sub-tasks):
    1. Build typed config with bounds, versions and scopes.
    2. Add read and admin write endpoints.
    3. Audit every change.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **691** (2 SP, tier A) Move business values into config: cost threshold, SLA and approval timers, priority policy, retry and backoff, retention, budgets, similarity and gate thresholds
  - Where: backend: app/modules/core (config) + config/registry.yaml
  - Done when: Search of policy modules finds no business number in code
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 690
- **724** (1 SP, tier A) Calculator tool set in the MCP layer: sum, multiply, percent, time-to-SLA; deterministic, no side effects, allow-listed for Triage
  - Where: backend: app/modules/mcp/servers/calculator
  - Done when: Tool contract file + 5 unit tests
  - Why: The model must not do maths alone. A calculator tool gives exact sums.
  - How (sub-tasks):
    1. Add small tools: sum, multiply, percent, hours to SLA.
    2. No side effects.
    3. Allow them only for Triage.
    4. Write the tool contract file and 5 tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 2: Tue 8 Dec (Phase 1), 7 SP
- **115** (1 SP, tier A) Settings service: cost threshold (admin-only, audited, cached 60 s)
  - Where: backend: app/modules/core (settings) + app/api/v1
  - Done when: Threshold change appears in audit_log
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 114 (M3, Day 1)
- **121** (3 SP, tier A) svc schema + migrations + staged idempotent seed loader (catalogue + assets D2 am; WOs D2 pm)
  - Where: backend: app/db/migrations
  - Done when: Seed loads 120 assets, 300 WOs, stock for 3 depots
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 151 (M5, Day 1); needs 152 (M5, Day 1)
- **122** (3 SP, tier A) Mock SMS REST API: assets, history, contracts, stock, engineers, tickets, work orders
  - Where: backend: app/modules/mock_sms
  - Done when: OpenAPI published at /docs; contract tests pass
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 121

### Day 3: Wed 9 Dec (Phase 1), 7 SP
- **123** (2 SP, tier A) Server-side threshold hard limit (409), optimistic versioning, Idempotency-Key on writes
  - Where: backend: app/modules/mock_sms
  - Done when: WO ≥ threshold without approval_ref is rejected even if called directly
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 122
- **141** (2 SP, tier A) Tool Gateway module: schema, policy, idempotency, before snapshot (runs inside sms-mcp)
  - Where: backend: app/modules/tool_gateway
  - Done when: No agent write bypasses the gateway (lint rule + test)
  - Why: Agents may only change data through one safe door.
  - How (sub-tasks):
    1. Build the 7 steps: schema, scope, policy, idempotency, before-snapshot, execute, audit and undo.
    2. Every write tool goes through it.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 122
- **144** (2 SP, tier A) Approvals: 144a create approval + due time (D3); 144b approve / reject (re-scope, hold, decline) + resume (D5)
  - Where: backend: app/modules/tickets (approvals) + app/api/v1
  - Done when: 144a: draft WO creates an approval row with due time; 144b: all three reject paths land in the right state
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 141
- **158c** (1 SP, tier C) 30 Copilot record questions generated from seed data
  - Where: backend: scripts/seed + fixtures/
  - Done when: Exact-match answers available
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 121

### Day 4: Thu 10 Dec (Phase 2), 7 SP
- **103** (3 SP, tier A) Backend CI/CD (no containers): ruff + pytest, build frontend, copy dist into the backend package, deploy package to the app server, restart API and worker
  - Where: backend: .github/workflows + deploy/
  - Done when: Merge to main deploys dev in < 10 min; failed tests block deploy
  - Why: One pipeline must ship the app the same way every time, with no containers.
  - How (sub-tasks):
    1. CI: run ruff and pytest.
    2. Build the frontend.
    3. Copy the `dist` folder into the backend package.
    4. Zip the package.
    5. Deploy it to the server.
    6. Restart API and worker.
    7. Check `/health`.
    8. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 101 (M5, Day 1)
- **193** (1 SP, tier A) Settle job: on review submitted or 48 h without review -> close WO, consume parts, asset history, ticket COMPLETED -> CLOSED
  - Where: backend: app/jobs (Settle) + app/modules/tickets
  - Done when: Review submitted or 48 h without review closes the WO and the ticket
  - Why: Closing, reopening and syncing work must be safe to repeat and easy to reverse.
  - How (sub-tasks):
    1. Write the job or endpoint.
    2. Make every write idempotent.
    3. Write an audit entry with a before snapshot.
    4. Test the repeat call and the undo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 141, 331
- **331** (2 SP, tier A) Customer review at job end: in-app notification + alert, stars + written review + "Is the problem fixed?"; Submit closes the work order (Yes) or reopens it (No). No OTP
  - Where: backend: app/jobs + app/modules/tickets (review) + frontend: src/features/customer-chat
  - Done when: Review submit with fixed = yes closes the work order; fixed = no reopens it; alert shown in app; no OTP exists
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 117 (M3, Day 1); needs 311 (M5, Day 3)
- **332** (1 SP, tier A) No review within 48 h -> work order closed (flagged "no review"); review says not fixed -> REOPENED
  - Where: backend: app/jobs + app/modules/tickets
  - Done when: 48 h with no review closes the job and flags it; not fixed reopens it
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 331

### Day 5: Fri 11 Dec (Phase 2), 7 SP
- **001** (1 SP, tier C) Foundry quota request + model and India-region check; confirm pgvector extension is allowed on the PostgreSQL server (R6, R7)
  - Where: Azure portal (no code). Record result in SSOT section 8
  - Done when: Quota approved or escalated; models deployable in Central/South India confirmed
  - Why: Foundry can reject or limit a model deployment. Find out early.
  - How (sub-tasks):
    1. Request quota for one chat model, one small model, one embedding model.
    2. Check the India region.
    3. Run `CREATE EXTENSION vector` on the shared database and confirm it works.
    4. Write the result in SSOT.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **142** (2 SP, tier A) audit_log writer + inverse-operation registry for every write tool
  - Where: backend: app/modules/tool_gateway
  - Done when: 100 % of write tools register an inverse
  - Why: This task is a needed part of the end-to-end flow.
  - How (sub-tasks):
    1. Read the done check.
    2. Build the smallest version that passes it.
    3. Add a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 141
- **391** (2 SP, tier A) MCP client wrapper: allow-lists per graph, acting-as token minting, tracing
  - Where: backend: app/modules/mcp
  - Done when: A graph cannot list or call a tool outside its allow-list
  - Why: Agents reach systems only through tools. Tools are allow-listed and audited.
  - How (sub-tasks):
    1. Write the tool schema first.
    2. Build the tool.
    3. Allow it for named graphs only.
    4. Test scope and the Tool Gateway.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 171 (M3, Day 1)
- **722** (2 SP, tier A) RLS roles + per-transaction context in the DB layer + policies on kb tables and agent role first
  - Where: backend: app/db (roles, session context, policies)
  - Done when: A wrong role or missing context sees zero rows
  - Why: RLS is the safety net if app code forgets a filter.
  - How (sub-tasks):
    1. Create the DB roles.
    2. On each request set the user id and role inside the transaction.
    3. Add policies to `kb.*` and the agent role tables first.
    4. Turn on FORCE RLS.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 721 (M1, Day 2); use fixtures until 720 (M1, Day 2)

### Day 6: Sat 12 Dec (Phase 2), 7 SP
- **392** (3 SP, tier A) sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping mock-sms; Tool Gateway inside; annotations
  - Where: backend: app/modules/mcp/servers/sms
  - Done when: Every write tool audited with an inverse
  - Why: Agents reach the service system through MCP tools.
  - How (sub-tasks):
    1. Wrap the mock service API as MCP tools (FastMCP, Streamable HTTP).
    2. Use the stub schemas from FSA-392a.
    3. Tool Gateway sits inside.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 122, 141
- **662** (2 SP, tier B) Idempotent endpoints, conflict handling and resumable uploads for the offline queue
  - Where: backend: app/api/v1 + app/modules/sync
  - Done when: Replaying the same request twice changes nothing
  - Why: Closing, reopening and syncing work must be safe to repeat and easy to reverse.
  - How (sub-tasks):
    1. Write the job or endpoint.
    2. Make every write idempotent.
    3. Write an audit entry with a before snapshot.
    4. Test the repeat call and the undo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 401 (M5, Day 4)
  - After your own: 123
- **726** (2 SP, tier A) Serve the built frontend from the backend (API under /api, SPA fallback) and CI step that copies the build in
  - Where: backend: app/main.py (static mount) + .github/workflows
  - Done when: One URL serves app and API; refresh on a deep link works
  - Why: One server must serve both the app and the API. This removes Static Web Apps.
  - How (sub-tasks):
    1. Mount the built folder in FastAPI.
    2. Put the API under `/api`.
    3. Send every other path to `index.html`.
    4. In CI, download the frontend artifact and copy it before packaging.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 104 (M4, Day 2)
  - After your own: 103

### Day 7: Sun 13 Dec (Phase 3), 7 SP
- **143** (3 SP, tier B) Undo endpoint with version-conflict detection; undo is itself audited
  - Where: backend: app/modules/tool_gateway
  - Done when: Undo of WO create/close/stock move works; conflicts → 409
  - Why: Closing, reopening and syncing work must be safe to repeat and easy to reverse.
  - How (sub-tasks):
    1. Write the job or endpoint.
    2. Make every write idempotent.
    3. Write an audit entry with a before snapshot.
    4. Test the repeat call and the undo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 142
- **174** (2 SP, tier A) build_visit_pack + check_spares (nearest depot with stock)
  - Where: backend: app/modules/agents
  - Done when: Visit pack has procedure ref, steps, tools, parts, hours
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 173 (M3, Day 6)
- **694** (2 SP, tier B) Policy rules as data (rule format + evaluator) and the safety taxonomy as data; used by the policy engine and Copilot
  - Where: backend: app/modules/core (rules)
  - Done when: New rule added by config only
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 690

### Day 8: Mon 14 Dec (Phase 3), 7 SP
- **526** (1 SP, tier B) Tool Gateway design: scopes, policy, inverse-operation table, idempotency keys, undo rules
  - Where: docs/ (design note)
  - Done when: Inverse operation defined for every write tool
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **552** (1 SP, tier B) retrieval_logs writer + KB admin APIs (document list, status, ingestion run status)
  - Where: backend: app/modules/retrieval
  - Done when: Every search is logged with trace id; re-ingest trigger enqueues a job
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 545 (M1, Day 4)
- **673** (2 SP, tier B) Service-system client port + written contract so the mock can be swapped for the real system by config; notifier port is in-app only
  - Where: backend: app/providers (Notifier, ServiceSystem ports)
  - Done when: Notifier and service-system ports with a written contract; provider chosen by config; mock adapters allowed in dev only
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 122
- **711** (3 SP, tier B) Sync API: batch apply, state-machine validation, superseded responses, server time authoritative with clock-skew handling
  - Where: backend: app/modules/sync
  - Done when: Ticket reassigned while offline gives a superseded answer, not an error
  - Why: Closing, reopening and syncing work must be safe to repeat and easy to reverse.
  - How (sub-tasks):
    1. Write the job or endpoint.
    2. Make every write idempotent.
    3. Write an audit entry with a before snapshot.
    4. Test the repeat call and the undo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 170 (M3, Day 5)
  - After your own: 662

### Day 9: Tue 15 Dec (Phase 3), 7 SP
- **396** (2 SP, tier B) [Phase 2] Reservation lifecycle: stock_reservations, reserve / release / consume + inverses, HELD for drafts
  - Where: backend: app/modules/mock_sms (stock reservations)
  - Done when: Two WOs race for the last part: one RESERVED, one told
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 141
- **620** (2 SP, tier B) Migration: recommendations, recommendation_outcomes, lessons, images, consents, location_access_log; entry stats (occurrence, success, failure, fingerprint, source...
  - Where: backend: app/db/migrations
  - Done when: Migration runs up and down; no cross-schema foreign keys
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 610 (M3, Day 8); needs 611 (M5, Day 4); needs 612 (M1, Day 8)
- **655** (2 SP, tier B) Consent records and privacy notice versions (what, why, how long) stored per user
  - Where: backend: app/modules/core (privacy)
  - Done when: No photo or location saved without a consent record
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 614 (M5, Day 4)
  - After your own: 620
- **674** (1 SP, tier B) MCP deploy-mode flag (servers can run standalone) + test that no write can bypass the Tool Gateway
  - Where: backend: app/modules/mcp
  - Done when: Direct write attempt is rejected
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 392, 141

### Day 10: Wed 16 Dec (Phase 3), 7 SP
- **626** (3 SP, tier B) Policy engine: money, safety and legal decisions go to a named human; every learning decision (new case, lesson) uses automatic gates only, with probation, audit and undo
  - Where: backend: app/modules/core (policy engine)
  - Done when: Rule set in config; every auto-approval is audited and reversible
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 194 (M3, Day 8); needs 564 (M1, Day 9)
- **627** (1 SP, tier C) Weekly transparency report (read-only, no action needed) and the exception queue for money, safety, legal and proof flags only
  - Where: backend: app/jobs + app/api/v1
  - Done when: Digest generated; queue contains exceptions only
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 626
- **670** (2 SP, tier C) Cost guard: per-ticket and daily budget, automatic switch to the mini model, alert when reached
  - Where: backend: app/modules/tickets
  - Done when: Budget breach degrades gracefully, never fails the run
  - Why: This task is a needed part of the end-to-end flow.
  - How (sub-tasks):
    1. Read the done check.
    2. Build the smallest version that passes it.
    3. Add a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 171 (M3, Day 1); needs 106 (M5, Day 5)
- **701** (1 SP, tier B) Candidate state: a new case or lesson is not retrievable until the automatic gates pass; replaces the human approval step for learning
  - Where: backend: app/modules/feedback (candidate state)
  - Done when: Candidate never appears in a search
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 626

### Day 11: Thu 17 Dec (Phase 4), 7 SP
- **362** (2 SP, tier B) Entra ID SSO for staff roles (engineer, lead, admin)
  - Where: backend: app/modules/auth
  - Done when: Staff log in with company accounts
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **604** (1 SP, tier B) Deploy backend + built frontend to the app server: api, worker, mock-sms; smoke test
  - Where: backend: .github/workflows + infra/
  - Done when: Health and ready checks green; one ticket flows end to end
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 603 (M5, Day 5)
  - After your own: 103
- **646** (2 SP, tier B) Proof enforcement in Finish: after photo required, tamper and EXIF checks, lead-only location API with a view log (engineer and customer never receive it)
  - Where: backend: app/modules/images + app/modules/agents/graphs/finish_settle
  - Done when: Engineer token cannot read location; each lead view is logged
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 641 (M5, Day 10); needs 192 (M3, Day 2)
- **656** (2 SP, tier B) Retention job (12 months) and erasure on request: photo, index entry, rows; automated and audited
  - Where: backend: app/jobs (retention, erasure)
  - Done when: Erasure request removes everything within one run
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 641 (M5, Day 10)
  - After your own: 655

### Day 12: Fri 18 Dec (Phase 4), 7 SP
- **343** (2 SP, tier C) Log retention + PII redaction in prompts/logs
  - Where: backend: app/core (logging, redaction)
  - Done when: Phone/email masked in App Insights
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **580** (2 SP, tier B) Backend unit + integration test baseline (auth, RBAC, mock service system, Tool Gateway, undo) with coverage report
  - Where: backend: tests/
  - Done when: Coverage report published; no failing tests on main
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 143
- **623** (2 SP, tier B) Repeat-fault detector + reopen signal; attribution rule decides whether a signal counts against an entry
  - Where: backend: app/modules/feedback
  - Done when: Reopen for a late visit is not counted as a failed fix
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 620, 332
- **684** (1 SP, tier B) Privacy tests: erasure, retention, consent missing, location access log
  - Where: backend: tests/ (privacy)
  - Done when: All four pass
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 656, 646

### Day 13: Sat 19 Dec (Phase 4), 6 SP
- **352** (2 SP, tier C) Load test (Locust) on the single server; record limits and the safe user count
  - Where: backend: .github/workflows + infra/
  - Done when: 50 concurrent chats, p95 first token < 4 s
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **353** (2 SP, tier C) Security review: OWASP ASVS L1 checklist, upload checks, rate limits
  - Where: backend: app/modules/images
  - Done when: No high findings open
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **635** (2 SP, tier B) Calibrate duplicate threshold on auto-generated labelled pairs, start strict, ambiguous band goes through the policy engine; duplicates still update stats (parts, hours)
  - Where: backend: app/modules/learning (threshold calibration)
  - Done when: Precision target met on the pair set; threshold stored in settings
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 563 (M1, Day 9)
  - After your own: 626

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 103, they need 122, they need 141, they need 158b, they need 158c, they need 392 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 121, they need 122, they need 141, they need 144, they need 193, they need 391 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 143, they need 144, they need 331, they need 627, they need 646, they need 655 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 193, they need 620, they need 690, you need 545, you need 563, you need 564 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

## 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

## 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo.
2. Follow README steps 1 to 6. Ask M1 privately for the `.env` values.
3. Run the tests. All pass.
4. Start the API. Open `/health`. Call the dev login for your role.
5. Run your module's Fake-adapter test.
6. **Do not run any migration.** Tables already exist. Migrations follow Part 3.4.
7. Post `READY` or `BLOCKED <why>` in the channel.

## 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

## Stretch tasks (not scheduled; do them only if you finish early)
- 586 (1 SP) Bug triage and fixes before Phase 1 demo (own area)

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
