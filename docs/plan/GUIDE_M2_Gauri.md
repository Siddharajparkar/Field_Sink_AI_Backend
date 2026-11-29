# Guide for M2 Gauri

> Synced with `dev.md` (same folder): the task tables there are copied from this guide. If they differ, tell M1 the same day. Differences between this guide and what Phase 0 built are in `dev.md` section 12.

**Deadline:** Sun 6 Dec 2026. **Start:** Mon 30 Nov, 09:30, after Phase 0 (tag `phase0-v1`).
**Your work:** 50 tasks, 94 SP. **49 SP** are planned by 6 Dec. The rest follows by date (section 5).

## 1. Your scope
You own the **core backend**: login and roles, the config service, the mock service system (the system of record for tickets and work orders), the Tool Gateway (the only safe way for agents to change data), the `sms-mcp` server, approvals, audit and undo, the Settle job, OTP sign-off, the sync API, privacy and the policy engine.

## 2. What you own
**Folders:**
- backend: `app/modules/auth/`, `app/modules/mock_sms/`, `app/modules/tool_gateway/`, `app/modules/mcp/` (client and `servers/sms`), `app/core/` config, `app/modules/sync/`
- `config/registry.yaml`
- `contracts/mcp/sms-mcp.json`

**Tables:** `app.users`, `app.refresh_tokens`, `app.otp_challenges`, `app.config_*`, `app.policy_rules`, `app.safety_tags`, `app.approvals`, `app.audit_log`, `app.idempotency_keys`, `app.signoffs`, `app.consents`, `svc.tickets`, `svc.work_orders`, `svc.work_order_parts`, `svc.depots`, `svc.stock`

**Contracts:** C1 (after Phase 0), C3 `sms-mcp`, C5 config registry

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

> Foundation note: the config service **code** (`app/core/config_service`), the token code (`app/core/security.py`), the audit writer and the idempotency package are foundation: ask M1 to change them. You own the config **values** (`config/registry.yaml`), the admin endpoints in `app/modules/core/`, and everything under your modules.

