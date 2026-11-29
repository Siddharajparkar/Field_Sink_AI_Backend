# Guide for M3 Fatema

> Synced with `dev.md` (same folder): the task tables there are copied from this guide. If they differ, tell M1 the same day. Differences between this guide and what Phase 0 built are in `dev.md` section 12.

**Deadline:** Sun 6 Dec 2026. **Start:** Mon 30 Nov, 09:30, after Phase 0 (tag `phase0-v1`).
**Your work:** 52 tasks, 97 SP. **49 SP** are planned by 6 Dec. The rest follows by date (section 5).

## 1. Your scope
You own the **agents and the ticket lifecycle**: the LangGraph graphs (Triage, Copilot, Finish and Settle), the ticket state machine, the job queue, RBAC, notifications, engineer offers and availability, the Copilot safety guard, the prompt store and graph wiring, and failure capture.

## 2. What you own
**Folders:**
- backend: `app/modules/agents/` (graphs, nodes, policy), `app/modules/tickets/`, `app/modules/notifications/`, `app/jobs/`
- `spec/states.yaml`, `contracts/jobs.yaml`
- `prompts/` (the prompt store files and loader)

**Tables:** `svc.ticket_events`, `svc.engineer_availability`, `app.agent_runs`, `app.agent_steps`, checkpoint tables, `app.jobs`, `app.offers`, `app.action_proposals`, `app.visits`, `app.visit_logs`, `app.notifications`, `app.prompts`

**Contracts:** C4 state machine, C9 jobs and webhooks

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

> Foundation note: `app/jobs/runner.py` and `app/jobs/registry.py` are foundation (M1). You own `app/jobs/handlers/`, the job types in `contracts/jobs.yaml`, and your modules. Approvals routes currently live in `app/modules/tickets/` (yours) while M2 owns the approval logic: agree the split on Day 3.

