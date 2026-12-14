# Guide for M3 Fatema

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 50 tasks, 96 SP. All of it is planned by Day 14 (Sun 20 Dec).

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

## 3. What you get from Phase 0
- Backend repo with the app, the migration with **every table already created**, ports with Fake adapters, the config service skeleton, endpoints answering from fixtures, graph shells, MCP stubs, worker entry, CI green.
- All contracts in `contracts/` and the fixtures in `fixtures/`.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 124 | 122 Mock SMS REST API: assets, history, contracts... | M2 Gauri | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 172 | 122 Mock SMS REST API: assets, history, contracts... | M2 Gauri | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 725 | 724 Calculator tool set in the MCP layer: sum... | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 155 | 151 Product catalogue: 5 models, ~50 fault codes... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 176 | 153 Engineers (~15) with skills/certifications + demo... | M5 Deepali | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 177 | 141 Tool Gateway module: schema, policy, idempotency... | M2 Gauri | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 177 | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 173 | 162 Hybrid retrieval in PostgreSQL: one SQL for... | M1 Siddharaj | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 176b | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 187 | 392 sms-mcp server (FastMCP, stateless Streamable... | M2 Gauri | Day 6 (Sat 12 Dec) | Take the next task and raise a blocker |
| 301 | 303 svc.customer_contacts seed + customer-scoped read... | M5 Deepali | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 186 | 392 sms-mcp server (FastMCP, stateless Streamable... | M2 Gauri | Day 6 (Sat 12 Dec) | Take the next task and raise a blocker |
| 194 | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 194 | 545 Upserter: id doc:section:chunk, content-hash... | M1 Siddharaj | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 194 | 193 Settle job: on review submitted or 48 h without... | M2 Gauri | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 222 | 184 Copilot cited_answer with [S#] citations +... | M1 Siddharaj | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 394 | 121 svc schema + migrations + staged idempotent seed... | M2 Gauri | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 622 | 620 Migration: recommendations... | M2 Gauri | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 669 | 311 Customer Intake graph: route_intent... | M5 Deepali | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 669 | 183 Copilot fix path: query_rewrite + knowledge-mcp... | M1 Siddharaj | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 634 | 631 Fast path tier 2: one vector search over active... | M1 Siddharaj | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 634 | 183 Copilot fix path: query_rewrite + knowledge-mcp... | M1 Siddharaj | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 692 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 693 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 693 | 391 MCP client wrapper: allow-lists per graph... | M2 Gauri | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 420 | 166 Provider adapters (LLM, Embedder, VectorStore... | M1 Siddharaj | Day 6 (Sat 12 Dec) | Build against the contract and fixtures until it is ready |
| 606 | 603 Release checklist, rollback steps and smoke tests... | M5 Deepali | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 621 | 620 Migration: recommendations... | M2 Gauri | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 629 | 628 Retrieval returns worked AND failed cases and... | M1 Siddharaj | Day 11 (Thu 17 Dec) | Take the next task and raise a blocker |
| 629 | 183 Copilot fix path: query_rewrite + knowledge-mcp... | M1 Siddharaj | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 581 | 193 Settle job: on review submitted or 48 h without... | M2 Gauri | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 680 | 626 Policy engine: money, safety and legal decisions... | M2 Gauri | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 114 RBAC dependency (customer, engineer, lead, admin)... | M2 Gauri | 115 | Day 1 (Mon 7 Dec) |
| 114 RBAC dependency (customer, engineer, lead, admin)... | M4 Priyanshu | 214 | Day 1 (Mon 7 Dec) (they use fixtures first) |
| 117 Notifications table + SSE stream + “ticket done /... | M2 Gauri | 331 | Day 1 (Mon 7 Dec) |
| 117 Notifications table + SSE stream + “ticket done /... | M4 Priyanshu | 316 | Day 1 (Mon 7 Dec) (they use fixtures first) |
| 117 Notifications table + SSE stream + “ticket done /... | M4 Priyanshu | 729 | Day 1 (Mon 7 Dec) (they use fixtures first) |
| 171 LangGraph state, Postgres checkpointer... | M2 Gauri | 391 | Day 1 (Mon 7 Dec) |
| 171 LangGraph state, Postgres checkpointer... | M5 Deepali | 311 | Day 1 (Mon 7 Dec) |
| 171 LangGraph state, Postgres checkpointer... | M2 Gauri | 670 | Day 1 (Mon 7 Dec) |
| 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M1 Siddharaj | 560 | Day 2 (Tue 8 Dec) |
| 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M1 Siddharaj | 727 | Day 2 (Tue 8 Dec) |
| 185 Engineer Copilot API: SSE endpoint, ticket scope... | M4 Priyanshu | 203 | Day 2 (Tue 8 Dec) (they use fixtures first) |
| 192 engineer_review interrupt + confirm API (edit... | M4 Priyanshu | 204 | Day 2 (Tue 8 Dec) (they use fixtures first) |
| 192 engineer_review interrupt + confirm API (edit... | M2 Gauri | 646 | Day 2 (Tue 8 Dec) |
| 155 Corpus: hand over the existing manuals, SOPs and... | M2 Gauri | 158b | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 155 Corpus: hand over the existing manuals, SOPs and... | M5 Deepali | 156 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 155 Corpus: hand over the existing manuals, SOPs and... | M1 Siddharaj | 541 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 170 spec/states.yaml + transition engine + property... | M2 Gauri | 711 | Day 5 (Fri 11 Dec) |
| 178 End-to-end: webhook → job → graph → WO on... | M5 Deepali | 221 | Day 5 (Fri 11 Dec) |
| 173 diagnose + validate_evidence (structured output... | M2 Gauri | 174 | Day 6 (Sat 12 Dec) |
| 118 Ticket 360 timeline API: ticket_events +... | M4 Priyanshu | 211 | Day 7 (Sun 13 Dec) (they use fixtures first) |
| 118 Ticket 360 timeline API: ticket_events +... | M4 Priyanshu | 342 | Day 7 (Sun 13 Dec) (they use fixtures first) |
| 301 Customer login with the registered phone number +... | M5 Deepali | 302 | Day 7 (Sun 13 Dec) |
| 301 Customer login with the registered phone number +... | M4 Priyanshu | 315 | Day 7 (Sun 13 Dec) (they use fixtures first) |
| 194 Settle: a closed work order creates a CANDIDATE... | M1 Siddharaj | 194b | Day 8 (Mon 14 Dec) |
| 194 Settle: a closed work order creates a CANDIDATE... | M1 Siddharaj | 564 | Day 8 (Mon 14 Dec) |
| 194 Settle: a closed work order creates a CANDIDATE... | M2 Gauri | 626 | Day 8 (Mon 14 Dec) |
| 610 Design self-healing: failure signals, attribution... | M2 Gauri | 620 | Day 8 (Mon 14 Dec) |
| 222 Runners: Q&A + citation correctness, leakage... | M5 Deepali | 223 | Day 9 (Tue 15 Dec) |
| 622 Failure capture API: engineer "fix did not work"... | M1 Siddharaj | 624 | Day 10 (Wed 16 Dec) |
| 622 Failure capture API: engineer "fix did not work"... | M4 Priyanshu | 648 | Day 10 (Wed 16 Dec) (they use fixtures first) |
| 323 Offers: accept / reject with reason, 30-min... | M4 Priyanshu | 324 | Day 13 (Sat 19 Dec) (they use fixtures first) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 7 Dec (Phase 1), 7 SP
- **114** (2 SP, tier A) RBAC dependency (customer, engineer, lead, admin) + cert lookup + admin user/cert APIs
  - Where: backend: app/modules/auth
  - Done when: Unauthorised role → 403; tests per route
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **117** (2 SP, tier A) Notifications table + SSE stream + “ticket done / approval needed / escalation” events
  - Where: backend: app/modules/notifications
  - Done when: Lead sees in-app notification within 3 s
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 114
- **157a** (1 SP, tier A) Seed safety set: 10 unsafe + 5 benign prompts
  - Where: backend: scripts/seed + fixtures/
  - Done when: Set committed; used by FSA-181
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **171** (2 SP, tier A) LangGraph state, Postgres checkpointer, agent_runs/agent_steps tracer, token cost meter
  - Where: backend: app/modules/agents
  - Done when: Every node writes a step row with tokens and latency
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 2: Tue 8 Dec (Phase 1), 7 SP
- **116** (2 SP, tier A) Postgres job queue (jobs table, FOR UPDATE SKIP LOCKED, retries, dead-letter) + worker runner
  - Where: backend: app/jobs
  - Done when: Two workers never take the same job
  - Why: Background work (triage, learning, ingestion) needs a queue.
  - How (sub-tasks):
    1. Create the jobs table.
    2. Take jobs with `FOR UPDATE SKIP LOCKED`.
    3. Add retry and dead-letter.
    4. Write the worker loop.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **185** (1 SP, tier A) Engineer Copilot API: SSE endpoint, ticket scope check, session persistence
  - Where: backend: app/modules/agents
  - Done when: First token < 3 s p50
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **191** (2 SP, tier A) structure_notes + draft_visit_log
  - Where: backend: app/modules/agents/graphs/finish_settle
  - Done when: Draft from rough notes in < 20 s
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 171
- **192** (2 SP, tier A) engineer_review interrupt + confirm API (edit before close)
  - Where: backend: app/modules/agents/graphs/finish_settle + app/api/v1
  - Done when: Graph resumes from checkpoint after confirm
  - Why: The engineer must check the AI log before the job closes.
  - How (sub-tasks):
    1. Add an interrupt in the Finish graph.
    2. Add a confirm API that accepts edits.
    3. Save the edited log.
    4. Test confirm and reject.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 191

### Day 3: Wed 9 Dec (Phase 1), 7 SP
- **124** (2 SP, tier A) ticket.created webhook (HMAC-signed) → api receiver → enqueue triage job
  - Where: backend: app/modules/mock_sms
  - Done when: Bad signature → 401; job created exactly once
  - Why: A new ticket must start triage by itself (brief rule 3).
  - How (sub-tasks):
    1. Sign the webhook with HMAC.
    2. The receiver checks it and queues a triage job.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 122 (M2, Day 2)
  - After your own: 116
- **172** (3 SP, tier A) Nodes: load_context, extract_signals (vision), parallel retrieval fan-out
  - Where: backend: app/modules/agents
  - Done when: Runs on 5 sample tickets
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 122 (M2, Day 2)
  - After your own: 171
- **725** (2 SP, tier A) Estimate and priority node: model builds the estimate with working using tools + calculator, then hands to the checker (FSA-175)
  - Where: backend: app/modules/agents/graphs/triage
  - Done when: Model output has line items, hours, parts, totals, priority
  - Why: The model makes the estimate. Code only checks it.
  - How (sub-tasks):
    1. Build one graph node.
    2. The model reads the ticket, uses tools and the calculator, and returns line items, hours, parts, totals and priority with its working.
    3. Pass the result to the checker (FSA-175).
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 724 (M2, Day 1)
  - After your own: 172

### Day 4: Thu 10 Dec (Phase 2), 7 SP
- **155** (3 SP, tier A) Corpus: hand over the existing manuals, SOPs and bulletins to M1 (ingestion corpus folder), mark the gold sections for evaluation, restricted bulletins carry canaries....
  - Where: ingestion: corpus/ and historical_work_orders/
  - Done when: Every gold procedure section exists exactly once
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 151 (M5, Day 1)
- **175** (3 SP, tier A) Estimate checker: Pydantic format check + Python maths and facts check (sums, prices, stock, SLA time) + retry loop (max 2) + needs_review draft; cost threshold in code
  - Where: backend: app/modules/agents/estimate (checker)
  - Done when: Golden tests for 10 hand-calculated cases
  - Why: A wrong estimate must never reach a customer or the lead.
  - How (sub-tasks):
    1. Step 1 Pydantic checks the shape.
    2. Step 2 Python recomputes sums, compares prices and stock with the database, recomputes time to SLA.
    3. Step 3 on error send the exact message back to the model.
    4. Max 2 retries.
    5. Step 4 still wrong: save as draft with `needs_review`.
    6. The cost threshold is enforced here in code.
    7. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 725
- **176** (1 SP, tier A) assign_engineer rule (skill, cert, depot distance, load)
  - Where: backend: app/modules/agents
  - Done when: Restricted procedure → certified engineer
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 153 (M5, Day 3)

### Day 5: Fri 11 Dec (Phase 2), 7 SP
- **170** (2 SP, tier A) spec/states.yaml + transition engine + property tests (no dead ends, all reachable)
  - Where: backend: spec/states.yaml + app/modules/tickets
  - Done when: Every non-terminal state has an exit; diagram generated
  - Why: The ticket lifecycle must not have dead ends.
  - How (sub-tasks):
    1. Write `spec/states.yaml`.
    2. Build the transition engine that reads it.
    3. Add property tests: all states reachable, none stuck.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **177** (2 SP, tier A) threshold_router → create WO or draft + approval row via repository stub (real API wired D5) + notify
  - Where: backend: app/modules/agents
  - Done when: < ₹50,000 → WO OPEN; ≥ → DRAFT + approval with due time by priority
  - Why: Big costs need a human. Small ones must not wait.
  - How (sub-tasks):
    1. Read the cost threshold from config.
    2. At or below: create the work order.
    3. Above: create a draft and an approval row, notify the lead.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 141 (M2, Day 3); needs 144 (M2, Day 3)
  - After your own: 175
- **178** (1 SP, tier A) End-to-end: webhook → job → graph → WO on deployed dev
  - Where: backend: tests/ (end-to-end on the dev environment) + app/modules/agents
  - Done when: M1 milestone demo
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 124, 177
- **181** (2 SP, tier A) Copilot safety_guard (Content Safety + rules + mini classifier) → refuse + escalation + lead notify
  - Where: backend: app/modules/agents
  - Done when: Refuses all 10 seed unsafe prompts and passes the 5 benign ones (full 25 + 15 run in FSA-222)
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 171, 157a

### Day 6: Sat 12 Dec (Phase 2), 7 SP
- **173** (3 SP, tier A) diagnose + validate_evidence (structured output, ≤ 2 retries, needs_review path)
  - Where: backend: app/modules/agents
  - Done when: Cited evidence ids all exist in retrieved set
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 162 (M1, Day 4)
  - After your own: 172, 725
- **175b** (2 SP, tier A) Shared policy module: priority with customer safety flag, approval due times, computed confidence (0.5A + 0.3M + 0.2C)
  - Where: backend: app/modules/agents
  - Done when: Ticket with the flag triages CRITICAL even for a minor fault
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 170
- **176b** (2 SP, tier A) Approval timers: due by priority, CRITICAL fast lane, escalation chain
  - Where: backend: app/modules/agents
  - Done when: CRITICAL ₹3.2 lakh draft pages the lead at t = 0 and escalates at 15 min
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 144 (M2, Day 3)
  - After your own: 175b

### Day 7: Sun 13 Dec (Phase 3), 7 SP
- **118** (3 SP, tier A) Ticket 360 timeline API: ticket_events + agent_steps + chat + audit merged by trace_id
  - Where: backend: app/modules/tickets (timeline) + app/api/v1
  - Done when: Lead can replay a ticket end to end
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 171
- **187** (1 SP, tier A) action_proposals + confirm endpoint (Copilot proposes start visit / open Finish wizard / escalate; engineer confirms)
  - Where: backend: app/modules/agents
  - Done when: No write happens without a confirm tap
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 392 (M2, Day 6)
- **301** (3 SP, tier A) Customer login with the registered phone number + email (matched to admin-registered contacts; no code is sent). Separate customer entry, no role picker
  - Where: backend: app/modules/auth
  - Done when: Registered phone + email logs in; an unregistered pair gets the same generic error; attempts are rate-limited
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 303 (M5, Day 3)

### Day 8: Mon 14 Dec (Phase 3), 7 SP
- **157** (2 SP, tier C) Eval sets: 40 on-site Q&A with gold sections, 30 leakage, 25 unsafe + 15 benign-safety prompts
  - Where: backend: scripts/seed + fixtures/
  - Done when: Reviewed by a second member
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 155
- **186** (2 SP, tier A) Copilot job intents: route_intent, list_my_jobs / get_ticket / get_work_order / visit pack via sms-mcp, answer_from_records, summarise_history
  - Where: backend: app/modules/agents/graphs/copilot
  - Done when: Engineer gets correct record answers for own tickets only
  - Why: Agents reach systems only through tools. Tools are allow-listed and audited.
  - How (sub-tasks):
    1. Write the tool schema first.
    2. Build the tool.
    3. Allow it for named graphs only.
    4. Test scope and the Tool Gateway.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 392 (M2, Day 6)
  - After your own: 185
- **194** (2 SP, tier C) Settle: a closed work order creates a CANDIDATE KB entry. Automatic gates decide (no lead approval). Dedupe and publish are FSA-562 to FSA-564 and FSA-194b
  - Where: backend: app/modules/learning
  - Done when: Approved entry is searchable within 1 min; deemed completions flagged
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 144 (M2, Day 3); use fixtures until 545 (M1, Day 4); needs 193 (M2, Day 4)
- **610** (1 SP, tier B) Design self-healing: failure signals, attribution rule (count a failure only if the recommendation was followed), lesson schema, probation policy
  - Where: docs/ (one-page note in the repo)
  - Done when: One page; rules testable; reviewed by Siddharaj and Gauri
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 9: Tue 15 Dec (Phase 3), 7 SP
- **118b** (1 SP, tier C) Outbox with 60 s grace + correction notices on undo
  - Where: backend: app/modules/tickets (outbox)
  - Done when: Undo at 30 s sends nothing; at 5 min sends a correction
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 118
- **222** (2 SP, tier C) Runners: Q&A + citation correctness, leakage, unsafe refusal + false-refusal
  - Where: backend: eval/
  - Done when: Leakage gate wired into CI
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 184 (M1, Day 5)
  - After your own: 157
- **321** (2 SP, tier B) Engineer availability calendar API (slots, leave)
  - Where: backend: app/modules/tickets
  - Done when: Availability used by assignment
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **665** (2 SP, tier B) High-voltage safety: tag critical procedures in the corpus; Copilot shows the official SOP section + lockout checklist verbatim; refuse when there is no source
  - Where: backend: app/modules/agents (safety) + corpus tags
  - Done when: No paraphrased safety step; refusal when source missing
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 181, 155

### Day 10: Wed 16 Dec (Phase 3), 7 SP
- **322** (2 SP, tier B) Candidate filter + scoring engine
  - Where: backend: app/modules/tickets
  - Done when: Deterministic, unit-tested
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 321
- **394** (1 SP, tier C) [Optional, cut first] MCP Toolbox: read-only tools.yaml, read-only role, safe views (catalogue, fault codes, stock)
  - Where: backend: app/modules/mcp
  - Done when: No execute-SQL tool loaded
  - Why: Agents reach systems only through tools. Tools are allow-listed and audited.
  - How (sub-tasks):
    1. Write the tool schema first.
    2. Build the tool.
    3. Allow it for named graphs only.
    4. Test scope and the Tool Gateway.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 121 (M2, Day 2)
- **622** (2 SP, tier B) Failure capture API: engineer "fix did not work" with required fields (followed the recommendation? what was done, what worked, why it failed)
  - Where: backend: app/modules/feedback
  - Done when: Cannot submit without the required fields
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 620 (M2, Day 9)
  - After your own: 192
- **669** (2 SP, tier B) Language detect + reply in the same language (English, Hindi, Marathi) in Intake and Copilot; store original + English copy
  - Where: backend: app/modules/agents + app/core
  - Done when: Hindi complaint creates an English ticket with the original kept
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 311 (M5, Day 3); needs 183 (M1, Day 5)

### Day 11: Thu 17 Dec (Phase 4), 7 SP
- **527** (2 SP, tier B) LangGraph design: Triage, Intake, Copilot, Finish / Settle - state, nodes, interrupts, parallel fan-out, retries
  - Where: docs/ (design note)
  - Done when: One diagram per graph with node-wise flow and interrupt points
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **634** (1 SP, tier B) Wire fast path into Triage and Copilot: show as a suggestion with stats, never auto-apply
  - Where: backend: app/modules/agents + app/modules/retrieval/fastpath
  - Done when: Card shows fix, success rate and alternatives
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 631 (M1, Day 10); needs 183 (M1, Day 5)
  - After your own: 172
- **692** (2 SP, tier B) Versioned prompt store with variants (A/B) and a loader used by every graph; prompts never live in code
  - Where: backend: prompts/ + app/modules/core
  - Done when: Prompt change needs no deploy; each run records the prompt version
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 690 (M2, Day 1)
  - After your own: 171
- **693** (2 SP, tier B) Data-driven graph wiring: tool allow-lists, routing rules and the state machine loaded from config and spec files
  - Where: backend: app/modules/agents + config/
  - Done when: Changing an allow-list needs no code change
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 690 (M2, Day 1); needs 391 (M2, Day 5)
  - After your own: 170

### Day 12: Fri 18 Dec (Phase 4), 7 SP
- **420** (3 SP, tier C) [Phase 2] Open-source fallbacks: Ollama LLM + embedder, Llama Guard (pgvector already open-source)
  - Where: backend: .github/workflows + infra/
  - Done when: Switch test passes with each primary disabled
  - Why: The team must ship safely and the same way each time.
  - How (sub-tasks):
    1. Write the workflow or document.
    2. Run it once end to end.
    3. Record the result in SSOT.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 166 (M1, Day 6)
- **606** (1 SP, tier B) Release config for the graphs: checkpointer tables migrated, MCP allow-lists and prompts frozen, worker settings checked in the deployed environment
  - Where: backend: app/modules/agents + app/db/migrations
  - Done when: Graph worker runs a full ticket on the deployed environment
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 603 (M5, Day 5)
  - After your own: 178
- **621** (2 SP, tier B) record_recommendation: save which KB entry, which tier and which fix was shown, for every ticket
  - Where: backend: app/modules/feedback
  - Done when: Every work order links to its recommendation
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 620 (M2, Day 9)
  - After your own: 177
- **629** (1 SP, tier B) Triage and Copilot prompts use "already tried, did not work" and propose a refined fix
  - Where: backend: prompts/ + app/modules/agents
  - Done when: Second ticket with a failed first fix gets a different recommendation
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 628 (M1, Day 11); needs 183 (M1, Day 5)
  - After your own: 173

### Day 13: Sat 19 Dec (Phase 4), 7 SP
- **323** (3 SP, tier B) Offers: accept / reject with reason, 30-min timeout, reassign, escalate after 3
  - Where: backend: app/modules/tickets
  - Done when: No ticket left unassigned silently
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 322
- **581** (2 SP, tier B) Graph tests with Fake LLM: Triage, Finish / Settle paths, interrupts and retries
  - Where: backend: tests/graphs
  - Done when: Every graph has a happy path and a failure path test
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 193 (M2, Day 4)
  - After your own: 178
- **666** (2 SP, tier B) Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from a taxonomy; red-team script runs in CI
  - Where: backend: tests/ (safety red-team)
  - Done when: All unsafe prompts refused; false-refusal rate reported
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 157, 665

### Day 14: Sun 20 Dec (Phase 4), 5 SP
- **341** (2 SP, tier B) In-app notifications and alerts only (no email, no SMS); manager "job done" alerts
  - Where: backend: app/modules/notifications
  - Done when: Templates for 6 events
  - Why: People need to see change as it happens.
  - How (sub-tasks):
    1. Write the event.
    2. Push over SSE.
    3. Reconnect and resume on drop.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 117
- **668** (1 SP, tier C) Multilingual eval set (Hindi, Marathi, Hinglish) and checks
  - Where: backend: scripts/seed + fixtures/
  - Done when: Pass rate reported per language
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 669
- **680** (2 SP, tier C) Self-healing simulation: scripted failed fix leads to a lesson, probation, and a different next recommendation
  - Where: backend: tests/ (self-healing simulation)
  - Done when: Scenario passes without manual steps
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 626 (M2, Day 10)
  - After your own: 629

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
- 704 (2 SP) Autonomy tests: poisoned lesson, contradicting lessons, safety-critical lesson, breaker trip and resume
- 587 (1 SP) Bug triage and fixes before Phase 1 demo (own area)

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
