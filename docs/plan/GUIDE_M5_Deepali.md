# Guide for M5 Deepali

> Synced with `dev.md` (same folder): the task tables there are copied from this guide. If they differ, tell M1 the same day. Differences between this guide and what Phase 0 built are in `dev.md` section 12.

**Deadline:** Sun 6 Dec 2026. **Start:** Mon 30 Nov, 09:30, after Phase 0 (tag `phase0-v1`).
**Your work:** 50 tasks, 97 SP. **49 SP** are planned by 6 Dec. The rest follows by date (section 5).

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

> Foundation note: `.github/` is foundation (M1). New workflow files (deploy, nightly evaluation) are fine but need M1's approval. Fixture growth is yours: counts in the contract test are minimums.

## 3. What you get from Phase 0
- Backend repo (tag `phase0-v1`): FastAPI app with **all 59 contract operations answering from fixtures** under `/api/v1`, roles taken from the contract file, dev login, and **phone or email login with a one-time code**.
- The migration with **every table already created** (58 tables, schemas `svc`, `app`, `kb`), the config service (typed, versioned, audited, reloads within 60 s), the OTP service (random code, only a hash stored, 6 digits), the startup guard, ports with Fake adapters (plus Azure Blob, OpenAI chat and embedding adapters, tested only with stubs), graph shells, MCP stubs at `/mcp/<name>/mcp`, the worker, CI and 252 tests.
- All contracts in `contracts/`, `spec/`, `config/` and the fixtures in `fixtures/`. **The 12 ticket states and the sms-mcp tool names are a DRAFT** until M1 signs them off.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start. Your exact starting points are in `dev.md` (same folder), section for your name.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 156 | 155 Corpus: hand over the existing manuals, SOPs and... | M3 Fatema | Day 3 (Wed 2 Dec) | Build against the contract and fixtures until it is ready |
| 303 | 122 Mock SMS REST API: assets, history, contracts... | M2 Gauri | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 311 | 171 LangGraph state, Postgres checkpointer... | M3 Fatema | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 314 | 141 Tool Gateway module: schema, policy, idempotency... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 314 | 392a sms-mcp tool schemas + stub server with fixtures... | M2 Gauri | Day 1 (Mon 30 Nov) | Take the next task and raise a blocker |
| 640 | 182 Copilot vision_extract for error-screen / label... | M1 Siddharaj | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 696 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 106 | 103 Backend CI/CD: ruff + pytest → build → push ACR... | M2 Gauri | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 221 | 178 End-to-end: webhook → job → graph → WO on... | M3 Fatema | Day 4 (Thu 3 Dec) | Take the next task and raise a blocker |
| 302 | 301 Customer sign-up + phone or email OTP login (allow-listed... | M3 Fatema | Day 6 (Sat 5 Dec) | Take the next task and raise a blocker |
| 395 | 392 sms-mcp server (FastMCP, stateless Streamable... | M2 Gauri | Day 6 (Sat 5 Dec) | Take the next task and raise a blocker |
| 395 | 393 knowledge-mcp server: search_documents... | M1 Siddharaj | Day 6 (Sat 5 Dec) | Take the next task and raise a blocker |
| 641 | 620 Migration: recommendations... | M2 Gauri | Day 8 (Mon 7 Dec) | Take the next task and raise a blocker |
| 715 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 9 (Tue 8 Dec) | Take the next task and raise a blocker |
| 714 | 712 Sync engine: connectivity detection, exponential... | M4 Priyanshu | Day 7 (Sun 6 Dec) | Take the next task and raise a blocker |
| 714 | 713 Storage resilience: request persistent storage... | M4 Priyanshu | Day 5 (Fri 4 Dec) | Take the next task and raise a blocker |
| 678 | 633 Shadow mode: run full RAG in the background for... | M1 Siddharaj | Day 11 (Thu 10 Dec) | Take the next task and raise a blocker |
| 222b | 158b 30 scripted customer personas with slot truth | M2 Gauri | Day 12 (Fri 11 Dec) | Take the next task and raise a blocker |
| 222b | 158c 30 Copilot record questions generated from seed... | M2 Gauri | Day 12 (Fri 11 Dec) | Take the next task and raise a blocker |
| 223 | 222 Runners: Q&A + citation correctness, leakage... | M3 Fatema | Day 13 (Sat 12 Dec) | Take the next task and raise a blocker |
| 644 | 643 Index gate-passed image cases (caption + text... | M1 Siddharaj | Day 13 (Sat 12 Dec) | Take the next task and raise a blocker |
| 583 | 566 Continuous-ingestion tests: same case twice... | M1 Siddharaj | Day 14 (Sun 13 Dec) | Take the next task and raise a blocker |
| 583 | 582 Frontend tests: component tests + Playwright... | M4 Priyanshu | Day 6 (Sat 5 Dec) | Take the next task and raise a blocker |
| 677 | 676 Acceptance criteria with the manager: measurable... | M1 Siddharaj | Day 2 (Tue 1 Dec) | Take the next task and raise a blocker |
| 702 | 701 Candidate state: a new case or lesson is not... | M2 Gauri | Day 14 (Sun 13 Dec) | Take the next task and raise a blocker |
| 702 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 671 | 632 Staleness: cases store source document versions... | M1 Siddharaj | Day 11 (Thu 10 Dec) | Take the next task and raise a blocker |
| 671 | 656 Retention job (12 months) and erasure on request... | M2 Gauri | Day 10 (Wed 9 Dec) | Take the next task and raise a blocker |
| 671 | 627 Weekly transparency report (read-only, no action... | M2 Gauri | Day 14 (Sun 13 Dec) | Take the next task and raise a blocker |
| 695 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 3 (Wed 2 Dec) | Take the next task and raise a blocker |
| 695 | 635 Calibrate duplicate threshold on auto-generated... | M1 Siddharaj | Day 15 (Mon 14 Dec) | Take the next task and raise a blocker |
| 695 | 633 Shadow mode: run full RAG in the background for... | M1 Siddharaj | Day 11 (Thu 10 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 101 Provision Azure RG (India regions): PG Flex 16... | M1 Siddharaj | 165 | Day 1 (Mon 30 Nov) |
| 101 Provision Azure RG (India regions): PG Flex 16... | M2 Gauri | 103 | Day 1 (Mon 30 Nov) |
| 101 Provision Azure RG (India regions): PG Flex 16... | M4 Priyanshu | 104 | Day 1 (Mon 30 Nov) (they use fixtures first) |
| 101 Provision Azure RG (India regions): PG Flex 16... | M1 Siddharaj | 600 | Day 1 (Mon 30 Nov) |
| 151 Product catalogue: 5 models, ~50 fault codes... | M3 Fatema | 155 | Day 1 (Mon 30 Nov) |
| 151 Product catalogue: 5 models, ~50 fault codes... | M2 Gauri | 121 | Day 1 (Mon 30 Nov) |
| 152 Installed base: 30 sites, 120 assets, contracts +... | M2 Gauri | 121 | Day 1 (Mon 30 Nov) |
| 154 300 historical work orders generated from the... | M1 Siddharaj | 164 | Day 2 (Tue 1 Dec) |
| 154 300 historical work orders generated from the... | M1 Siddharaj | 546 | Day 2 (Tue 1 Dec) |
| 156 60 labelled tickets with ground truth (+ ~10... | M1 Siddharaj | 182 | Day 2 (Tue 1 Dec) |
| 153 Engineers (~15) with skills/certifications + demo... | M3 Fatema | 176 | Day 3 (Wed 2 Dec) |
| 303 svc.customer_contacts seed + customer-scoped read... | M3 Fatema | 301 | Day 3 (Wed 2 Dec) |
| 311 Customer Intake graph: route_intent... | M2 Gauri | 331 | Day 3 (Wed 2 Dec) |
| 311 Customer Intake graph: route_intent... | M3 Fatema | 669 | Day 3 (Wed 2 Dec) |
| 611 Design image memory + proof of work: storage... | M2 Gauri | 620 | Day 4 (Thu 3 Dec) |
| 603 Release checklist, rollback steps and smoke tests... | M2 Gauri | 604 | Day 5 (Fri 4 Dec) |
| 603 Release checklist, rollback steps and smoke tests... | M3 Fatema | 606 | Day 5 (Fri 4 Dec) |
| 603 Release checklist, rollback steps and smoke tests... | M4 Priyanshu | 605 | Day 5 (Fri 4 Dec) (they use fixtures first) |
| 614 Design privacy: data map (photos, location... | M2 Gauri | 655 | Day 5 (Fri 4 Dec) |
| 106 OpenTelemetry → App Insights; dashboards for... | M2 Gauri | 670 | Day 7 (Sun 6 Dec) |
| 221 Eval harness: replay 60 tickets (40 dev / 20... | M4 Priyanshu | 215 | Day 7 (Sun 6 Dec) (they use fixtures first) |
| 401 Upload API & service: POST /uploads, magic-byte... | M4 Priyanshu | 402 | Day 7 (Sun 6 Dec) (they use fixtures first) |
| 401 Upload API & service: POST /uploads, magic-byte... | M2 Gauri | 662 | Day 7 (Sun 6 Dec) |
| 641 Private Blob storage by ticket, SHA-256 +... | M1 Siddharaj | 643 | Day 9 (Tue 8 Dec) |
| 641 Private Blob storage by ticket, SHA-256 +... | M4 Priyanshu | 645 | Day 9 (Tue 8 Dec) (they use fixtures first) |
| 641 Private Blob storage by ticket, SHA-256 +... | M2 Gauri | 646 | Day 9 (Tue 8 Dec) |
| 641 Private Blob storage by ticket, SHA-256 +... | M2 Gauri | 656 | Day 9 (Tue 8 Dec) |
| 642 Reuse and anomaly detection: same photo on... | M4 Priyanshu | 683 | Day 9 (Tue 8 Dec) |
| 223 Tuning loop with agent owners; freeze prompts... | M4 Priyanshu | 232 | Day 14 (Sun 13 Dec) |
| 583 End-to-end scenario tests across all three repos... | M1 Siddharaj | 585 | Day 15 (Mon 14 Dec) |
| 583 End-to-end scenario tests across all three repos... | M2 Gauri | 586 | Day 15 (Mon 14 Dec) |
| 583 End-to-end scenario tests across all three repos... | M3 Fatema | 587 | Day 15 (Mon 14 Dec) |
| 583 End-to-end scenario tests across all three repos... | M4 Priyanshu | 588 | Day 15 (Mon 14 Dec) (they use fixtures first) |
| 702 Regression gate (nightly): replay the evaluation... | M1 Siddharaj | 703 | Day 15 (Mon 14 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 30 Nov (Phase 1), 7 SP
- **101** (3 SP, tier A) Provision Azure RG (India regions): PG Flex 16, Azure AI Search (KB index), Blob, Key Vault, ACR, Container Apps env, App Insights, Content Safety, SWA
  - Where: backend: app/modules/images
  - Done when: All resources live in one RG in an India region; Search index fieldserve-kb-dev exists; team can connect
  - Phase 0 built: put the resource names (never secrets) in `team/SSOT.md` section 8 and `docs/ENVIRONMENTS.md`. The names of the environment variables the backend reads are in `.env.example`. Backend tests need no Azure resource.
- **151** (2 SP, tier A) Product catalogue: 5 models, ~50 fault codes, root-cause catalogue with fixes, parts BOM
  - Where: backend: scripts/seed + fixtures/
  - Done when: Catalogue JSON reviewed by M2/M3
  - Phase 0 built: the fixtures hold the Part 6.3 starter set (2 models, 10 fault codes, 3 customers, 6 assets). Grow it; the contract test treats those counts as minimums. A new fixture file also needs a line in `tests/contract/test_contract_files.py` (file to schema) so it is validated against C1.
- **152** (2 SP, tier A) Installed base: 30 sites, 120 assets, contracts + response times, 3 depots, stock
  - Where: backend: scripts/seed + fixtures/
  - Done when: Counts match brief; seeded RNG
  - After your own: 151
  - Phase 0 built: same fixtures rule as task 151; `svc.depots`, `svc.stock`, `svc.contracts` tables exist but are empty.

### Day 2: Tue 1 Dec (Phase 1), 7 SP
- **154** (2 SP, tier A) 300 historical work orders generated from the root-cause catalogue
  - Where: backend: scripts/seed + fixtures/
  - Done when: Each WO has fault code, cause, parts, hours
  - After your own: 152
  - Phase 0 built: table `svc.work_orders_history` exists (migration 0001); `fixtures/` has no history file yet.
- **156** (3 SP, tier A) 60 labelled tickets with ground truth (+ ~10 error-screen photos, 8 above threshold)
  - Where: backend: scripts/seed + fixtures/
  - Done when: No ticket text copied from historical WOs
  - Depends: use fixtures until 155 (M3, Day 3)
  - After your own: 154
  - Phase 0 built: `eval/` is empty; labelled tickets are yours.
- **530** (2 SP, tier A) Azure deployment design: environments, identity, Key Vault references, networking, CI/CD per repo
  - Where: docs/ (design note)
  - Done when: Deployment diagram + environment matrix reviewed

### Day 3: Wed 2 Dec (Phase 2), 7 SP
- **003** (1 SP, tier A) Azure Communication Services email domain set-up
  - Where: Azure portal (no code). Record domain in SSOT section 8
  - Done when: OTP email arrives from our domain
  - After your own: 101
  - Phase 0 built: the OTP-delivery port, its Fake and an empty `azure.py` exist; an email adapter is one file under `app/providers/otp_delivery/` (the ACS SDK needs M1's approval).
- **153** (1 SP, tier A) Engineers (~15) with skills/certifications + demo users for all roles
  - Where: backend: scripts/seed + fixtures/
  - Done when: At least 2 uncertified engineers for the demo
  - After your own: 151
  - Phase 0 built: `fixtures/users.json` and `fixtures/roles.json` hold the four dev users and roles (placeholders). Real contacts never go in the repo (`example.invalid` and `PLACEHOLDER-*` only).
- **303** (2 SP, tier A) svc.customer_contacts seed + customer-scoped read APIs (own assets / tickets only)
  - Where: backend: scripts/seed + fixtures/
  - Done when: Another customer's asset id → 404
  - Depends: needs 122 (M2, Day 2)
  - Phase 0 built: `svc.customer_contacts` exists and `fixtures/contacts.json` holds placeholders. Customer-scoped read APIs are not in the API contract: add them with a contract PR first.
- **311** (3 SP, tier A) Customer Intake graph: route_intent, identify_asset, dynamic slot filling with interrupts
  - Where: backend: app/modules/agents
  - Done when: All mandatory slots filled before a ticket is created
  - Depends: needs 171 (M3, Day 1)
  - After your own: 303
  - Phase 0 built: the intake graph shell is `app/modules/agents/graphs/intake/graph.py` (same `build(llm, checkpointer)` as every graph); `tests/graphs` runs it with `FakeLLM`.

### Day 4: Thu 3 Dec (Phase 2), 7 SP
- **304** (1 SP, tier A) svc.site_contacts + sign-off contact choice in Intake; happy_otps.recipient_contact_id
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Only the chosen contact receives the OTP
  - After your own: 303
  - Phase 0 built: `svc.site_contacts` does not exist in migration 0001: add it in a new migration at the end of the chain (M1 reviews). Sign-off codes already use `app.otp_challenges` and the OTP service; there is no `happy_otps` table.
- **314** (2 SP, tier A) classify_severity (rules first, model explains) + confirm_summary + create_ticket via gateway
  - Where: backend: app/modules/agents
  - Done when: Ticket appears in mock SMS and triage starts
  - Depends: needs 141 (M2, Day 3); needs 392a (M2, Day 1)
  - After your own: 311
  - Phase 0 built: the `ServiceSystem` port creates tickets in memory (`FakeServiceSystem.create_ticket`); the sms-mcp stub has `create_ticket`.
- **529** (2 SP, tier B) Evaluation design: metrics, labelled-ticket schema, acceptance thresholds, test matrix
  - Where: docs/ (design note)
  - Done when: Thresholds agreed; test matrix covers each graph and the RAG pipeline
- **602** (1 SP, tier A) Environment and secrets matrix per repo (Key Vault references, .env.example, who can read what)
  - Where: docs/ENVIRONMENTS.md in each repo
  - Done when: No secret in any repo; each repo has .env.example
  - After your own: 530
- **611** (1 SP, tier B) Design image memory + proof of work: storage, hashes, camera-only capture, QR check, geofence flag, lead-only location
  - Where: docs/ (one-page note in the repo)
  - Done when: One page + sequence diagram; privacy points listed

### Day 5: Fri 4 Dec (Phase 3), 7 SP
- **312** (1 SP, tier B) [Phase 2] Language mirroring (store original + English copy)
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Hindi/Marathi input → correct English ticket
  - After your own: 311
- **603** (1 SP, tier B) Release checklist, rollback steps and smoke tests for all three repos
  - Where: docs/ (one-page note in the repo)
  - Done when: Checklist used for the Phase 1 release
  - After your own: 530
  - Phase 0 built: CI runs `ruff`, `pytest` and the contract-version check; the release checklist is yours.
- **614** (1 SP, tier B) Design privacy: data map (photos, location, contacts), consent, purpose, retention, erasure (DPDP Act)
  - Where: docs/ (one-page note in the repo)
  - Done when: Data map + consent wording ready for legal review
- **640** (2 SP, tier B) Vision confidence + fault-code check against the catalogue; low confidence triggers an automatic "please confirm the code" prompt
  - Where: backend: app/modules/images
  - Done when: Code not in catalogue is never used silently
  - Depends: needs 182 (M1, Day 4)
  - After your own: 611
- **667** (2 SP, tier B) Held-out evaluation: 20 tickets and 20 questions written by real engineers (human input) + automatic paraphrase, typo and Hinglish variants made by a different generator
  - Where: backend: eval/
  - Done when: Held-out set never used for tuning; scores reported separately
  - After your own: 529

### Day 6: Sat 5 Dec (Phase 3), 7 SP
- **233** (1 SP, tier B) README, runbook, deployed URLs, credentials handover
  - Where: docs/ (one-page note in the repo)
  - Done when: New member can run locally in 15 min
  - Phase 0 built: the root `README.md` and `docs/plan/dev.md` already hold the run steps; extend them with the deployed URLs.
- **313** (2 SP, tier B) [Phase 2] Duplicate check (same asset, open, same fault; semantic match = stretch) → remind_existing
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Repeat complaint becomes a reminder, not a ticket
  - After your own: 311
- **381** (3 SP, tier B) Semantic duplicate detection + customer FAQ answers from public docs only
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Dedupe precision ≥ 0.9; no internal doc ever cited
- **696** (1 SP, tier C) No-hardcode checks in CI: flag business numbers and strings in policy modules, config coverage test, defaults must have bounds
  - Where: backend: app/modules/core (config) + config/registry
  - Done when: CI fails when a business value is hard-coded; the production profile refuses to start if any mock adapter (SMS, OTP delivery, service system) is...
  - Depends: needs 690 (M2, Day 3)
  - Phase 0 built: `.github/` is foundation: a new CI check needs M1's approval.

### Day 7: Sun 6 Dec (Phase 4), 7 SP
- **106** (2 SP, tier C) OpenTelemetry → App Insights; dashboards for latency, errors, tokens; 5xx alert
  - Where: backend: app/core (telemetry) + Azure portal
  - Done when: One trace_id visible across api, worker, mock-sms
  - Depends: needs 103 (M2, Day 5)
  - Phase 0 built: the JSON log format is `app/core/logging.py` (foundation).
- **221** (3 SP, tier C) Eval harness: replay 60 tickets (40 dev / 20 hold-out) → diagnosis acc, hours MAE, routing, autonomy (spec/metrics.md), cost
  - Where: backend: eval/
  - Done when: Report shows dev and hold-out side by side; hold-out run once by M5
  - Depends: needs 178 (M3, Day 4)
  - After your own: 156
  - Phase 0 built: `eval/` is empty; the `app.eval_runs` table exists.
- **401** (2 SP, tier C) Upload API & service: POST /uploads, magic-byte sniff, HEIC → JPEG, re-encode, strip EXIF, Blob + attachments table, SAS read
  - Where: backend: app/modules/images
  - Done when: Phone HEIC and laptop PNG both stored as clean JPEG
  - Phase 0 built: `app/modules/images/router.py` answers `POST /uploads`, `GET /uploads/{id}` and `/link` with fixed data; the `BlobStore` port has a Fake and an Azure adapter (tested with stub clients only). Table `app.uploads` exists.

### After 6 Dec (rest of the scope)

**Mon 7 Dec** (Day 8), 7 SP
- **158** (1 SP, tier C) Data generation note (method, seeds, validation checks)
  - Where: docs/ (one-page note in the repo)
  - Done when: Note in /docs
- **302** (2 SP, tier C) Session resume: latest chat thread + open-ticket summary on login
  - Where: backend: app/modules/agents/graphs/intake
  - Done when: Returning customer sees open tickets first
  - Depends: needs 301 (M3, Day 6)
  - After your own: 311
- **371** (3 SP, tier C) VNet-integrated Container Apps + private endpoints for PG, Blob, OpenAI, Key Vault
  - Where: backend: app/modules/images
  - Done when: No public data-plane endpoints
- **395** (1 SP, tier C) MCP contract tests (pytest over HTTP) + MCP Inspector checklist + scope tests
  - Where: backend: app/modules/mcp
  - Done when: Runs in CI on every PR
  - Depends: needs 392 (M2, Day 6); needs 393 (M1, Day 6)
  - Phase 0 built: `tests/unit/test_mcp_stubs.py` already checks tool names, inputs and one call per tool for the sms and knowledge stubs, in process and over HTTP.

**Tue 8 Dec** (Day 9), 7 SP
- **105** (3 SP, tier C) [Phase 2] Bicep templates for every resource + managed identity + Key Vault references
  - Where: backend: .github/workflows + infra/
  - Done when: Fresh RG can be recreated from Bicep in one command
  - After your own: 101
- **641** (2 SP, tier B) Private Blob storage by ticket, SHA-256 + perceptual hash, short-lived links
  - Where: backend: app/modules/images
  - Done when: No permanent public URL; hash saved with every photo
  - Depends: needs 620 (M2, Day 8)
  - After your own: 401
  - Phase 0 built: table `app.uploads` has `sha256`, `phash`, `blob_path`, `location`.
- **642** (2 SP, tier B) Reuse and anomaly detection: same photo on another ticket, capture far from the site (geofence), time mismatch; flags go to the exception queue
  - Where: backend: app/modules/images
  - Done when: Reused photo flagged automatically
  - After your own: 641

**Wed 9 Dec** (Day 10), 7 SP
- **107** (2 SP, tier C) Production hardening: min replicas, scale rules, CORS allow-list, rate limits, final URLs
  - Where: backend: .github/workflows + infra/
  - Done when: URLs listed in README; scale rules verified
- **351** (2 SP, tier C) P2 eval: assignment rule tests, SMS OTP security tests, chatbot regression set
  - Where: backend: app/modules/auth
  - Done when: Report appended to eval doc
- **372** (2 SP, tier C) Front Door + WAF in front of SWA and api
  - Where: backend: .github/workflows + infra/
  - Done when: OWASP rule set on, bot protection
  - After your own: 371
- **715** (1 SP, tier C) Late-synced photos: use claimed and server time together, lower trust automatically instead of raising a queue item
  - Where: backend: app/modules/images
  - Done when: Late photo is accepted with lower trust
  - Depends: needs 711 (M2, Day 9)
  - After your own: 642

**Thu 10 Dec** (Day 11), 2 SP
- **714** (2 SP, tier C) Chaos tests: network flapping, app killed mid-upload, duplicate sends, clock skew, superseded ticket
  - Where: backend: app/modules/tickets
  - Done when: No lost, duplicated or corrupted item in 50 runs
  - Depends: needs 712 (M4, Day 7); needs 713 (M4, Day 5)

**Fri 11 Dec** (Day 12), 2 SP
- **678** (2 SP, tier C) Dashboards for the new features: fast-path hits and shadow disagreement, duplicate rate, lessons by status, repeat-fault rate, reuse flags, cost
  - Where: backend: app/modules/auth
  - Done when: Every metric on one dashboard
  - Depends: needs 633 (M1, Day 11)
  - After your own: 106

**Sat 12 Dec** (Day 13), 2 SP
- **222b** (2 SP, tier C) Runners: simulated customer, record-answer exact match, chat → ticket timer
  - Where: backend: eval/
  - Done when: Runs from CLI; scores reproducible
  - Depends: needs 158b (M2, Day 12); needs 158c (M2, Day 12)

**Sun 13 Dec** (Day 14), 7 SP
- **223** (2 SP, tier C) Tuning loop with agent owners; freeze prompts; final run
  - Where: backend: eval/ + prompts/
  - Done when: Targets met or gaps explained
  - Depends: needs 222 (M3, Day 13)
  - After your own: 221
- **224** (2 SP, tier C) Evaluation report (metrics, failure analysis, cost per ticket)
  - Where: backend: eval/ (report) + docs/
  - Done when: Report in /docs and linked from README
  - After your own: 223
- **644** (3 SP, tier C) [Stretch, cut first] Visual image embedding (Azure AI Vision) alongside the caption for true visual similarity
  - Where: backend: app/modules/images
  - Done when: Visual match beats caption-only on 10 test photos
  - Depends: needs 643 (M1, Day 13)

**Mon 14 Dec** (Day 15), 7 SP
- **583** (2 SP, tier B) End-to-end scenario tests across all three repos: chat to ticket, triage, engineer visit, finish, settle, new case learned
  - Where: backend: app/modules/agents
  - Done when: Three demo scenarios pass without manual steps
  - Depends: needs 566 (M1, Day 14); needs 582 (M4, Day 6)
- **677** (2 SP, tier C) Acceptance report: one command computes every agreed target from the eval harness
  - Where: backend: tests/ + eval/
  - Done when: Report shows pass / fail per target
  - Depends: needs 676 (M1, Day 2)
  - After your own: 224
- **702** (3 SP, tier C) Regression gate (nightly): replay the evaluation and replay sets with candidates on and off; promote from probation or demote automatically
  - Where: backend: app/modules/tickets
  - Done when: Candidate that lowers any score is demoted by itself
  - Depends: needs 701 (M2, Day 14); needs 690 (M2, Day 3)
  - After your own: 667

**Tue 15 Dec** (Day 16), 7 SP
- **589** (1 SP, tier C) Bug triage and fixes before Phase 1 demo (own area)
  - Where: backend: app/modules/agents
  - Done when: No open blocker in own area
  - After your own: 583
- **671** (3 SP, tier C) Nightly automation: eval run, stale-case revalidation, retention, audit digest, cost report, synthetic end-to-end canary ticket
  - Where: backend: app/modules/tool_gateway
  - Done when: A failing canary raises an alert
  - Depends: needs 632 (M1, Day 11); needs 656 (M2, Day 10); needs 627 (M2, Day 14)
- **695** (3 SP, tier C) Auto-tuner (nightly): tunes bounded parameters (duplicate threshold, fast-path gate, probation length, top-k) from outcomes; applies only if evaluation does not regress...
  - Where: backend: app/modules/learning
  - Done when: A bad tuning run is rolled back by itself
  - Depends: needs 690 (M2, Day 3); needs 635 (M1, Day 15); needs 633 (M1, Day 11)
  - After your own: 667

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M3 Fatema | they need 151, they need 153, they need 303, they need 311, they need 583, they need 603 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 101, they need 106, they need 151, they need 152, they need 311, they need 401 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 101, they need 221, they need 223, they need 401, they need 583, they need 603 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 101, they need 154, they need 156, they need 583, they need 641, they need 702 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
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
6. Run your own module's tests (`uv run pytest -q tests/contract tests/graphs`, `-k ports`). Read your module README.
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