## 3. What you get from Phase 0
- Backend repo (tag `phase0-v1`): FastAPI app with **all 59 contract operations answering from fixtures** under `/api/v1`, roles taken from the contract file, dev login, and **phone or email login with a one-time code**.
- The migration with **every table already created** (58 tables, schemas `svc`, `app`, `kb`), the config service (typed, versioned, audited, reloads within 60 s), the OTP service (random code, only a hash stored, 6 digits), the startup guard, ports with Fake adapters (plus Azure Blob, OpenAI chat and embedding adapters, tested only with stubs), graph shells, MCP stubs at `/mcp/<name>/mcp`, the worker, CI and 252 tests.
- All contracts in `contracts/`, `spec/`, `config/` and the fixtures in `fixtures/`. **The 12 ticket states and the sms-mcp tool names are a DRAFT** until M1 signs them off.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start. Your exact starting points are in `dev.md` (same folder), section for your name.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 114 | 113 Auth: login, refresh (httpOnly cookie), logout... | M2 Gauri | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 185 | 113 Auth: login, refresh (httpOnly cookie), logout... | M2 Gauri | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 124 | 122 Mock SMS REST API: assets, history, contracts... | M2 Gauri | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 155 | 151 Product catalogue: 5 models, ~50 fault codes... | M5 Deepali | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 172 | 122 Mock SMS REST API: assets, history, contracts... | M2 Gauri | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 172 | 392a sms-mcp tool schemas + stub server with fixtures... | M2 Gauri | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 176 | 153 Engineers (~15) with skills/certifications + demo... | M5 Deepali | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 177 | 141 Tool Gateway module: schema, policy, idempotency... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 177 | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 173 | 162 Hybrid retrieval via Azure AI Search: one request... | M1 Siddharaj | Day 4 (Thu 3 Dec) | Build against the contract and fixtures until it is ready |
| 301 | 113 Auth: login, refresh (httpOnly cookie), logout... | M2 Gauri | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 301 | 303 svc.customer_contacts seed + customer-scoped read... | M5 Deepali | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 176b | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 186 | 392 sms-mcp server (FastMCP, stateless Streamable... | M2 Gauri | Day 6 (Sat 5 Dec) | Take the next task and raise a blocker |
| 187 | 392 sms-mcp server (FastMCP, stateless Streamable... | M2 Gauri | Day 6 (Sat 5 Dec) | Take the next task and raise a blocker |
| 606 | 603 Release checklist, rollback steps and smoke tests... | M5 Deepali | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 622 | 620 Migration: recommendations... | M2 Gauri | Day 8 (Mon 7 Dec) | Take the next task and raise a blocker |
| 669 | 311 Customer Intake graph: route_intent... | M5 Deepali | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 669 | 183 Copilot fix path: query_rewrite + knowledge-mcp... | M1 Siddharaj | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 621 | 620 Migration: recommendations... | M2 Gauri | Day 8 (Mon 7 Dec) | Take the next task and raise a blocker |
| 634 | 631 Fast path tier 2: one vector search over active... | M1 Siddharaj | Day 9 (Tue 8 Dec) | Take the next task and raise a blocker |
| 634 | 183 Copilot fix path: query_rewrite + knowledge-mcp... | M1 Siddharaj | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 692 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 693 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 693 | 391 MCP client wrapper: allow-lists per graph... | M2 Gauri | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 581 | 193 Settle job: on OTP verified or 48 h → close WO... | M2 Gauri | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 629 | 628 Retrieval returns worked AND failed cases and... | M1 Siddharaj | Day 10 (Wed 9 Dec) | Take the next task and raise a blocker |
| 629 | 183 Copilot fix path: query_rewrite + knowledge-mcp... | M1 Siddharaj | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 194 | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 194 | 545 Upserter: id doc:section:chunk, content-hash... | M1 Siddharaj | Day 3 (Wed 2 Dec) | Build against the contract and fixtures until it is ready |
| 194 | 193 Settle job: on OTP verified or 48 h → close WO... | M2 Gauri | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 394 | 121 svc schema + migrations + staged idempotent seed... | M2 Gauri | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 222 | 184 Copilot cited_answer with [S#] citations +... | M1 Siddharaj | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 420 | 166 Provider adapters (LLM, Embedder, VectorStore... | M1 Siddharaj | Day 5 (Fri 4 Dec) | Build against the contract and fixtures until it is ready |
| 680 | 626 Policy engine: money, safety and legal decisions... | M2 Gauri | Day 14 (Sun 13 Dec) | Take the next task and raise a blocker |
| 587 | 583 End-to-end scenario tests across all three repos... | M5 Deepali | Day 15 (Mon 14 Dec) | Take the next task and raise a blocker |
| 704 | 700 Automatic gates for learning (no human): evidence... | M1 Siddharaj | Day 11 (Thu 10 Dec) | Take the next task and raise a blocker |
| 704 | 703 Outcome monitor and circuit breaker: per-lesson... | M1 Siddharaj | Day 16 (Tue 15 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M1 Siddharaj | 560 | Day 1 (Mon 30 Nov) |
| 171 LangGraph state, Postgres checkpointer... | M2 Gauri | 391 | Day 1 (Mon 30 Nov) |
| 171 LangGraph state, Postgres checkpointer... | M5 Deepali | 311 | Day 1 (Mon 30 Nov) |
| 171 LangGraph state, Postgres checkpointer... | M2 Gauri | 670 | Day 1 (Mon 30 Nov) |
| 114 RBAC dependency (customer, engineer, lead, admin)... | M2 Gauri | 115 | Day 2 (Tue 1 Dec) |
| 114 RBAC dependency (customer, engineer, lead, admin)... | M4 Priyanshu | 214 | Day 2 (Tue 1 Dec) (they use fixtures first) |
| 117 Notifications table + SSE stream + “ticket done /... | M2 Gauri | 331 | Day 2 (Tue 1 Dec) |
| 117 Notifications table + SSE stream + “ticket done /... | M4 Priyanshu | 316 | Day 2 (Tue 1 Dec) (they use fixtures first) |
| 185 Engineer Copilot API: SSE endpoint, ticket scope... | M4 Priyanshu | 203 | Day 2 (Tue 1 Dec) (they use fixtures first) |
| 192 engineer_review interrupt + confirm API (edit... | M4 Priyanshu | 204 | Day 2 (Tue 1 Dec) (they use fixtures first) |
| 192 engineer_review interrupt + confirm API (edit... | M2 Gauri | 646 | Day 2 (Tue 1 Dec) |
| 155 Corpus: hand over the existing manuals, SOPs and... | M2 Gauri | 158b | Day 3 (Wed 2 Dec) (they use fixtures first) |
| 155 Corpus: hand over the existing manuals, SOPs and... | M5 Deepali | 156 | Day 3 (Wed 2 Dec) (they use fixtures first) |
| 155 Corpus: hand over the existing manuals, SOPs and... | M1 Siddharaj | 541 | Day 3 (Wed 2 Dec) (they use fixtures first) |
| 170 spec/states.yaml + transition engine + property... | M2 Gauri | 711 | Day 3 (Wed 2 Dec) |
| 178 End-to-end: webhook → job → graph → WO on... | M5 Deepali | 221 | Day 4 (Thu 3 Dec) |
| 173 diagnose + validate_evidence (structured output... | M2 Gauri | 174 | Day 5 (Fri 4 Dec) |
| 118 Ticket 360 timeline API: ticket_events +... | M4 Priyanshu | 211 | Day 6 (Sat 5 Dec) (they use fixtures first) |
| 118 Ticket 360 timeline API: ticket_events +... | M4 Priyanshu | 342 | Day 6 (Sat 5 Dec) (they use fixtures first) |
| 301 Customer sign-up + phone or email OTP login (allow-listed... | M5 Deepali | 302 | Day 6 (Sat 5 Dec) |
| 301 Customer sign-up + phone or email OTP login (allow-listed... | M4 Priyanshu | 315 | Day 6 (Sat 5 Dec) (they use fixtures first) |
| 610 Design self-healing: failure signals, attribution... | M2 Gauri | 620 | Day 6 (Sat 5 Dec) |
| 622 Failure capture API: engineer "fix did not work"... | M1 Siddharaj | 624 | Day 9 (Tue 8 Dec) |
| 622 Failure capture API: engineer "fix did not work"... | M4 Priyanshu | 648 | Day 9 (Tue 8 Dec) (they use fixtures first) |
| 323 Offers: accept / reject with reason, 30-min... | M4 Priyanshu | 324 | Day 11 (Thu 10 Dec) (they use fixtures first) |
| 194 Settle: a closed work order creates a CANDIDATE... | M1 Siddharaj | 194b | Day 12 (Fri 11 Dec) |
| 194 Settle: a closed work order creates a CANDIDATE... | M1 Siddharaj | 564 | Day 12 (Fri 11 Dec) |
| 194 Settle: a closed work order creates a CANDIDATE... | M2 Gauri | 626 | Day 12 (Fri 11 Dec) |
| 222 Runners: Q&A + citation correctness, leakage... | M5 Deepali | 223 | Day 13 (Sat 12 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 30 Nov (Phase 1), 7 SP
- **116** (2 SP, tier A) Postgres job queue (jobs table, FOR UPDATE SKIP LOCKED, retries, dead-letter) + worker runner
  - Where: backend: app/jobs
  - Done when: Two workers never take the same job
  - Phase 0 built: the queue and worker are built: `app/jobs/runner.py` (`enqueue` checks the type and payload against `contracts/jobs.yaml`, claims with `FOR UPDATE SKIP LOCKED`, marks done or failed, retries with backoff when `retry.max_attempts` and `retry.backoff_base_seconds` are set), `python -m app.jobs.runner`, table `app.jobs`. Foundation: ask M1 to change the runner. Left: dead-letter handling, the retry values (`TODO-M1`), your handlers.
- **157a** (1 SP, tier A) Seed safety set: 10 unsafe + 5 benign prompts
  - Where: backend: scripts/seed + fixtures/
  - Done when: Set committed; used by FSA-181
- **171** (2 SP, tier A) LangGraph state, Postgres checkpointer, agent_runs/agent_steps tracer, token cost meter
  - Where: backend: app/modules/agents
  - Done when: Every node writes a step row with tokens and latency
  - Phase 0 built: the graph registry and the four graph shells run with LangGraph state and the Postgres checkpointer wired (`app/modules/agents/checkpointer.py`; `scripts/setup_checkpointer.py` creates the tables in schema `app`). Left: the `agent_runs` and `agent_steps` tracer and the token cost meter.
- **191** (2 SP, tier A) structure_notes + draft_visit_log
  - Where: backend: app/modules/agents/graphs/finish_settle
  - Done when: Draft from rough notes in < 20 s
  - After your own: 171
  - Phase 0 built: `POST /jobs/{id}/notes`, `/draft-log` and `/confirm-log` answer fixed data in `app/modules/tickets/router.py`.

### Day 2: Tue 1 Dec (Phase 1), 7 SP
- **114** (2 SP, tier A) RBAC dependency (customer, engineer, lead, admin) + cert lookup + admin user/cert APIs
  - Where: backend: app/modules/auth
  - Done when: Unauthorised role → 403; tests per route
  - Depends: needs 113 (M2, Day 1)
  - Phase 0 built: role checks on every endpoint already come from the contract (`x-roles`, `guard()`), and roles are data (`fixtures/roles.json`). Admin users, certifications and contacts answer from fixtures in `app/modules/core/router.py` (M2's folder). Left: certification lookup and real admin APIs, with M2.
- **117** (2 SP, tier A) Notifications table + SSE stream + “ticket done / approval needed / escalation” events
  - Where: backend: app/modules/notifications
  - Done when: Lead sees in-app notification within 3 s
  - After your own: 114
  - Phase 0 built: `GET /notifications` and `GET /notifications/stream` answer one fixed notification (`app/modules/notifications/router.py`); the `Notifier` port, its Fake and `app.notifications` exist. Left: real events and the stream.
- **185** (1 SP, tier A) Engineer Copilot API: SSE endpoint, ticket scope check, session persistence
  - Where: backend: app/modules/agents
  - Done when: First token < 3 s p50
  - Depends: needs 113 (M2, Day 1)
  - Phase 0 built: `/copilot/sessions`, `/messages` and `/stream` answer fixed data with one citation (`app/modules/agents/router.py`). Left: the real session, scope check and stream.
- **192** (2 SP, tier A) engineer_review interrupt + confirm API (edit before close)
  - Where: backend: app/modules/agents/graphs/finish_settle + the module's `router.py`
  - Done when: Graph resumes from checkpoint after confirm
  - After your own: 191
  - Phase 0 built: `POST /jobs/{id}/confirm-log` answers fixed data; the engineer review step is not built.

### Day 3: Wed 2 Dec (Phase 2), 7 SP
- **124** (2 SP, tier A) ticket.created webhook (HMAC-signed) → api receiver → enqueue triage job
  - Where: backend: app/modules/mock_sms
  - Done when: Bad signature → 401; job created exactly once
  - Depends: needs 122 (M2, Day 2)
  - After your own: 116
  - Phase 0 built: the `ticket.created` payload and HMAC headers are in `contracts/jobs.yaml`, and the job type `triage_ticket` has a stub handler. The receiving route is NOT in the API contract: add it to `contracts/openapi/fieldserve.v1.yaml` first in a contract PR (the contract test fails on undocumented routes).
- **155** (3 SP, tier A) Corpus: hand over the existing manuals, SOPs and bulletins to M1 (ingestion corpus folder), mark the gold sections for evaluation, restricted bulletins carry canaries....
  - Where: ingestion: corpus/ and historical_work_orders/
  - Done when: Every gold procedure section exists exactly once
  - Depends: needs 151 (M5, Day 1)
- **170** (2 SP, tier A) spec/states.yaml + transition engine + property tests (no dead ends, all reachable)
  - Where: backend: spec/states.yaml + app/modules/tickets
  - Done when: Every non-terminal state has an exit; diagram generated
  - Phase 0 built: `spec/states.yaml` is a DRAFT of 12 states (the plan never lists them) with property tests for dead ends and reachability. Review it with M2, M4 and M1 first, then build the transition engine.

### Day 4: Thu 3 Dec (Phase 2), 7 SP
- **172** (3 SP, tier A) Nodes: load_context, extract_signals (vision), parallel retrieval fan-out
  - Where: backend: app/modules/agents
  - Done when: Runs on 5 sample tickets
  - Depends: needs 122 (M2, Day 2); needs 392a (M2, Day 1)
  - After your own: 171
  - Phase 0 built: the triage graph shell and the sms and knowledge MCP stubs exist (`/mcp/<name>/mcp`, dev and test only).
- **176** (1 SP, tier A) assign_engineer rule (skill, cert, depot distance, load)
  - Where: backend: app/modules/agents
  - Done when: Restricted procedure → certified engineer
  - Depends: needs 153 (M5, Day 3)
- **177** (2 SP, tier A) threshold_router → create WO or draft + approval row via repository stub (real API wired D5) + notify
  - Where: backend: app/modules/agents
  - Done when: < ₹50,000 → WO OPEN; ≥ → DRAFT + approval with due time by priority
  - Depends: needs 141 (M2, Day 3); needs 144 (M2, Day 3)
  - Phase 0 built: `GET /approvals` and the decision route answer fixed data; the sms-mcp stub enforces the cost-threshold rule.
- **178** (1 SP, tier A) End-to-end: webhook → job → graph → WO on deployed dev
  - Where: backend: tests/ (end-to-end on the dev environment) + app/modules/agents
  - Done when: M1 milestone demo
  - After your own: 124, 177

### Day 5: Fri 4 Dec (Phase 3), 7 SP
- **173** (3 SP, tier A) diagnose + validate_evidence (structured output, ≤ 2 retries, needs_review path)
  - Where: backend: app/modules/agents
  - Done when: Cited evidence ids all exist in retrieved set
  - Depends: use fixtures until 162 (M1, Day 4)
  - After your own: 172
  - Phase 0 built: all four graphs are shells that call the LLM port once per node (`app/modules/agents/nodes/shell.py`); `FakeLLM` takes scripted replies for tests.
- **175b** (2 SP, tier A) Shared policy module: priority with customer safety flag, approval due times, computed confidence (0.5A + 0.3M + 0.2C)
  - Where: backend: app/modules/agents
  - Done when: Ticket with the flag triages CRITICAL even for a minor fault
  - After your own: 170
  - Phase 0 built: the priority and SLA keys exist in the registry as `TODO-M1`.
- **181** (2 SP, tier A) Copilot safety_guard (Content Safety + rules + mini classifier) → refuse + escalation + lead notify
  - Where: backend: app/modules/agents
  - Done when: Refuses all 10 seed unsafe prompts and passes the 5 benign ones (full 25 + 15 run in FSA-222)
  - After your own: 171, 157a

### Day 6: Sat 5 Dec (Phase 3), 7 SP
- **118** (3 SP, tier A) Ticket 360 timeline API: ticket_events + agent_steps + chat + audit merged by trace_id
  - Where: backend: app/modules/tickets (timeline) + the module's `router.py`
  - Done when: Lead can replay a ticket end to end
  - After your own: 171
  - Phase 0 built: `GET /tickets/{id}/timeline` answers two fixed events from the fixtures.
- **301** (3 SP, tier A) Customer sign-up + login by phone number or email plus a one-time code (allow-listed contacts; email adapter on the Azure test domain, Fake adapter locally)
  - Where: backend: app/modules/auth
  - Done when: OTP hashed, 10-min expiry, 5 tries, rate-limited; unknown email gets the same reply
  - Depends: needs 113 (M2, Day 1); needs 303 (M5, Day 3)
  - Phase 0 built: a customer can already log in with a phone number or email plus a one-time code (D-020; allow-listed contacts are the fixture users). Left: sign-up and real contacts, with an email adapter on the Azure test domain (Mailpit and Docker are dropped, D-017). Locally the code is printed in the backend window.
- **610** (1 SP, tier B) Design self-healing: failure signals, attribution rule (count a failure only if the recommendation was followed), lesson schema, probation policy
  - Where: docs/ (one-page note in the repo)
  - Done when: One page; rules testable; reviewed by Siddharaj and Gauri

### Day 7: Sun 6 Dec (Phase 4), 7 SP
- **175** (2 SP, tier A) Estimator & priority engine (pure Python, 100 % unit-tested)
  - Where: backend: app/modules/agents
  - Done when: Golden tests for 10 hand-calculated cases
- **176b** (2 SP, tier A) Approval timers: due by priority, CRITICAL fast lane, escalation chain
  - Where: backend: app/modules/agents
  - Done when: CRITICAL ₹3.2 lakh draft pages the lead at t = 0 and escalates at 15 min
  - Depends: needs 144 (M2, Day 3)
  - After your own: 175b
  - Phase 0 built: the approval timer keys (`approval.timer_minutes_by_priority`, `approval.escalation_chain`) exist in the registry as `TODO-M1`.
- **186** (2 SP, tier A) Copilot job intents: route_intent, list_my_jobs / get_ticket / get_work_order / visit pack via sms-mcp, answer_from_records, summarise_history
  - Where: backend: app/modules/agents/graphs/copilot
  - Done when: Engineer gets correct record answers for own tickets only
  - Depends: needs 392 (M2, Day 6)
  - After your own: 185
- **187** (1 SP, tier A) action_proposals + confirm endpoint (Copilot proposes start visit / open Finish wizard / escalate; engineer confirms)
  - Where: backend: app/modules/agents
  - Done when: No write happens without a confirm tap
  - Depends: needs 392 (M2, Day 6)

### After 6 Dec (rest of the scope)

**Mon 7 Dec** (Day 8), 7 SP
- **321** (2 SP, tier B) Engineer availability calendar API (slots, leave)
  - Where: backend: app/modules/tickets
  - Done when: Availability used by assignment
  - Phase 0 built: table `svc.engineer_availability` exists (migration 0001).
- **322** (2 SP, tier B) Candidate filter + scoring engine
  - Where: backend: app/modules/tickets
  - Done when: Deterministic, unit-tested
  - After your own: 321
- **606** (1 SP, tier B) Release config for the graphs: checkpointer tables migrated, MCP allow-lists and prompts frozen, worker settings checked in the deployed environment
  - Where: backend: app/modules/agents + app/db/migrations
  - Done when: Graph worker runs a full ticket on the deployed environment
  - Depends: needs 603 (M5, Day 5)
  - After your own: 178
  - Phase 0 built: `scripts/setup_checkpointer.py` creates the checkpoint tables; the startup guard and the worker settings are in place.
- **665** (2 SP, tier B) High-voltage safety: tag critical procedures in the corpus; Copilot shows the official SOP section + lockout checklist verbatim; refuse when there is no source
  - Where: backend: app/modules/agents (safety) + corpus tags
  - Done when: No paraphrased safety step; refusal when source missing
  - After your own: 181, 155

**Tue 8 Dec** (Day 9), 7 SP
- **002** (1 SP, tier C) DLT entity, sender ID and template registration kick-off (needed in Phase 2)
  - Where: backend: docs/
  - Done when: Registration submitted with the manager
- **527** (2 SP, tier B) LangGraph design: Triage, Intake, Copilot, Finish / Settle - state, nodes, interrupts, parallel fan-out, retries
  - Where: docs/ (design note)
  - Done when: One diagram per graph with node-wise flow and interrupt points
- **622** (2 SP, tier B) Failure capture API: engineer "fix did not work" with required fields (followed the recommendation? what was done, what worked, why it failed)
  - Where: backend: app/modules/feedback
  - Done when: Cannot submit without the required fields
  - Depends: needs 620 (M2, Day 8)
  - After your own: 192
  - Phase 0 built: job type `reflect_failure` has a stub handler; `POST /jobs/{id}/fix-failed` answers fixed data.
- **669** (2 SP, tier B) Language detect + reply in the same language (English, Hindi, Marathi) in Intake and Copilot; store original + English copy
  - Where: backend: app/modules/agents + app/core
  - Done when: Hindi complaint creates an English ticket with the original kept
  - Depends: needs 311 (M5, Day 3); needs 183 (M1, Day 4)

**Wed 9 Dec** (Day 10), 7 SP
- **621** (2 SP, tier B) record_recommendation: save which KB entry, which tier and which fix was shown, for every ticket
  - Where: backend: app/modules/feedback
  - Done when: Every work order links to its recommendation
  - Depends: needs 620 (M2, Day 8)
  - After your own: 177
- **634** (1 SP, tier B) Wire fast path into Triage and Copilot: show as a suggestion with stats, never auto-apply
  - Where: backend: app/modules/agents + app/modules/retrieval/fastpath
  - Done when: Card shows fix, success rate and alternatives
  - Depends: needs 631 (M1, Day 9); needs 183 (M1, Day 4)
  - After your own: 172
- **692** (2 SP, tier B) Versioned prompt store with variants (A/B) and a loader used by every graph; prompts never live in code
  - Where: backend: prompts/ + app/modules/core
  - Done when: Prompt change needs no deploy; each run records the prompt version
  - Depends: needs 690 (M2, Day 3)
  - After your own: 171
  - Phase 0 built: the `prompts/` folder is empty and the `app.prompts` table exists.
- **693** (2 SP, tier B) Data-driven graph wiring: tool allow-lists, routing rules and the state machine loaded from config and spec files
  - Where: backend: app/modules/agents + config/
  - Done when: Changing an allow-list needs no code change
  - Depends: needs 690 (M2, Day 3); needs 391 (M2, Day 5)
  - After your own: 170

**Thu 10 Dec** (Day 11), 7 SP
- **118b** (1 SP, tier C) Outbox with 60 s grace + correction notices on undo
  - Where: backend: app/modules/tickets (outbox)
  - Done when: Undo at 30 s sends nothing; at 5 min sends a correction
  - After your own: 118
- **323** (3 SP, tier B) Offers: accept / reject with reason, 30-min timeout, reassign, escalate after 3
  - Where: backend: app/modules/tickets
  - Done when: No ticket left unassigned silently
  - After your own: 322
  - Phase 0 built: `POST /engineer/offers/{id}/accept` and `/reject` answer fixed data; the `app.offers` table exists.
- **581** (2 SP, tier B) Graph tests with Fake LLM: Triage, Finish / Settle paths, interrupts and retries
  - Where: backend: tests/graphs
  - Done when: Every graph has a happy path and a failure path test
  - Depends: needs 193 (M2, Day 4)
  - After your own: 178
  - Phase 0 built: `tests/graphs` already runs every graph once with `FakeLLM` and the in-memory checkpointer; `tests/integration` runs the Postgres checkpointer.
- **629** (1 SP, tier B) Triage and Copilot prompts use "already tried, did not work" and propose a refined fix
  - Where: backend: prompts/ + app/modules/agents
  - Done when: Second ticket with a failed first fix gets a different recommendation
  - Depends: needs 628 (M1, Day 10); needs 183 (M1, Day 4)
  - After your own: 173

**Fri 11 Dec** (Day 12), 7 SP
- **157** (2 SP, tier C) Eval sets: 40 on-site Q&A with gold sections, 30 leakage, 25 unsafe + 15 benign-safety prompts
  - Where: backend: scripts/seed + fixtures/
  - Done when: Reviewed by a second member
  - After your own: 155
- **194** (2 SP, tier C) Settle: a closed work order creates a CANDIDATE KB entry. Automatic gates decide (no lead approval). Dedupe and publish are FSA-562 to FSA-564 and FSA-194b
  - Where: backend: app/modules/learning
  - Done when: Approved entry is searchable within 1 min; deemed completions flagged
  - Depends: needs 144 (M2, Day 3); use fixtures until 545 (M1, Day 3); needs 193 (M2, Day 4)
- **341** (2 SP, tier B) Email/SMS notifications via ACS + in-app; manager “job done” alerts
  - Where: backend: app/modules/notifications
  - Done when: Templates for 6 events
  - After your own: 117
- **394** (1 SP, tier C) [Phase 2] MCP Toolbox container: tools.yaml, read-only role, safe views (catalogue, fault codes, stock)
  - Where: backend: app/modules/mcp
  - Done when: No execute-SQL tool loaded
  - Depends: needs 121 (M2, Day 2)

**Sat 12 Dec** (Day 13), 7 SP
- **222** (2 SP, tier C) Runners: Q&A + citation correctness, leakage, unsafe refusal + false-refusal
  - Where: backend: eval/
  - Done when: Leakage gate wired into CI
  - Depends: needs 184 (M1, Day 5)
  - After your own: 157
- **420** (3 SP, tier C) [Phase 2] Open-source fallbacks: Qdrant VectorStore, Ollama LLM + embedder, Llama Guard
  - Where: backend: .github/workflows + infra/
  - Done when: Switch test passes with each primary disabled
  - Depends: use fixtures until 166 (M1, Day 5)
- **666** (2 SP, tier B) Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from a taxonomy; red-team script runs in CI
  - Where: backend: tests/ (safety red-team)
  - Done when: All unsafe prompts refused; false-refusal rate reported
  - After your own: 157, 665

**Sun 13 Dec** (Day 14), 1 SP
- **668** (1 SP, tier C) Multilingual eval set (Hindi, Marathi, Hinglish) and checks
  - Where: backend: scripts/seed + fixtures/
  - Done when: Pass rate reported per language
  - After your own: 669

**Mon 14 Dec** (Day 15), 2 SP
- **680** (2 SP, tier C) Self-healing simulation: scripted failed fix leads to a lesson, probation, and a different next recommendation
  - Where: backend: tests/ (self-healing simulation)
  - Done when: Scenario passes without manual steps
  - Depends: needs 626 (M2, Day 14)
  - After your own: 629

**Tue 15 Dec** (Day 16), 1 SP
- **587** (1 SP, tier C) Bug triage and fixes before Phase 1 demo (own area)
  - Where: backend: app/modules/agents
  - Done when: No open blocker in own area
  - Depends: needs 583 (M5, Day 15)

**Wed 16 Dec** (Day 17), 2 SP
- **704** (2 SP, tier C) Autonomy tests: poisoned lesson, contradicting lessons, safety-critical lesson, breaker trip and resume
  - Where: backend: tests/ (autonomy)
  - Done when: All five scenarios pass with no manual step
  - Depends: needs 700 (M1, Day 11); needs 703 (M1, Day 16)

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 155, they need 171, they need 178, they need 222, they need 301, you need 151 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 114, they need 117, they need 155, they need 170, they need 171, they need 173 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 114, they need 117, they need 118, they need 185, they need 192, they need 301 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 116, they need 155, they need 194, they need 622, you need 162, you need 166 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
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
5. Call the dev login for your role. PowerShell: `Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/dev-login -ContentType application/json -Body '{"role":"engineer"}'`
6. Run your own module's tests (`uv run pytest -q tests/graphs`, `-k jobs`, `-k contract`). Read your module README.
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