## 3. What you get from Phase 0
- Backend repo (tag `phase0-v1`): FastAPI app with **all 59 contract operations answering from fixtures** under `/api/v1`, roles taken from the contract file, dev login, and **phone or email login with a one-time code**.
- The migration with **every table already created** (58 tables, schemas `svc`, `app`, `kb`), the config service (typed, versioned, audited, reloads within 60 s), the OTP service (random code, only a hash stored, 6 digits), the startup guard, ports with Fake adapters (plus Azure Blob, OpenAI chat and embedding adapters, tested only with stubs), graph shells, MCP stubs at `/mcp/<name>/mcp`, the worker, CI and 252 tests.
- All contracts in `contracts/`, `spec/`, `config/` and the fixtures in `fixtures/`. **The 12 ticket states and the sms-mcp tool names are a DRAFT** until M1 signs them off.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start. Your exact starting points are in `dev.md` (same folder), section for your name.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 121 | 151 Product catalogue: 5 models, ~50 fault codes... | M5 Deepali | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 121 | 152 Installed base: 30 sites, 120 assets, contracts +... | M5 Deepali | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 331 | 117 Notifications table + SSE stream + “ticket done /... | M3 Fatema | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 331 | 311 Customer Intake graph: route_intent... | M5 Deepali | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 103 | 101 Provision Azure RG (India regions): PG Flex 16... | M5 Deepali | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 115 | 114 RBAC dependency (customer, engineer, lead, admin)... | M3 Fatema | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 391 | 171 LangGraph state, Postgres checkpointer... | M3 Fatema | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 174 | 173 diagnose + validate_evidence (structured output... | M3 Fatema | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 552 | 545 Upserter: id doc:section:chunk, content-hash... | M1 Siddharaj | Day 3 (Wed 2 Dec) | Build against the contract and fixtures until it is ready |
| 620 | 610 Design self-healing: failure signals, attribution... | M3 Fatema | Day 6 (Sat 5 Dec) | Take the next task and raise a blocker |
| 620 | 611 Design image memory + proof of work: storage... | M5 Deepali | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 620 | 612 Design fast path: tier 1 exact + symptom match... | M1 Siddharaj | Day 7 (Sun 6 Dec) | Take the next task and raise a blocker |
| 655 | 614 Design privacy: data map (photos, location... | M5 Deepali | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 662 | 401 Upload API & service: POST /uploads, magic-byte... | M5 Deepali | Day 7 (Sun 6 Dec) | Take the next task and raise a blocker |
| 711 | 170 spec/states.yaml + transition engine + property... | M3 Fatema | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 604 | 603 Release checklist, rollback steps and smoke tests... | M5 Deepali | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 646 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 9 (Tue 8 Dec) | Take the next task and raise a blocker |
| 646 | 192 engineer_review interrupt + confirm API (edit... | M3 Fatema | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 656 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 9 (Tue 8 Dec) | Take the next task and raise a blocker |
| 158b | 155 Corpus: hand over the existing manuals, SOPs and... | M3 Fatema | Day 3 (Wed 2 Dec) | Build against the contract and fixtures until it is ready |
| 670 | 171 LangGraph state, Postgres checkpointer... | M3 Fatema | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 670 | 106 OpenTelemetry → App Insights; dashboards for... | M5 Deepali | Day 7 (Sun 6 Dec) | Take the next task and raise a blocker |
| 626 | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 12 (Fri 11 Dec) | Take the next task and raise a blocker |
| 626 | 564 Duplicate outcome: do not ingest; link the work... | M1 Siddharaj | Day 13 (Sat 12 Dec) | Take the next task and raise a blocker |
| 586 | 583 End-to-end scenario tests across all three repos... | M5 Deepali | Day 15 (Mon 14 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 113 Auth: login, refresh (httpOnly cookie), logout... | M3 Fatema | 114 | Day 1 (Mon 30 Nov) |
| 113 Auth: login, refresh (httpOnly cookie), logout... | M3 Fatema | 301 | Day 1 (Mon 30 Nov) |
| 113 Auth: login, refresh (httpOnly cookie), logout... | M3 Fatema | 185 | Day 1 (Mon 30 Nov) |
| 392a sms-mcp tool schemas + stub server with fixtures... | M3 Fatema | 172 | Day 1 (Mon 30 Nov) |
| 392a sms-mcp tool schemas + stub server with fixtures... | M5 Deepali | 314 | Day 1 (Mon 30 Nov) |
| 121 svc schema + migrations + staged idempotent seed... | M3 Fatema | 394 | Day 2 (Tue 1 Dec) |
| 122 Mock SMS REST API: assets, history, contracts... | M3 Fatema | 172 | Day 2 (Tue 1 Dec) |
| 122 Mock SMS REST API: assets, history, contracts... | M3 Fatema | 124 | Day 2 (Tue 1 Dec) |
| 122 Mock SMS REST API: assets, history, contracts... | M5 Deepali | 303 | Day 2 (Tue 1 Dec) |
| 141 Tool Gateway module: schema, policy, idempotency... | M3 Fatema | 177 | Day 3 (Wed 2 Dec) |
| 141 Tool Gateway module: schema, policy, idempotency... | M5 Deepali | 314 | Day 3 (Wed 2 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M3 Fatema | 176b | Day 3 (Wed 2 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M3 Fatema | 177 | Day 3 (Wed 2 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M3 Fatema | 194 | Day 3 (Wed 2 Dec) |
| 144 Approvals: 144a create approval + due time (D3)... | M4 Priyanshu | 212 | Day 3 (Wed 2 Dec) (they use fixtures first) |
| 690 Config service: typed schema with bounds... | M3 Fatema | 692 | Day 3 (Wed 2 Dec) |
| 690 Config service: typed schema with bounds... | M3 Fatema | 693 | Day 3 (Wed 2 Dec) |
| 690 Config service: typed schema with bounds... | M5 Deepali | 695 | Day 3 (Wed 2 Dec) |
| 690 Config service: typed schema with bounds... | M5 Deepali | 696 | Day 3 (Wed 2 Dec) |
| 690 Config service: typed schema with bounds... | M4 Priyanshu | 697 | Day 3 (Wed 2 Dec) (they use fixtures first) |
| 690 Config service: typed schema with bounds... | M1 Siddharaj | 698 | Day 3 (Wed 2 Dec) |
| 690 Config service: typed schema with bounds... | M5 Deepali | 702 | Day 3 (Wed 2 Dec) |
| 193 Settle job: on OTP verified or 48 h → close WO... | M3 Fatema | 194 | Day 4 (Thu 3 Dec) |
| 193 Settle job: on OTP verified or 48 h → close WO... | M1 Siddharaj | 560 | Day 4 (Thu 3 Dec) |
| 193 Settle job: on OTP verified or 48 h → close WO... | M3 Fatema | 581 | Day 4 (Thu 3 Dec) |
| 331 Sign-off OTP: on work done, generate a random... | M4 Priyanshu | 334 | Day 4 (Thu 3 Dec) (they use fixtures first) |
| 331 Sign-off OTP: on work done, generate a random... | M4 Priyanshu | 204 | Day 4 (Thu 3 Dec) (they use fixtures first) |
| 103 Backend CI/CD: ruff + pytest → build → push ACR... | M5 Deepali | 106 | Day 5 (Fri 4 Dec) |
| 391 MCP client wrapper: allow-lists per graph... | M3 Fatema | 693 | Day 5 (Fri 4 Dec) |
| 392 sms-mcp server (FastMCP, stateless Streamable... | M3 Fatema | 187 | Day 6 (Sat 5 Dec) |
| 392 sms-mcp server (FastMCP, stateless Streamable... | M5 Deepali | 395 | Day 6 (Sat 5 Dec) |
| 392 sms-mcp server (FastMCP, stateless Streamable... | M3 Fatema | 186 | Day 6 (Sat 5 Dec) |
| 143 Undo endpoint with version-conflict detection... | M4 Priyanshu | 213 | Day 7 (Sun 6 Dec) (they use fixtures first) |
| 694 Policy rules as data (rule format + evaluator)... | M1 Siddharaj | 700 | Day 7 (Sun 6 Dec) |
| 620 Migration: recommendations... | M3 Fatema | 621 | Day 8 (Mon 7 Dec) |
| 620 Migration: recommendations... | M3 Fatema | 622 | Day 8 (Mon 7 Dec) |
| 620 Migration: recommendations... | M1 Siddharaj | 625 | Day 8 (Mon 7 Dec) |
| 620 Migration: recommendations... | M5 Deepali | 641 | Day 8 (Mon 7 Dec) |
| 655 Consent records and privacy notice versions... | M4 Priyanshu | 657 | Day 8 (Mon 7 Dec) (they use fixtures first) |
| 361 SMS OTP for phone login + Happy OTP over SMS... | M4 Priyanshu | 363 | Day 9 (Tue 8 Dec) (they use fixtures first) |
| 711 Sync API: batch apply, state-machine validation... | M4 Priyanshu | 710 | Day 9 (Tue 8 Dec) (they use fixtures first) |
| 711 Sync API: batch apply, state-machine validation... | M4 Priyanshu | 712 | Day 9 (Tue 8 Dec) (they use fixtures first) |
| 711 Sync API: batch apply, state-machine validation... | M5 Deepali | 715 | Day 9 (Tue 8 Dec) |
| 646 Proof enforcement in Finish: after photo... | M4 Priyanshu | 650 | Day 10 (Wed 9 Dec) (they use fixtures first) |
| 656 Retention job (12 months) and erasure on request... | M5 Deepali | 671 | Day 10 (Wed 9 Dec) |
| 158b 30 scripted customer personas with slot truth | M5 Deepali | 222b | Day 12 (Fri 11 Dec) |
| 158c 30 Copilot record questions generated from seed... | M5 Deepali | 222b | Day 12 (Fri 11 Dec) |
| 626 Policy engine: money, safety and legal decisions... | M1 Siddharaj | 635 | Day 14 (Sun 13 Dec) |
| 626 Policy engine: money, safety and legal decisions... | M3 Fatema | 680 | Day 14 (Sun 13 Dec) |
| 627 Weekly transparency report (read-only, no action... | M4 Priyanshu | 650 | Day 14 (Sun 13 Dec) (they use fixtures first) |
| 627 Weekly transparency report (read-only, no action... | M5 Deepali | 671 | Day 14 (Sun 13 Dec) |
| 701 Candidate state: a new case or lesson is not... | M5 Deepali | 702 | Day 14 (Sun 13 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 30 Nov (Phase 1), 7 SP
- **102** (2 SP, tier A) Dockerfile for the api and the worker, built in CI only. No local Docker and no docker-compose. The mock service system runs inside the backend
  - Where: backend: Dockerfile at repo root + .github/workflows
  - Done when: CI builds the image from the Dockerfile. No docker-compose file exists in the repo
  - Phase 0 built: CI exists (`.github/workflows/ci.yml`: install, `ruff`, `pytest`, contract version check). Left: the image build. Add `deploy/Dockerfile` and a workflow job; new workflow files need M1's approval (`.github/` is foundation).
- **113** (3 SP, tier A) Auth: login, refresh (httpOnly cookie), logout, /me; argon2 hashing; lockout after 5 fails
  - Where: backend: app/modules/auth
  - Done when: Access token 15 min, refresh 7 d, rotation on refresh
  - Phase 0 built: login by phone number or email plus a one-time code works end to end, plus refresh cookie, logout, `/me` and dev-login (`app/modules/auth`, token code in `app/core/security.py`; lifetimes 15 min and 7 days and lockout 5 are config keys). Left: users from `app.users` instead of `fixtures/users.json`, argon2 password login (new package: ask M1), lockout, refresh rotation.
- **392a** (1 SP, tier A) sms-mcp tool schemas + stub server with fixtures (contract-first)
  - Where: backend: contracts/mcp + app/modules/mcp/servers/sms
  - Done when: All teams code against the same schemas from D2
  - Phase 0 built: the stub server (`app/modules/mcp/servers/sms/server.py`) and DRAFT tool schemas (`contracts/mcp/sms-mcp.json`) exist and are tested against each other. Left: confirm the tool names with M3 and M5 in a contract PR (D-026).
- **613** (1 SP, tier B) Design approval automation: which decisions auto-approve, thresholds, probation, sampling, and the short list that always needs a human
  - Where: docs/ (one-page note in the repo)
  - Done when: Policy matrix signed off by Siddharaj

### Day 2: Tue 1 Dec (Phase 1), 7 SP
- **121** (3 SP, tier A) svc schema + migrations + staged idempotent seed loader (catalogue + assets D2 am; WOs D2 pm)
  - Where: backend: app/db/migrations
  - Done when: Seed loads 120 assets, 300 WOs, stock for 3 depots
  - Depends: needs 151 (M5, Day 1); needs 152 (M5, Day 1)
  - Phase 0 built: all `svc.*` tables exist (migration 0001, empty). Left: the staged idempotent seed loader in `scripts/seed/` with M5's data.
- **122** (3 SP, tier A) Mock SMS REST API: assets, history, contracts, stock, engineers, tickets, work orders
  - Where: backend: app/modules/mock_sms
  - Done when: OpenAPI published at /docs; contract tests pass
  - After your own: 121
  - Phase 0 built: the `ServiceSystem` port and `FakeServiceSystem` (reads the fixtures) exist; `app/modules/mock_sms` is empty. Left: the real service on the `svc` tables.
- **526** (1 SP, tier B) Tool Gateway design: scopes, policy, inverse-operation table, idempotency keys, undo rules
  - Where: docs/ (design note)
  - Done when: Inverse operation defined for every write tool

### Day 3: Wed 2 Dec (Phase 2), 7 SP
- **141** (2 SP, tier A) Tool Gateway module: schema, policy, idempotency, before snapshot (runs inside sms-mcp)
  - Where: backend: app/modules/tool_gateway
  - Done when: No agent write bypasses the gateway (lint rule + test)
  - After your own: 122
  - Phase 0 built: `app.idempotency_keys` and `app.audit_log` tables exist, `app/core/audit` has the writer, and `app/core/idempotency` is an empty package (foundation: ask M1 before changing it). The sms-mcp stub already refuses a work order above the cost threshold without an approval reference.
- **144** (2 SP, tier A) Approvals: 144a create approval + due time (D3); 144b approve / reject (re-scope, hold, decline) + resume (D5)
  - Where: backend: app/modules/tickets (approvals) + the module's `router.py`
  - Done when: 144a: draft WO creates an approval row with due time; 144b: all three reject paths land in the right state
  - After your own: 141
  - Phase 0 built: `GET /approvals` and `POST /approvals/{id}/decide` answer fixed data from `app/modules/tickets/router.py` (M3's folder). Agree with M3 where the real approval logic lives; the `app.approvals` table exists.
- **690** (3 SP, tier A) Config service: typed schema with bounds, versioned values in the database, scopes (global / product / model), validation, hot reload within 60 s, audit, CLI and API
  - Where: backend: app/modules/core (config service) + config/registry.yaml
  - Done when: A changed value takes effect without a deploy; every change is versioned and reversible
  - Phase 0 built: the config service is built (`app/core/config_service`): typed values with bounds from `config/registry.yaml`, versioned (`app.config_values`, `app.config_history`), hot reload within 60 s, audited, with `GET` and `PUT /admin/config/{key}`. Left: scopes (only global exists) and wiring to the shared database. The code is foundation; you own the values and the admin endpoints.

### Day 4: Thu 3 Dec (Phase 2), 7 SP
- **123** (2 SP, tier A) Server-side threshold hard limit (409), optimistic versioning, Idempotency-Key on writes
  - Where: backend: app/modules/mock_sms
  - Done when: WO ≥ threshold without approval_ref is rejected even if called directly
  - After your own: 122
  - Phase 0 built: every write endpoint accepts an `Idempotency-Key` header but nothing enforces it yet. The 409 rule for a cost at or above `approval.cost_threshold` is in the sms-mcp stub; the key itself is `TODO-M1` in the registry.
- **142** (2 SP, tier A) audit_log writer + inverse-operation registry for every write tool
  - Where: backend: app/modules/tool_gateway
  - Done when: 100 % of write tools register an inverse
  - After your own: 141
  - Phase 0 built: `MemoryAuditWriter` and `PgAuditWriter` exist and config changes are audited with an inverse operation. `/audit` and `/audit/{id}/undo` answer fixed data in `app/modules/tool_gateway/router.py`. Left: the inverse-operation registry for every write tool.
- **193** (1 SP, tier A) Settle job: on OTP verified or 48 h → close WO, consume parts, asset history, ticket COMPLETED → CLOSED
  - Where: backend: app/jobs (Settle) + app/modules/tickets
  - Done when: “Not satisfied” leaves WO open, stock unchanged, no KB proposal
  - After your own: 141, 331
  - Phase 0 built: job type `settle_work_order` is in `contracts/jobs.yaml` with a stub handler in `app/jobs/handlers/` (M3 reviews that folder).
- **331** (2 SP, tier A) Sign-off OTP: on work done, generate a random OTP, store only its hash, deliver it through the OTP delivery port (channel from config) and show the proof screen first....
  - Where: backend: app/jobs + app/modules/auth (OTP service)
  - Done when: OTP hashed; 5 tries; ticket → COMPLETED
  - Depends: needs 117 (M3, Day 2); needs 311 (M5, Day 3)
  - Phase 0 built: the OTP service is built (`app/core/otp`: random 6-digit code from a secure source, only a hash stored, expiry 600 s, 5 attempts, a new code replaces the old one, optional per work order). `POST /jobs/{id}/request-signoff` and `/signoff` already use it through the OTP-delivery port (Fake: the code is printed in the backend window). Left: the real contact lookup, the delivery adapter, the Settle trigger.

### Day 5: Fri 4 Dec (Phase 3), 7 SP
- **103** (3 SP, tier A) Backend CI/CD: ruff + pytest → build → push ACR (SHA tag) → new Container Apps revision
  - Where: backend: app/modules/images
  - Done when: Merge to main deploys dev in < 10 min; failed tests block deploy
  - Depends: needs 101 (M5, Day 1)
  - After your own: 102
  - Phase 0 built: CI for lint and tests exists. Left: build, push to ACR and the new revision (workflow files need M1).
- **115** (1 SP, tier A) Settings service: cost threshold (admin-only, audited, cached 60 s)
  - Where: backend: app/modules/core (settings) + the module's `router.py`
  - Done when: Threshold change appears in audit_log
  - Depends: needs 114 (M3, Day 2)
  - Phase 0 built: `PUT /admin/config/approval.cost_threshold` already works, admin only and audited (the key exists; its value is `TODO-M1`). Left: set the value and prove the audit entry and the 60 s cache.
- **332** (1 SP, tier A) Not satisfied → REOPENED; deadline job → deemed COMPLETED (flagged)
  - Where: backend: app/jobs + app/modules/tickets
  - Done when: Lead notified on both paths
  - After your own: 331
  - Phase 0 built: work-order statuses follow `spec/states.yaml` (DRAFT).
- **391** (2 SP, tier A) MCP client wrapper: allow-lists per graph, acting-as token minting, tracing
  - Where: backend: app/modules/mcp
  - Done when: A graph cannot list or call a tool outside its allow-list
  - Depends: needs 171 (M3, Day 1)
  - Phase 0 built: `app/modules/mcp/client.py` is an empty file; the stub servers are mounted at `/mcp/<name>/mcp` in dev and test only.

### Day 6: Sat 5 Dec (Phase 3), 7 SP
- **174** (2 SP, tier A) build_visit_pack + check_spares (nearest depot with stock)
  - Where: backend: app/modules/agents
  - Done when: Visit pack has procedure ref, steps, tools, parts, hours
  - Depends: needs 173 (M3, Day 5)
- **392** (3 SP, tier A) sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping mock-sms; Tool Gateway inside; annotations
  - Where: backend: app/modules/mcp/servers/sms
  - Done when: Every write tool audited with an inverse
  - After your own: 122, 141
  - Phase 0 built: start from the stub in `app/modules/mcp/servers/sms/server.py`; keep the tool names and inputs from the contract.
- **691** (2 SP, tier A) Move business values into config: cost threshold, SLA and approval timers, priority policy, retry and backoff, retention, budgets, similarity and gate thresholds
  - Where: backend: app/modules/core (config) + config/registry.yaml
  - Done when: Search of policy modules finds no business number in code
  - After your own: 690
  - Phase 0 built: the registry already holds the keys the plan names (cost threshold, SLA and approval timers, retry and backoff, retention, budgets, similarity, OTP, token lifetimes). Many values are `TODO-M1`: fill them with M1.

### Day 7: Sun 6 Dec (Phase 4), 7 SP
- **143** (3 SP, tier B) Undo endpoint with version-conflict detection; undo is itself audited
  - Where: backend: app/modules/tool_gateway
  - Done when: Undo of WO create/close/stock move works; conflicts → 409
  - After your own: 142
- **673** (2 SP, tier B) SMS client port + written contract so the mock can be swapped for the real system by config; notifier port (email now, SMS / WhatsApp later)
  - Where: backend: app/providers (Notifier, ServiceSystem ports)
  - Done when: Notifier and service-system ports with a written contract; provider chosen by config; mock adapters allowed in dev only
  - After your own: 122
  - Phase 0 built: the `ServiceSystem` and `Notifier` ports exist with Fakes (`app/providers`).
- **694** (2 SP, tier B) Policy rules as data (rule format + evaluator) and the safety taxonomy as data; used by the policy engine and Copilot
  - Where: backend: app/modules/core (rules)
  - Done when: New rule added by config only
  - After your own: 690, 613
  - Phase 0 built: tables `app.policy_rules` and `app.safety_tags` exist (migration 0001).

### After 6 Dec (rest of the scope)

**Mon 7 Dec** (Day 8), 7 SP
- **552** (1 SP, tier B) retrieval_logs writer + KB admin APIs (document list, status, trigger re-ingest job)
  - Where: backend: app/modules/retrieval
  - Done when: Every search is logged with trace id; re-ingest trigger enqueues a job
  - Depends: use fixtures until 545 (M1, Day 3)
  - Phase 0 built: `/kb/*` routes answer from fixtures in `app/modules/retrieval/router.py` (M1's folder).
- **620** (2 SP, tier B) Migration: recommendations, recommendation_outcomes, lessons, images, consents, location_access_log; entry stats (occurrence, success, failure, fingerprint, source...
  - Where: backend: app/db/migrations
  - Done when: Migration runs up and down; no cross-schema foreign keys
  - Depends: needs 610 (M3, Day 6); needs 611 (M5, Day 4); needs 612 (M1, Day 7)
  - Phase 0 built: migration 0001 already created `recommendations`, `recommendation_outcomes`, `lessons`, `consents`, `location_access_log` and `uploads`. Left: only the extra columns (success and failure counts) in a new migration at the end of the chain.
- **655** (2 SP, tier B) Consent records and privacy notice versions (what, why, how long) stored per user
  - Where: backend: app/modules/core (privacy)
  - Done when: No photo or location saved without a consent record
  - Depends: needs 614 (M5, Day 5)
  - After your own: 620
  - Phase 0 built: the `app.consents` table exists.
- **662** (2 SP, tier B) Idempotent endpoints, conflict handling and resumable uploads for the offline queue
  - Where: backend: the module's `router.py` + app/modules/sync
  - Done when: Replaying the same request twice changes nothing
  - Depends: needs 401 (M5, Day 7)
  - After your own: 123
  - Phase 0 built: `POST /sync/batch` answers every operation as applied (`app/modules/sync/router.py`).

**Tue 8 Dec** (Day 9), 7 SP
- **361** (3 SP, tier B) SMS OTP for phone login + Happy OTP over SMS (Infobip via ACS Messaging Connect, or a DLT-registered Indian provider)
  - Where: backend: app/modules/auth (text OTP, pending Q1)
  - Done when: Delivery receipts logged; DLT template approved
  - Phase 0 built: login with a code already works for phone numbers through the OTP-delivery port (Fake now). Left: the real text-message adapter and provider (an adapter file plus `ADAPTERS__OTP_DELIVERY=<name>`).
- **674** (1 SP, tier B) MCP deploy-mode flag (servers can run standalone) + test that no write can bypass the Tool Gateway
  - Where: backend: app/modules/mcp
  - Done when: Direct write attempt is rejected
  - After your own: 392, 141
- **711** (3 SP, tier B) Sync API: batch apply, state-machine validation, superseded responses, server time authoritative with clock-skew handling
  - Where: backend: app/modules/sync
  - Done when: Ticket reassigned while offline gives a superseded answer, not an error
  - Depends: needs 170 (M3, Day 3)
  - After your own: 662
  - Phase 0 built: `POST /sync/batch` answers every operation as applied (`app/modules/sync/router.py`).

**Wed 9 Dec** (Day 10), 7 SP
- **396** (2 SP, tier B) [Phase 2] Reservation lifecycle: stock_reservations, reserve / release / consume + inverses, HELD for drafts
  - Where: backend: app/modules/mock_sms (stock reservations)
  - Done when: Two WOs race for the last part: one RESERVED, one told
  - After your own: 141
  - Phase 0 built: no `stock_reservations` table exists yet: add it in a new migration.
- **604** (1 SP, tier B) Deploy backend Phase 1 to the deployed environment: api, worker, mock-sms; smoke test
  - Where: backend: .github/workflows + infra/
  - Done when: Health and ready checks green; one ticket flows end to end
  - Depends: needs 603 (M5, Day 5)
  - After your own: 103
- **646** (2 SP, tier B) Proof enforcement in Finish: after photo required, tamper and EXIF checks, lead-only location API with a view log (engineer and customer never receive it)
  - Where: backend: app/modules/images + app/modules/agents/graphs/finish_settle
  - Done when: Engineer token cannot read location; each lead view is logged
  - Depends: needs 641 (M5, Day 9); needs 192 (M3, Day 2)
- **656** (2 SP, tier B) Retention job (12 months) and erasure on request: photo, index entry, rows; automated and audited
  - Where: backend: app/jobs (retention, erasure)
  - Done when: Erasure request removes everything within one run
  - Depends: needs 641 (M5, Day 9)
  - After your own: 655
  - Phase 0 built: job type `retention` is in `contracts/jobs.yaml` with a stub handler; config key `retention.months` is 12.

**Thu 10 Dec** (Day 11), 7 SP
- **362** (2 SP, tier B) Entra ID SSO for staff roles (engineer, lead, admin)
  - Where: backend: app/modules/auth
  - Done when: Staff log in with company accounts
- **580** (2 SP, tier B) Backend unit + integration test baseline (auth, RBAC, mock service system, Tool Gateway, undo) with coverage report
  - Where: backend: tests/
  - Done when: Coverage report published; no failing tests on main
  - After your own: 143
  - Phase 0 built: a baseline of 255 tests exists (unit, integration, contract, graphs, drills). Extend it for your modules.
- **623** (2 SP, tier B) Repeat-fault detector + reopen signal; attribution rule decides whether a signal counts against an entry
  - Where: backend: app/modules/feedback
  - Done when: Reopen for a late visit is not counted as a failed fix
  - After your own: 620, 332
- **684** (1 SP, tier B) Privacy tests: erasure, retention, consent missing, location access log
  - Where: backend: tests/ (privacy)
  - Done when: All four pass
  - After your own: 656, 646

**Fri 11 Dec** (Day 12), 7 SP
- **001** (1 SP, tier C) Azure OpenAI quota request + model and India-region check (R6, R7)
  - Where: Azure portal (no code). Record result in SSOT section 8
  - Done when: Quota approved or escalated; models deployable in Central/South India confirmed
- **158b** (1 SP, tier C) 30 scripted customer personas with slot truth
  - Where: backend: scripts/seed + fixtures/
  - Done when: Persona set committed
  - Depends: use fixtures until 155 (M3, Day 3)
- **158c** (1 SP, tier C) 30 Copilot record questions generated from seed data
  - Where: backend: scripts/seed + fixtures/
  - Done when: Exact-match answers available
  - After your own: 121
- **343** (2 SP, tier C) Log retention + PII redaction in prompts/logs
  - Where: backend: app/core (logging, redaction)
  - Done when: Phone/email masked in App Insights
- **670** (2 SP, tier C) Cost guard: per-ticket and daily budget, automatic switch to the mini model, alert when reached
  - Where: backend: app/modules/tickets
  - Done when: Budget breach degrades gracefully, never fails the run
  - Depends: needs 171 (M3, Day 1); needs 106 (M5, Day 7)

**Sat 12 Dec** (Day 13), 4 SP
- **352** (2 SP, tier C) Load test (Locust) + scale-rule tuning
  - Where: backend: .github/workflows + infra/
  - Done when: 50 concurrent chats, p95 first token < 4 s
- **353** (2 SP, tier C) Security review: OWASP ASVS L1 checklist, upload checks, rate limits
  - Where: backend: app/modules/images
  - Done when: No high findings open

**Sun 13 Dec** (Day 14), 5 SP
- **626** (3 SP, tier B) Policy engine: money, safety and legal decisions go to a named human; every learning decision (new case, lesson) uses automatic gates only, with probation, audit and undo
  - Where: backend: app/modules/core (policy engine)
  - Done when: Rule set in config; every auto-approval is audited and reversible
  - Depends: needs 194 (M3, Day 12); needs 564 (M1, Day 13)
  - After your own: 613
- **627** (1 SP, tier C) Weekly transparency report (read-only, no action needed) and the exception queue for money, safety, legal and proof flags only
  - Where: backend: app/jobs + the module's `router.py`
  - Done when: Digest generated; queue contains exceptions only
  - After your own: 626
- **701** (1 SP, tier B) Candidate state: a new case or lesson is not retrievable until the automatic gates pass; replaces the human approval step for learning
  - Where: backend: app/modules/feedback (candidate state)
  - Done when: Candidate never appears in a search
  - After your own: 626

**Tue 15 Dec** (Day 16), 1 SP
- **586** (1 SP, tier C) Bug triage and fixes before Phase 1 demo (own area)
  - Where: backend: app/modules/agents
  - Done when: No open blocker in own area
  - Depends: needs 583 (M5, Day 15)

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 103, they need 122, they need 141, they need 158b, they need 158c, they need 392 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 113, they need 121, they need 122, they need 141, they need 144, they need 193 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 143, they need 144, they need 331, they need 361, they need 627, they need 646 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 193, they need 620, they need 626, they need 690, they need 694, you need 545 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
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

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Thu 3 Dec) and 2 (Sat 5 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

## 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo. You need Python 3.11 or newer and `uv`.
2. `uv sync --frozen`
3. `uv run pytest -q`. All tests pass (about one minute; it starts its own throwaway Postgres, nothing to install).
4. `uv run uvicorn app.main:app --reload`, then open `/health` (you see `{"status":"ok"}`) and `/docs`.
5. Call the dev login for your role. PowerShell: `Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/dev-login -ContentType application/json -Body '{"role":"admin"}'`
6. Run your own module's tests (`uv run pytest -q -k auth_flows`, `-k config`, `-k contract`). Read your module README.
7. **Do not run any migration.** Tables already exist on the shared database; local dev needs no database. Migrations follow Part 3.4.
8. Post `READY` or `BLOCKED <why>` in the channel.

## 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- No vectors in Postgres. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
