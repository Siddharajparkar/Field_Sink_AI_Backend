# Guide for M5 Deepali

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 47 tasks, 90 SP. All of it is planned by Day 14 (Sun 20 Dec).

## 1. Your scope
You own **data and platform**: the Azure resources, seeds and fixtures, the Intake graph and customer session logic, uploads and images (storage, vision, proof checks), evaluation and the nightly regression gate, the auto-tuner, CI/CD, observability and chaos tests.

## 2. What you own
**Folders:**
- backend: `fixtures/`, `scripts/seed/`, `app/modules/images/`, `app/modules/agents/graphs/intake/`, `eval/`
- `infra/`, `.github/workflows/` (with each repo owner)
- `docs/ENVIRONMENTS.md` in each repo

**Tables:** `svc.product_models`, `svc.fault_codes`, `svc.root_causes`, `svc.parts`, `svc.customers`, `svc.sites`, `svc.customer_contacts`, `svc.assets`, `svc.contracts`, `svc.engineers`, `svc.engineer_skills`, `svc.work_orders_history`, `app.chat_threads`, `app.chat_messages`, `app.uploads`, `app.location_access_log`, `app.eval_runs`

**Contracts:** C7 fixtures

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

## 3. What you get from Phase 0
- Backend repo with the app, the migration with **every table already created**, ports with Fake adapters, the config service skeleton, endpoints answering from fixtures, graph shells, MCP stubs, worker entry, CI green.
- All contracts in `contracts/` and the fixtures in `fixtures/`.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 156 | 155 Corpus: hand over the existing manuals, SOPs and... | M3 Fatema | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 303 | 122 Mock SMS REST API: assets, history, contracts... | M2 Gauri | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 311 | 171 LangGraph state, Postgres checkpointer... | M3 Fatema | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 314 | 141 Tool Gateway module: schema, policy, idempotency... | M2 Gauri | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 106 | 103 Backend CI/CD (no containers): ruff + pytest... | M2 Gauri | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 221 | 178 End-to-end: webhook → job → graph → WO on... | M3 Fatema | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 640 | 182 Copilot vision_extract for error-screen / label... | M1 Siddharaj | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 696 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 723 | 722 RLS roles + per-transaction context in the DB... | M2 Gauri | Day 5 (Fri 11 Dec) | Take the next task and raise a blocker |
| 222b | 158b 30 scripted customer personas with slot truth | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 222b | 158c 30 Copilot record questions generated from seed... | M2 Gauri | Day 3 (Wed 9 Dec) | Take the next task and raise a blocker |
| 302 | 301 Customer login with the registered phone number +... | M3 Fatema | Day 7 (Sun 13 Dec) | Take the next task and raise a blocker |
| 395 | 392 sms-mcp server (FastMCP, stateless Streamable... | M2 Gauri | Day 6 (Sat 12 Dec) | Take the next task and raise a blocker |
| 395 | 393 knowledge-mcp server: search_documents... | M1 Siddharaj | Day 7 (Sun 13 Dec) | Take the next task and raise a blocker |
| 223 | 222 Runners: Q&A + citation correctness, leakage... | M3 Fatema | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 641 | 620 Migration: recommendations... | M2 Gauri | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 715 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 702 | 701 Candidate state: a new case or lesson is not... | M2 Gauri | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 702 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 677 | 676 Acceptance criteria with the manager: measurable... | M1 Siddharaj | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 700 | 625 Entry scoring: success / failure counts, caution... | M1 Siddharaj | Day 11 (Thu 17 Dec) | Take the next task and raise a blocker |
| 700 | 694 Policy rules as data (rule format + evaluator)... | M2 Gauri | Day 7 (Sun 13 Dec) | Take the next task and raise a blocker |
| 714 | 712 Sync engine: connectivity detection, exponential... | M4 Priyanshu | Day 7 (Sun 13 Dec) | Take the next task and raise a blocker |
| 714 | 713 Storage resilience: request persistent storage... | M4 Priyanshu | Day 6 (Sat 12 Dec) | Take the next task and raise a blocker |
| 583 | 566 Continuous-ingestion tests: same case twice... | M4 Priyanshu | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 583 | 582 Frontend tests: component tests + Playwright... | M4 Priyanshu | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 671 | 632 Staleness: cases store source document versions... | M1 Siddharaj | Day 12 (Fri 18 Dec) | Take the next task and raise a blocker |
| 671 | 656 Retention job (12 months) and erasure on request... | M2 Gauri | Day 11 (Thu 17 Dec) | Take the next task and raise a blocker |
| 671 | 627 Weekly transparency report (read-only, no action... | M2 Gauri | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 678 | 633 Shadow mode: run full RAG in the background for... | M1 Siddharaj | Day 12 (Fri 18 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 101 Provision Azure resource group (India regions)... | M1 Siddharaj | 165 | Day 1 (Mon 7 Dec) |
| 101 Provision Azure resource group (India regions)... | M2 Gauri | 103 | Day 1 (Mon 7 Dec) |
| 101 Provision Azure resource group (India regions)... | M4 Priyanshu | 104 | Day 1 (Mon 7 Dec) (they use fixtures first) |
| 101 Provision Azure resource group (India regions)... | M1 Siddharaj | 600 | Day 1 (Mon 7 Dec) |
| 151 Product catalogue: 5 models, ~50 fault codes... | M3 Fatema | 155 | Day 1 (Mon 7 Dec) |
| 151 Product catalogue: 5 models, ~50 fault codes... | M2 Gauri | 121 | Day 1 (Mon 7 Dec) |
| 152 Installed base: 30 sites, 120 assets, contracts +... | M2 Gauri | 121 | Day 1 (Mon 7 Dec) |
| 154 300 historical work orders generated from the... | M1 Siddharaj | 164 | Day 2 (Tue 8 Dec) |
| 154 300 historical work orders generated from the... | M1 Siddharaj | 546 | Day 2 (Tue 8 Dec) |
| 156 60 labelled tickets with ground truth (+ ~10... | M1 Siddharaj | 182 | Day 2 (Tue 8 Dec) |
| 153 Engineers (~15) with skills/certifications + demo... | M3 Fatema | 176 | Day 3 (Wed 9 Dec) |
| 303 svc.customer_contacts seed + customer-scoped read... | M3 Fatema | 301 | Day 3 (Wed 9 Dec) |
| 311 Customer Intake graph: route_intent... | M2 Gauri | 331 | Day 3 (Wed 9 Dec) |
| 311 Customer Intake graph: route_intent... | M3 Fatema | 669 | Day 3 (Wed 9 Dec) |
| 401 Upload API & service: POST /uploads, magic-byte... | M4 Priyanshu | 402 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 401 Upload API & service: POST /uploads, magic-byte... | M2 Gauri | 662 | Day 4 (Thu 10 Dec) |
| 611 Design image memory + proof of work: storage... | M2 Gauri | 620 | Day 4 (Thu 10 Dec) |
| 614 Design privacy: data map (photos, location... | M2 Gauri | 655 | Day 4 (Thu 10 Dec) |
| 106 OpenTelemetry → App Insights; dashboards for... | M2 Gauri | 670 | Day 5 (Fri 11 Dec) |
| 603 Release checklist, rollback steps and smoke tests... | M2 Gauri | 604 | Day 5 (Fri 11 Dec) |
| 603 Release checklist, rollback steps and smoke tests... | M3 Fatema | 606 | Day 5 (Fri 11 Dec) |
| 603 Release checklist, rollback steps and smoke tests... | M4 Priyanshu | 605 | Day 5 (Fri 11 Dec) (they use fixtures first) |
| 221 Eval harness: replay 60 tickets (40 dev / 20... | M4 Priyanshu | 215 | Day 6 (Sat 12 Dec) (they use fixtures first) |
| 223 Tuning loop with agent owners; freeze prompts... | M4 Priyanshu | 232 | Day 10 (Wed 16 Dec) |
| 641 Private Blob storage by ticket, SHA-256 +... | M1 Siddharaj | 643 | Day 10 (Wed 16 Dec) |
| 641 Private Blob storage by ticket, SHA-256 +... | M4 Priyanshu | 645 | Day 10 (Wed 16 Dec) (they use fixtures first) |
| 641 Private Blob storage by ticket, SHA-256 +... | M2 Gauri | 646 | Day 10 (Wed 16 Dec) |
| 641 Private Blob storage by ticket, SHA-256 +... | M2 Gauri | 656 | Day 10 (Wed 16 Dec) |
| 642 Reuse and anomaly detection: same photo on... | M4 Priyanshu | 683 | Day 10 (Wed 16 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 7 Dec (Phase 1), 7 SP
- **101** (3 SP, tier A) Provision Azure resource group (India regions): PostgreSQL Flexible Server 16 with pgvector allowed, Blob, Key Vault, Microsoft Foundry project (LLM + embedding...
  - Where: backend: app/modules/images
  - Done when: All resources live in one RG in an India region; Search index fieldserve-kb-dev exists; team can connect
  - Why: Nothing runs without the cloud resources. Everyone shares them.
  - How (sub-tasks):
    1. Create the resource group.
    2. Create PostgreSQL 16 and allow the `vector` extension.
    3. Create Blob, Key Vault, Foundry project, Content Safety, App Insights, and the one app server.
    4. Write every name in SSOT section 8.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **151** (2 SP, tier A) Product catalogue: 5 models, ~50 fault codes, root-cause catalogue with fixes, parts BOM
  - Where: backend: scripts/seed + fixtures/
  - Done when: Catalogue JSON reviewed by M2/M3
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **152** (2 SP, tier A) Installed base: 30 sites, 120 assets, contracts + response times, 3 depots, stock
  - Where: backend: scripts/seed + fixtures/
  - Done when: Counts match brief; seeded RNG
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 151

### Day 2: Tue 8 Dec (Phase 1), 7 SP
- **154** (2 SP, tier A) 300 historical work orders generated from the root-cause catalogue
  - Where: backend: scripts/seed + fixtures/
  - Done when: Each WO has fault code, cause, parts, hours
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 152
- **156** (3 SP, tier A) 60 labelled tickets with ground truth (+ ~10 error-screen photos, 8 above threshold)
  - Where: backend: scripts/seed + fixtures/
  - Done when: No ticket text copied from historical WOs
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 155 (M3, Day 4)
  - After your own: 154
- **530** (2 SP, tier A) Deployment design: environments, identity, Key Vault via managed identity, single-server hosting, CI/CD per repo (hosting target left open)
  - Where: docs/ (design note)
  - Done when: Deployment diagram + environment matrix reviewed
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 3: Wed 9 Dec (Phase 1), 7 SP
- **153** (1 SP, tier A) Engineers (~15) with skills/certifications + demo users for all roles
  - Where: backend: scripts/seed + fixtures/
  - Done when: At least 2 uncertified engineers for the demo
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 151
- **303** (2 SP, tier A) svc.customer_contacts seed + customer-scoped read APIs (own assets / tickets only)
  - Where: backend: scripts/seed + fixtures/
  - Done when: Another customer's asset id → 404
  - Why: Every module needs the same data to build and test.
  - How (sub-tasks):
    1. Write the migration or seed program in Python.
    2. Make it safe to run twice.
    3. Check counts with a test.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 122 (M2, Day 2)
- **311** (3 SP, tier A) Customer Intake graph: route_intent, identify_asset, dynamic slot filling with interrupts
  - Where: backend: app/modules/agents
  - Done when: All mandatory slots filled before a ticket is created
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 171 (M3, Day 1)
  - After your own: 303
- **602** (1 SP, tier A) Environment and secrets matrix per repo (Key Vault references, .env.example, who can read what)
  - Where: docs/ENVIRONMENTS.md in each repo
  - Done when: No secret in any repo; each repo has .env.example
  - Why: The team must ship safely and the same way each time.
  - How (sub-tasks):
    1. Write the workflow or document.
    2. Run it once end to end.
    3. Record the result in SSOT.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 530

### Day 4: Thu 10 Dec (Phase 2), 7 SP
- **304** (1 SP, tier A) svc.site_contacts + contact choice for the review request in Intake
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Only the chosen contact gets the review request alert
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 303
- **314** (2 SP, tier A) classify_severity (rules first, model explains) + confirm_summary + create_ticket via gateway
  - Where: backend: app/modules/agents
  - Done when: Ticket appears in mock SMS and triage starts
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 141 (M2, Day 3)
  - After your own: 311
- **401** (2 SP, tier C) Upload API & service: POST /uploads, magic-byte sniff, HEIC → JPEG, re-encode, strip EXIF, Blob + attachments table, SAS read
  - Where: backend: app/modules/images
  - Done when: Phone HEIC and laptop PNG both stored as clean JPEG
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **611** (1 SP, tier B) Design image memory + proof of work: storage, hashes, camera-only capture, QR check, geofence flag, lead-only location
  - Where: docs/ (one-page note in the repo)
  - Done when: One page + sequence diagram; privacy points listed
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **614** (1 SP, tier B) Design privacy: data map (photos, location, contacts), consent, purpose, retention, erasure (DPDP Act)
  - Where: docs/ (one-page note in the repo)
  - Done when: Data map + consent wording ready for legal review
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 5: Fri 11 Dec (Phase 2), 7 SP
- **106** (2 SP, tier C) OpenTelemetry → App Insights; dashboards for latency, errors, tokens; 5xx alert
  - Where: backend: app/core (telemetry) + Azure portal
  - Done when: One trace_id visible across api, worker, mock-sms
  - Why: You cannot debug a shared system without logs.
  - How (sub-tasks):
    1. Add OpenTelemetry to App Insights.
    2. Build dashboards for latency, errors, tokens.
    3. Add a 5xx alert.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 103 (M2, Day 4)
- **529** (2 SP, tier B) Evaluation design: metrics, labelled-ticket schema, acceptance thresholds, test matrix
  - Where: docs/ (design note)
  - Done when: Thresholds agreed; test matrix covers each graph and the RAG pipeline
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **603** (1 SP, tier B) Release checklist, rollback steps and smoke tests for all three repos
  - Where: docs/ (one-page note in the repo)
  - Done when: Checklist used for the Phase 1 release
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 530
- **667** (2 SP, tier B) Held-out evaluation: 20 tickets and 20 questions written by real engineers (human input) + automatic paraphrase, typo and Hinglish variants made by a different generator
  - Where: backend: eval/
  - Done when: Held-out set never used for tuning; scores reported separately
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 529

### Day 6: Sat 12 Dec (Phase 2), 7 SP
- **221** (3 SP, tier C) Eval harness: replay 60 tickets (40 dev / 20 hold-out) → diagnosis acc, hours MAE, routing, autonomy (spec/metrics.md), cost
  - Where: backend: eval/
  - Done when: Report shows dev and hold-out side by side; hold-out run once by M5
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 178 (M3, Day 5)
  - After your own: 156
- **640** (2 SP, tier B) Vision confidence + fault-code check against the catalogue; low confidence triggers an automatic "please confirm the code" prompt
  - Where: backend: app/modules/images
  - Done when: Code not in catalogue is never used silently
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 182 (M1, Day 5)
  - After your own: 611
- **696** (1 SP, tier C) No-hardcode checks in CI: flag business numbers and strings in policy modules, config coverage test, defaults must have bounds
  - Where: backend: app/modules/core (config) + config/registry
  - Done when: CI fails when a business value is hard-coded; the production profile refuses to start if any mock adapter (service system) is selected
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 690 (M2, Day 1)
- **723** (1 SP, tier B) RLS leakage tests: customer sees only own rows, agent role cannot read other customers, kb ACL respected
  - Where: backend: tests/rls
  - Done when: Tests run in CI and pass
  - Why: Prove that data cannot leak between users.
  - How (sub-tasks):
    1. Write tests: customer A cannot read customer B, wrong role sees zero rows, missing context sees zero rows.
    2. Run in CI.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 722 (M2, Day 5)

### Day 7: Sun 13 Dec (Phase 3), 7 SP
- **105** (3 SP, tier C) [Phase 2] Infrastructure-as-code for the resources and a deployment guide for the app server (target-neutral, no containers)
  - Where: backend: .github/workflows + infra/
  - Done when: Fresh RG can be recreated from Bicep in one command
  - Why: The team must ship safely and the same way each time.
  - How (sub-tasks):
    1. Write the workflow or document.
    2. Run it once end to end.
    3. Record the result in SSOT.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 101
- **158** (1 SP, tier C) Data generation note (method, seeds, validation checks)
  - Where: docs/ (one-page note in the repo)
  - Done when: Note in /docs
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **222b** (2 SP, tier C) Runners: simulated customer, record-answer exact match, chat → ticket timer
  - Where: backend: eval/
  - Done when: Runs from CLI; scores reproducible
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the set or the test.
    2. Use the shared fixtures.
    3. Check results against the agreed targets.
    4. Publish them in the repo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 158b (M2, Day 1); needs 158c (M2, Day 3)
- **312** (1 SP, tier B) [Phase 2] Language mirroring (store original + English copy)
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Hindi/Marathi input → correct English ticket
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 311

### Day 8: Mon 14 Dec (Phase 3), 7 SP
- **302** (2 SP, tier C) Session resume: latest chat thread + open-ticket summary on login
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Returning customer sees open tickets first
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 301 (M3, Day 7)
  - After your own: 311
- **313** (2 SP, tier B) [Phase 2] Duplicate check (same asset, open, same fault; semantic match = stretch) → remind_existing
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Repeat complaint becomes a reminder, not a ticket
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 311
- **381** (3 SP, tier B) Semantic duplicate detection + customer FAQ answers from public docs only
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Dedupe precision ≥ 0.9; no internal doc ever cited
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 9: Tue 15 Dec (Phase 3), 7 SP
- **107** (2 SP, tier C) Server hardening: HTTPS + reverse proxy, open ports, auto-restart of API and worker, CORS allow-list, rate limits, final URL
  - Where: backend: .github/workflows + infra/
  - Done when: URLs listed in README; scale rules verified
  - Why: The team must ship safely and the same way each time.
  - How (sub-tasks):
    1. Write the workflow or document.
    2. Run it once end to end.
    3. Record the result in SSOT.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **233** (1 SP, tier B) README, runbook, deployed URLs, credentials handover
  - Where: docs/ (one-page note in the repo)
  - Done when: New member can run locally in 15 min
  - Why: The team must ship safely and the same way each time.
  - How (sub-tasks):
    1. Write the workflow or document.
    2. Run it once end to end.
    3. Record the result in SSOT.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **371** (3 SP, tier C) Network lock-down: PostgreSQL, Blob and Key Vault reachable only from the app server; private endpoints where the plan allows
  - Where: backend: app/modules/images
  - Done when: No public data-plane endpoints
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **395** (1 SP, tier C) MCP contract tests (pytest over HTTP) + MCP Inspector checklist + scope tests
  - Where: backend: app/modules/mcp
  - Done when: Runs in CI on every PR
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 392 (M2, Day 6); needs 393 (M1, Day 7)

### Day 10: Wed 16 Dec (Phase 3), 7 SP
- **223** (2 SP, tier C) Tuning loop with agent owners; freeze prompts; final run
  - Where: backend: eval/ + prompts/
  - Done when: Targets met or gaps explained
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 222 (M3, Day 9)
  - After your own: 221
- **641** (2 SP, tier B) Private Blob storage by ticket, SHA-256 + perceptual hash, short-lived links
  - Where: backend: app/modules/images
  - Done when: No permanent public URL; hash saved with every photo
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 620 (M2, Day 9)
  - After your own: 401
- **642** (2 SP, tier B) Reuse and anomaly detection: same photo on another ticket, capture far from the site (geofence), time mismatch; flags go to the exception queue
  - Where: backend: app/modules/images
  - Done when: Reused photo flagged automatically
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 641
- **715** (1 SP, tier C) Late-synced photos: use claimed and server time together, lower trust automatically instead of raising a queue item
  - Where: backend: app/modules/images
  - Done when: Late photo is accepted with lower trust
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 711 (M2, Day 8)
  - After your own: 642

### Day 11: Thu 17 Dec (Phase 4), 7 SP
- **224** (2 SP, tier C) Evaluation report (metrics, failure analysis, cost per ticket)
  - Where: backend: eval/ (report) + docs/
  - Done when: Report in /docs and linked from README
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 223
- **351** (2 SP, tier C) P2 eval: assignment rule tests, login security tests, chatbot regression set
  - Where: backend: app/modules/auth
  - Done when: Report appended to eval doc
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **702** (3 SP, tier C) Regression gate (nightly): replay the evaluation and replay sets with candidates on and off; promote from probation or demote automatically
  - Where: backend: app/modules/tickets
  - Done when: Candidate that lowers any score is demoted by itself
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 701 (M2, Day 10); needs 690 (M2, Day 1)
  - After your own: 667

### Day 12: Fri 18 Dec (Phase 4), 6 SP
- **677** (2 SP, tier C) Acceptance report: one command computes every agreed target from the eval harness
  - Where: backend: tests/ + eval/
  - Done when: Report shows pass / fail per target
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 676 (M1, Day 10)
  - After your own: 224
- **700** (2 SP, tier B) Automatic gates for learning (no human): evidence gate, safety classifier (safety-critical lessons are stored as advisory notes next to the official SOP and never change...
  - Where: backend: app/modules/feedback (gates)
  - Done when: Safety-critical lesson never alters an SOP step; contradictions resolve without a person
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 625 (M1, Day 11); needs 694 (M2, Day 7)
- **714** (2 SP, tier C) Chaos tests: network flapping, app killed mid-upload, duplicate sends, clock skew, superseded ticket
  - Where: backend: app/modules/tickets
  - Done when: No lost, duplicated or corrupted item in 50 runs
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 712 (M4, Day 7); needs 713 (M4, Day 6)

### Day 13: Sat 19 Dec (Phase 4), 7 SP
- **583** (2 SP, tier B) End-to-end scenario tests across all three repos: chat to ticket, triage, engineer visit, finish, settle, new case learned
  - Where: backend: app/modules/agents
  - Done when: Three demo scenarios pass without manual steps
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 566 (M4, Day 10); needs 582 (M4, Day 8)
- **671** (3 SP, tier C) Nightly automation: eval run, stale-case revalidation, retention, audit digest, cost report, synthetic end-to-end canary ticket
  - Where: backend: app/modules/tool_gateway
  - Done when: A failing canary raises an alert
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 632 (M1, Day 12); needs 656 (M2, Day 11); needs 627 (M2, Day 10)
- **678** (2 SP, tier C) Dashboards for the new features: fast-path hits and shadow disagreement, duplicate rate, lessons by status, repeat-fault rate, reuse flags, cost
  - Where: backend: app/modules/auth
  - Done when: Every metric on one dashboard
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 633 (M1, Day 12)
  - After your own: 106

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M3 Fatema | they need 151, they need 153, they need 303, they need 311, they need 603, you need 155 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 101, they need 106, they need 151, they need 152, they need 311, they need 401 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 101, they need 221, they need 223, they need 401, they need 603, they need 641 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 101, they need 154, they need 156, they need 641, you need 182, you need 393 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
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
- 644 (3 SP) [Stretch, cut first] Visual image embedding (Azure AI Vision) alongside the caption for true visual similarity
- 589 (1 SP) Bug triage and fixes before Phase 1 demo (own area)
- 695 (3 SP) Auto-tuner (nightly): tunes bounded parameters (duplicate threshold, fast-path gate, probation length, top-k)...

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
