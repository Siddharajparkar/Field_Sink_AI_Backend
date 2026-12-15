# FieldServe AI: how and in what order to merge tasks into `main`

Prepared 15 Dec 2026 from the dependencies written in `docs/plan/FieldServe_Master_Plan.md`, the task list in
`team/SSOT.md` and the code on `main`. Git rules follow plan parts 2.4, 7.3 and 7.5.

**Contents:** 1. The five rules · 2. Steps for every task · 3. Why order matters · 4. Special cases to clear first ·
5. Merge stages · 6. Who waits for whom · 7. Each person's merge list · 8. Already in `main`

## 1. The five rules

1. **Nobody pushes to `main`.** Every change goes through a pull request (PR).
2. **One task, one branch, one PR.** Branch `feature/FSA-<task>-short-name`, commit `FSA-<task>: what changed`.
3. **One approval** from someone who is not the author. Contract and migration PRs also need Siddharaj.
4. **Merge a task only after the tasks in its "Merge only after" column are in `main`.**
5. **Never force-push `main`**, and never commit secrets, `.env` files or real customer data.

There are three repos (backend, frontend, ingestion). Each has its own `main`. A task is merged in the repo where
its code lives. When a frontend task waits for a backend task, the backend PR merges first.

## 2. Steps for every task

```powershell
git switch main
git pull                                   # start from the newest code
git switch -c feature/FSA-122-mock-api     # your task number and name
# ... work, commit small steps ...
git fetch origin
git merge origin/main                      # bring in what others merged meanwhile
uv run pytest -q                           # must pass
uv run ruff check .                        # must be clean
git push -u origin feature/FSA-122-mock-api
```

Then:

1. Open the PR. Write what it does, how you tested it, and which tasks it needed.
2. Wait for CI to pass and for one approval.
3. Choose **Create a merge commit**.
4. Post in the channel: `HANDOVER FSA-122 merged. Use: <one line>. Contract change: none.`
5. Update your row in `team/SSOT.md` and add your line to `team/CHANGELOG.md`.

**Conflicts.** Git marks the file. Keep both people's work, remove the `<<<<<<<` markers, run the tests, commit.
If the file belongs to someone else, ask them. Do not delete code you do not understand.

**Frontend repo:** use `npm ci` and `npm run check` instead of the two `uv` commands.

## 3. Why order matters

| Shared thing | What goes wrong out of order | What to do |
|---|---|---|
| Database migrations (`app/db/migrations`) | Two files with the same number break every database setup | One chain. `main` ends at 0006, so the next is **0007**. Tell Siddharaj before you create one; pull first |
| Contracts (`contracts/`, `spec/`) | Code on one side expects fields the other side does not send | Contract PR first, approved by its users, then the code |
| A task that needs another task | Tests fail on `main`, or the code calls something that is not there | Wait, or build against fixtures and replace them later |
| `config/registry.yaml` | Keys overwrite each other | Add keys at the end of your own section |
| `pyproject.toml`, `package.json`, lock files | Installs break for everyone | New package only with Siddharaj's approval |
| `SSOT.md`, `CHANGELOG.md` | Conflicts on every PR | Edit only your own rows and entries |

**Fixtures** are made-up test data. "Can use fixtures until X" means you may finish and merge before X, and switch
to the real thing once X is in `main`.

## 4. Special cases to clear first, in this order

1. **Backend branch `feature/m1-records-544`** (decision logs, setup guide, status report): merge it now.
2. **Review the tasks already in `main`** (section 8). Nobody has approved them task by task.
3. **Gauri's branch `feature/M2-tasks-121-122-123-690-691`: do not merge it as it is.** It starts from old code,
   its tests fail, its migration numbers 0002 and 0003 are already used, and the mock API code is missing.
   - Start a new branch from the newest `main`.
   - Compare before copying any file, because `main` may hold a newer version:
     `git diff origin/main origin/feature/M2-tasks-121-122-123-690-691 -- app`
   - Copy only what is new and needed, renumber migrations from 0007, add the missing code and tests.
   - Leave the report files out. Close the old pull request afterwards.
4. **Frontend work:** none of the screens are on GitHub. Priyanshu pushes what exists, then follows section 7.

## 5. Merge stages

A task in stage 2 needs something from stage 1, and so on. **You do not wait for a whole stage to finish**: a task
can merge as soon as its own "Merge only after" list is in `main`. Numbers in bold are priority A (core demo).

| Stage | Siddharaj | Gauri | Fatema | Priyanshu | Deepali |
|---|---|---|---|---|---|
| 1 | **164**, **182**, **184**, **523**, **524**, **545**, 563, 676 | **115**, **122**, **391**, **690**, **722**, **724**, 362, 526, 552, 001, 158b, 158c, 343, 352, 353 | **117**, **118**, **155**, **170**, **176**, **181**, **185**, **191**, 321, 527, 610, 394, 420 | **104**, **202**, **203**, **204**, **205**, **211**, **212**, **214**, **315**, **316**, **402**, **528**, **571**, **729**, **730**, 168, 213, 215, 324, 334, 342, 363, 382, 650, 657, 697, 728, 354, 566, 681 | **101**, **530**, 233, 381, 529, 611, 614, 107, 158, 351, 371 |
| 2 | **546**, 547, 548, 565, 600, 698, 672 | **103**, **123**, **141**, **691**, 620, 673, 694 | **124**, **172**, **175b**, **192**, 322, 341, 665, 692, 693, 118b, 157 | 403, 572, 582, 605, 645, 648, 660 | **303**, **602**, 603, 640, 667, 723, 105, 222b, 696 |
| 3 | 601 | **142**, **144**, **392**, **726**, 396, 604, 655, 662 | **301**, **725**, 323, 622, 634, 666, 222 | 647, 661, 713, 573 | **304**, **311**, 583, 641, 700, 106 |
| 4 |   | **331**, 143, 646, 656, 674, 711, 670 | **173**, **175**, **176b**, **186**, **187**, 669 | 710, 712, 682 | **314**, 312, 313, 642, 302, 395, 678 |
| 5 |   | **174**, **193**, **332**, 580, 684 | **177**, 629, 668 | 683 | 714, 715 |
| 6 | 560 | 623 | **178**, 621, 194 |   |   |
| 7 | 194b | 626 | 581, 606 |   | 221 |
| 8 | 643 | 635, 701, 627 | 680 |   | 223 |
| 9 |   |   |   | 232 | 224, 671, 702 |
| 10 |   |   |   |   | 677 |

**This is 199 tasks (379 story points) with 5 days left. It will not all fit.** Merge priority A first, then B, then C. Stage numbers show order, not days.

```mermaid
flowchart LR
  A[Database and Azure] --> B[Service system API<br/>and roles]
  B --> C[Tickets, tools,<br/>approvals]
  C --> D[Agents: intake,<br/>triage, copilot]
  D --> E[Screens]
  E --> F[End-to-end test,<br/>freeze 20 Dec 12:00]
```

## 6. Who waits for whom

Only waits between two different people. The producer should merge these early.

| Producer merges first | What it gives | Then | Who was waiting |
|---|---|---|---|
| **101** Deepali | Provision Azure resource group (India regions): PostgreSQL Flexible… | 103, 546, 600 | Gauri, Siddharaj |
| **104** Priyanshu | Frontend CI: lint, type-check, test, npm build; publish the dist… | 726 | Gauri |
| **117** Fatema | Notifications table + SSE stream + “ticket done / approval needed /… | 331 | Gauri |
| **122** Gauri | Mock SMS REST API: assets, history, contracts, stock, engineers… | 124, 172, 303 | Deepali, Fatema |
| **158b** Gauri | 30 scripted customer personas with slot truth | 222b | Deepali |
| **158c** Gauri | 30 Copilot record questions generated from seed data | 222b | Deepali |
| **170** Fatema | spec/states.yaml + transition engine + property tests (no dead… | 711 | Gauri |
| **182** Siddharaj | Copilot vision_extract for error-screen / label photos… | 640 | Deepali |
| **184** Siddharaj | Copilot cited_answer with [S#] citations + verifier + canary scan | 222 | Fatema |
| **391** Gauri | MCP client wrapper: allow-lists per graph, acting-as token minting… | 693 | Fatema |
| **563** Siddharaj | Semantic near-duplicate check: embed the case, search resolved… | 635 | Gauri |
| **566** Priyanshu | Continuous-ingestion tests: same case twice ingests once, reworded… | 583 | Deepali |
| **610** Fatema | Design self-healing: failure signals, attribution rule (count a… | 620 | Gauri |
| **611** Deepali | Design image memory + proof of work: storage, hashes, camera-only… | 620 | Gauri |
| **614** Deepali | Design privacy: data map (photos, location, contacts), consent… | 655 | Gauri |
| **676** Siddharaj | Acceptance criteria with the manager: measurable targets (diagnosis… | 677 | Deepali |
| **690** Gauri | Config service: typed schema with bounds, versioned values in the… | 692, 693, 696, 698, 702 | Deepali, Fatema, Siddharaj |
| **722** Gauri | RLS roles + per-transaction context in the DB layer + policies on… | 723 | Deepali |
| **724** Gauri | Calculator tool set in the MCP layer: sum, multiply, percent… | 725 | Fatema |
| **103** Gauri | Backend CI/CD (no containers): ruff + pytest, build frontend, copy… | 106 | Deepali |
| **141** Gauri | Tool Gateway module: schema, policy, idempotency, before snapshot… | 177, 314 | Deepali, Fatema |
| **192** Fatema | engineer_review interrupt + confirm API (edit before close) | 646 | Gauri |
| **303** Deepali | svc.customer_contacts seed + customer-scoped read APIs (own assets… | 301 | Fatema |
| **582** Priyanshu | Frontend tests: component tests + Playwright end-to-end for… | 583 | Deepali |
| **603** Deepali | Release checklist, rollback steps and smoke tests for all three… | 604, 606 | Fatema, Gauri |
| **620** Gauri | Migration: recommendations, recommendation_outcomes, lessons… | 621, 622, 641 | Deepali, Fatema |
| **694** Gauri | Policy rules as data (rule format + evaluator) and the safety… | 700 | Deepali |
| **106** Deepali | OpenTelemetry → App Insights; dashboards for latency, errors… | 670 | Gauri |
| **144** Gauri | Approvals: 144a create approval + due time (D3); 144b approve /… | 176b, 177, 194 | Fatema |
| **222** Fatema | Runners: Q&A + citation correctness, leakage, unsafe refusal +… | 223 | Deepali |
| **301** Fatema | Customer login with the registered phone number + email (matched to… | 302 | Deepali |
| **311** Deepali | Customer Intake graph: route_intent, identify_asset, dynamic slot… | 331, 669 | Fatema, Gauri |
| **392** Gauri | sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping… | 186, 187, 395 | Deepali, Fatema |
| **641** Deepali | Private Blob storage by ticket, SHA-256 + perceptual hash… | 643, 646, 656 | Gauri, Siddharaj |
| **713** Priyanshu | Storage resilience: request persistent storage, quota guard… | 714 | Deepali |
| **173** Fatema | diagnose + validate_evidence (structured output, ≤ 2 retries… | 174 | Gauri |
| **642** Deepali | Reuse and anomaly detection: same photo on another ticket, capture… | 683 | Priyanshu |
| **656** Gauri | Retention job (12 months) and erasure on request: photo, index… | 671 | Deepali |
| **711** Gauri | Sync API: batch apply, state-machine validation, superseded… | 715 | Deepali |
| **712** Priyanshu | Sync engine: connectivity detection, exponential backoff with… | 714 | Deepali |
| **193** Gauri | Settle job: on review submitted or 48 h without review -> close WO… | 194, 560, 581 | Fatema, Siddharaj |
| **178** Fatema | End-to-end: webhook → job → graph → WO on deployed dev | 221 | Deepali |
| **194** Fatema | Settle: a closed work order creates a CANDIDATE KB entry. Automatic… | 194b, 626 | Gauri, Siddharaj |
| **626** Gauri | Policy engine: money, safety and legal decisions go to a named… | 680 | Fatema |
| **223** Deepali | Tuning loop with agent owners; freeze prompts; final run | 232 | Priyanshu |
| **627** Gauri | Weekly transparency report (read-only, no action needed) and the… | 671 | Deepali |
| **701** Gauri | Candidate state: a new case or lesson is not retrievable until the… | 702 | Deepali |

101 → 546 was added by hand: loading the knowledge base needs a hosted database. All other links are the plan's.

## 7. Each person's merge list

Work from top to bottom. **Stage** is from section 5. **Partly** means some code is already in `main`.
A wait without a name is your own task.


### Siddharaj (M1): 19 tasks left

| Stage | Task | What | Pri | Where | Merge only after | Can use fixtures until |
|---|---|---|---|---|---|---|
| 1 | **164** | Similar-WO search in backend retrieval: fault code + model match in… *(partly)* | A | backend: app/modules/retrieval | nothing: can merge now |   |
| 1 | **182** | Copilot vision_extract for error-screen / label photos… *(partly)* | A | backend: app/modules/agents/graphs/copilot | nothing: can merge now |   |
| 1 | **184** | Copilot cited_answer with [S#] citations + verifier + canary scan *(partly)* | A | backend: app/modules/agents/graphs/copilot +… | nothing: can merge now |   |
| 1 | **523** | Ingestion design: initial bulk run (parse, chunk, embed, upsert… | A | docs/ (design note in the ingestion repo) | nothing: can merge now |   |
| 1 | **524** | Split the repo skeleton into three repos (frontend, backend… | A | backend: see module in SSOT | nothing: can merge now |   |
| 1 | **545** | Upserter: id doc:section:chunk, content-hash idempotent, remove… *(partly)* | A | ingestion: ingest/store | nothing: can merge now |   |
| 1 | **563** | Semantic near-duplicate check: embed the case, search resolved… *(partly)* | B | backend: app/modules/learning | nothing: can merge now |   |
| 1 | **676** | Acceptance criteria with the manager: measurable targets (diagnosis… | B | docs/ (one-page note in the repo) | nothing: can merge now |   |
| 2 | **546** | Initial bulk ingestion of the full corpus plus the 300 historical… | A | ingestion: ingest/pipeline.py (run once, result in reports/) | 101 (Deepali), 545 |   |
| 2 | **547** | Incremental re-ingest: only changed documents (content hash)… | B | ingestion: ingest/pipeline.py | 545 |   |
| 2 | **548** | Ingestion tests: parser and chunker unit tests, idempotency (run… | B | ingestion: tests/ | 545 |   |
| 2 | **565** | Recurring-issue recommendation: Triage and Copilot use the matching… *(partly)* | B | backend: app/modules/agents + app/modules/retrieval | 164 |   |
| 2 | **600** | Ingestion repo packaging: Python package + ingest_run entry point… | B | ingestion: ingest/cli.py + .github/workflows | 101 (Deepali) |   |
| 2 | **698** | Dynamic catalogue and taxonomy: fault codes, products and safety… *(partly)* | B | ingestion: ingest/store + backend: app/modules/core… | 545, 690 (Gauri) |   |
| 2 | **672** | Contract tests: kb.chunks table contract and chunk id checked in… | C | backend: .github/workflows + infra/ | 524, 545 |   |
| 3 | **601** | Run the initial bulk ingestion on the deployed environment and… | B | ingestion: jobs/ + Azure (record result in SSOT) | 546, 600 |   |
| 6 | **560** | Learn-from-closed-work-order trigger: Settle emits an event and a… *(partly)* | B | backend: app/modules/learning | 193 (Gauri) |   |
| 7 | **194b** | Settle to ingestion path: publish a gate-passed KB entry: embed +… *(partly)* | C | backend: app/modules/learning (publish) + app/providers | 194 (Fatema), 545 |   |
| 8 | **643** | Index gate-passed image cases (caption + text embedding, doc_type… *(partly)* | B | backend: app/modules/images + app/modules/learning | 194b, 641 (Deepali) |   |

### Gauri (M2): 47 tasks left

| Stage | Task | What | Pri | Where | Merge only after | Can use fixtures until |
|---|---|---|---|---|---|---|
| 1 | **115** | Settings service: cost threshold (admin-only, audited, cached 60 s) | A | backend: app/modules/core (settings) + app/api/v1 | nothing: can merge now |   |
| 1 | **122** | Mock SMS REST API: assets, history, contracts, stock, engineers… | A | backend: app/modules/mock_sms | nothing: can merge now |   |
| 1 | **391** | MCP client wrapper: allow-lists per graph, acting-as token minting… | A | backend: app/modules/mcp | nothing: can merge now |   |
| 1 | **690** | Config service: typed schema with bounds, versioned values in the… *(partly)* | A | backend: app/modules/core (config service) +… | nothing: can merge now |   |
| 1 | **722** | RLS roles + per-transaction context in the DB layer + policies on… | A | backend: app/db (roles, session context, policies) | nothing: can merge now |   |
| 1 | **724** | Calculator tool set in the MCP layer: sum, multiply, percent… | A | backend: app/modules/mcp/servers/calculator | nothing: can merge now |   |
| 1 | **362** | Entra ID SSO for staff roles (engineer, lead, admin) | B | backend: app/modules/auth | nothing: can merge now |   |
| 1 | **526** | Tool Gateway design: scopes, policy, inverse-operation table… | B | docs/ (design note) | nothing: can merge now |   |
| 1 | **552** | retrieval_logs writer + KB admin APIs (document list, status… | B | backend: app/modules/retrieval | nothing: can merge now | 545 (Siddharaj) |
| 1 | **001** | Foundry quota request + model and India-region check; confirm… | C | Azure portal (no code). Record result in SSOT section 8 | nothing: can merge now |   |
| 1 | **158b** | 30 scripted customer personas with slot truth | C | backend: scripts/seed + fixtures/ | nothing: can merge now | 155 (Fatema) |
| 1 | **158c** | 30 Copilot record questions generated from seed data | C | backend: scripts/seed + fixtures/ | nothing: can merge now |   |
| 1 | **343** | Log retention + PII redaction in prompts/logs | C | backend: app/core (logging, redaction) | nothing: can merge now |   |
| 1 | **352** | Load test (Locust) on the single server; record limits and the safe… | C | backend: .github/workflows + infra/ | nothing: can merge now |   |
| 1 | **353** | Security review: OWASP ASVS L1 checklist, upload checks, rate limits | C | backend: app/modules/images | nothing: can merge now |   |
| 2 | **103** | Backend CI/CD (no containers): ruff + pytest, build frontend, copy… | A | backend: .github/workflows + deploy/ | 101 (Deepali) |   |
| 2 | **123** | Server-side threshold hard limit (409), optimistic versioning… *(partly)* | A | backend: app/modules/mock_sms | 122 |   |
| 2 | **141** | Tool Gateway module: schema, policy, idempotency, before snapshot… | A | backend: app/modules/tool_gateway | 122 |   |
| 2 | **691** | Move business values into config: cost threshold, SLA and approval… *(partly)* | A | backend: app/modules/core (config) + config/registry.yaml | 690 |   |
| 2 | **620** | Migration: recommendations, recommendation_outcomes, lessons… | B | backend: app/db/migrations | 610 (Fatema), 611 (Deepali) |   |
| 2 | **673** | Service-system client port + written contract so the mock can be… | B | backend: app/providers (Notifier, ServiceSystem ports) | 122 |   |
| 2 | **694** | Policy rules as data (rule format + evaluator) and the safety… | B | backend: app/modules/core (rules) | 690 |   |
| 3 | **142** | audit_log writer + inverse-operation registry for every write tool | A | backend: app/modules/tool_gateway | 141 |   |
| 3 | **144** | Approvals: 144a create approval + due time (D3); 144b approve /… | A | backend: app/modules/tickets (approvals) + app/api/v1 | 141 |   |
| 3 | **392** | sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping… | A | backend: app/modules/mcp/servers/sms | 122, 141 |   |
| 3 | **726** | Serve the built frontend from the backend (API under /api, SPA… | A | backend: app/main.py (static mount) + .github/workflows | 103, 104 (Priyanshu) |   |
| 3 | **396** | [Phase 2] Reservation lifecycle: stock_reservations, reserve /… | B | backend: app/modules/mock_sms (stock reservations) | 141 |   |
| 3 | **604** | Deploy backend + built frontend to the app server: api, worker… | B | backend: .github/workflows + infra/ | 103, 603 (Deepali) |   |
| 3 | **655** | Consent records and privacy notice versions (what, why, how long)… | B | backend: app/modules/core (privacy) | 614 (Deepali), 620 |   |
| 3 | **662** | Idempotent endpoints, conflict handling and resumable uploads for… | B | backend: app/api/v1 + app/modules/sync | 123 |   |
| 4 | **331** | Customer review at job end: in-app notification + alert, stars +… | A | backend: app/jobs + app/modules/tickets (review) +… | 117 (Fatema), 311 (Deepali) |   |
| 4 | **143** | Undo endpoint with version-conflict detection; undo is itself… | B | backend: app/modules/tool_gateway | 142 |   |
| 4 | **646** | Proof enforcement in Finish: after photo required, tamper and EXIF… | B | backend: app/modules/images +… | 192 (Fatema), 641 (Deepali) |   |
| 4 | **656** | Retention job (12 months) and erasure on request: photo, index… | B | backend: app/jobs (retention, erasure) | 641 (Deepali), 655 |   |
| 4 | **674** | MCP deploy-mode flag (servers can run standalone) + test that no… | B | backend: app/modules/mcp | 141, 392 |   |
| 4 | **711** | Sync API: batch apply, state-machine validation, superseded… | B | backend: app/modules/sync | 170 (Fatema), 662 |   |
| 4 | **670** | Cost guard: per-ticket and daily budget, automatic switch to the… | C | backend: app/modules/tickets | 106 (Deepali) |   |
| 5 | **174** | build_visit_pack + check_spares (nearest depot with stock) | A | backend: app/modules/agents | 173 (Fatema) |   |
| 5 | **193** | Settle job: on review submitted or 48 h without review -> close WO… | A | backend: app/jobs (Settle) + app/modules/tickets | 141, 331 |   |
| 5 | **332** | No review within 48 h -> work order closed (flagged "no review")… | A | backend: app/jobs + app/modules/tickets | 331 |   |
| 5 | **580** | Backend unit + integration test baseline (auth, RBAC, mock service… | B | backend: tests/ | 143 |   |
| 5 | **684** | Privacy tests: erasure, retention, consent missing, location access… | B | backend: tests/ (privacy) | 646, 656 |   |
| 6 | **623** | Repeat-fault detector + reopen signal; attribution rule decides… | B | backend: app/modules/feedback | 332, 620 |   |
| 7 | **626** | Policy engine: money, safety and legal decisions go to a named… | B | backend: app/modules/core (policy engine) | 194 (Fatema) |   |
| 8 | **635** | Calibrate duplicate threshold on auto-generated labelled pairs… | B | backend: app/modules/learning (threshold calibration) | 563 (Siddharaj), 626 |   |
| 8 | **701** | Candidate state: a new case or lesson is not retrievable until the… | B | backend: app/modules/feedback (candidate state) | 626 |   |
| 8 | **627** | Weekly transparency report (read-only, no action needed) and the… | C | backend: app/jobs + app/api/v1 | 626 |   |

### Fatema (M3): 46 tasks left

| Stage | Task | What | Pri | Where | Merge only after | Can use fixtures until |
|---|---|---|---|---|---|---|
| 1 | **117** | Notifications table + SSE stream + “ticket done / approval needed /… *(partly)* | A | backend: app/modules/notifications | nothing: can merge now |   |
| 1 | **118** | Ticket 360 timeline API: ticket_events + agent_steps + chat + audit… | A | backend: app/modules/tickets (timeline) + app/api/v1 | nothing: can merge now |   |
| 1 | **155** | Corpus: hand over the existing manuals, SOPs and bulletins to M1… | A | ingestion: corpus/ and historical_work_orders/ | nothing: can merge now |   |
| 1 | **170** | spec/states.yaml + transition engine + property tests (no dead… | A | backend: spec/states.yaml + app/modules/tickets | nothing: can merge now |   |
| 1 | **176** | assign_engineer rule (skill, cert, depot distance, load) | A | backend: app/modules/agents | nothing: can merge now |   |
| 1 | **181** | Copilot safety_guard (Content Safety + rules + mini classifier) →… | A | backend: app/modules/agents | nothing: can merge now |   |
| 1 | **185** | Engineer Copilot API: SSE endpoint, ticket scope check, session… | A | backend: app/modules/agents | nothing: can merge now |   |
| 1 | **191** | structure_notes + draft_visit_log | A | backend: app/modules/agents/graphs/finish_settle | nothing: can merge now |   |
| 1 | **321** | Engineer availability calendar API (slots, leave) | B | backend: app/modules/tickets | nothing: can merge now |   |
| 1 | **527** | LangGraph design: Triage, Intake, Copilot, Finish / Settle - state… | B | docs/ (design note) | nothing: can merge now |   |
| 1 | **610** | Design self-healing: failure signals, attribution rule (count a… | B | docs/ (one-page note in the repo) | nothing: can merge now |   |
| 1 | **394** | [Optional, cut first] MCP Toolbox: read-only tools.yaml, read-only… | C | backend: app/modules/mcp | nothing: can merge now |   |
| 1 | **420** | [Phase 2] Open-source fallbacks: Ollama LLM + embedder, Llama Guard… | C | backend: .github/workflows + infra/ | nothing: can merge now |   |
| 2 | **124** | ticket.created webhook (HMAC-signed) → api receiver → enqueue… | A | backend: app/modules/mock_sms | 122 (Gauri) |   |
| 2 | **172** | Nodes: load_context, extract_signals (vision), parallel retrieval… | A | backend: app/modules/agents | 122 (Gauri) |   |
| 2 | **175b** | Shared policy module: priority with customer safety flag, approval… | A | backend: app/modules/agents | 170 |   |
| 2 | **192** | engineer_review interrupt + confirm API (edit before close) | A | backend: app/modules/agents/graphs/finish_settle +… | 191 |   |
| 2 | **322** | Candidate filter + scoring engine | B | backend: app/modules/tickets | 321 |   |
| 2 | **341** | In-app notifications and alerts only (no email, no SMS); manager… | B | backend: app/modules/notifications | 117 |   |
| 2 | **665** | High-voltage safety: tag critical procedures in the corpus; Copilot… | B | backend: app/modules/agents (safety) + corpus tags | 155, 181 |   |
| 2 | **692** | Versioned prompt store with variants (A/B) and a loader used by… | B | backend: prompts/ + app/modules/core | 690 (Gauri) |   |
| 2 | **693** | Data-driven graph wiring: tool allow-lists, routing rules and the… | B | backend: app/modules/agents + config/ | 170, 391 (Gauri), 690 (Gauri) |   |
| 2 | **118b** | Outbox with 60 s grace + correction notices on undo | C | backend: app/modules/tickets (outbox) | 118 |   |
| 2 | **157** | Eval sets: 40 on-site Q&A with gold sections, 30 leakage, 25 unsafe… | C | backend: scripts/seed + fixtures/ | 155 |   |
| 3 | **301** | Customer login with the registered phone number + email (matched to… | A | backend: app/modules/auth | 303 (Deepali) |   |
| 3 | **725** | Estimate and priority node: model builds the estimate with working… | A | backend: app/modules/agents/graphs/triage | 172, 724 (Gauri) |   |
| 3 | **323** | Offers: accept / reject with reason, 30-min timeout, reassign… | B | backend: app/modules/tickets | 322 |   |
| 3 | **622** | Failure capture API: engineer "fix did not work" with required… | B | backend: app/modules/feedback | 192, 620 (Gauri) |   |
| 3 | **634** | Wire fast path into Triage and Copilot: show as a suggestion with… | B | backend: app/modules/agents + app/modules/retrieval/fastpath | 172 |   |
| 3 | **666** | Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from… | B | backend: tests/ (safety red-team) | 157, 665 |   |
| 3 | **222** | Runners: Q&A + citation correctness, leakage, unsafe refusal +… | C | backend: eval/ | 157, 184 (Siddharaj) |   |
| 4 | **173** | diagnose + validate_evidence (structured output, ≤ 2 retries… | A | backend: app/modules/agents | 172, 725 |   |
| 4 | **175** | Estimate checker: Pydantic format check + Python maths and facts… | A | backend: app/modules/agents/estimate (checker) | 725 |   |
| 4 | **176b** | Approval timers: due by priority, CRITICAL fast lane, escalation… | A | backend: app/modules/agents | 144 (Gauri), 175b |   |
| 4 | **186** | Copilot job intents: route_intent, list_my_jobs / get_ticket /… | A | backend: app/modules/agents/graphs/copilot | 185, 392 (Gauri) |   |
| 4 | **187** | action_proposals + confirm endpoint (Copilot proposes start visit /… | A | backend: app/modules/agents | 392 (Gauri) |   |
| 4 | **669** | Language detect + reply in the same language (English, Hindi… | B | backend: app/modules/agents + app/core | 311 (Deepali) |   |
| 5 | **177** | threshold_router → create WO or draft + approval row via repository… | A | backend: app/modules/agents | 141 (Gauri), 144 (Gauri), 175 |   |
| 5 | **629** | Triage and Copilot prompts use "already tried, did not work" and… | B | backend: prompts/ + app/modules/agents | 173 |   |
| 5 | **668** | Multilingual eval set (Hindi, Marathi, Hinglish) and checks | C | backend: scripts/seed + fixtures/ | 669 |   |
| 6 | **178** | End-to-end: webhook → job → graph → WO on deployed dev | A | backend: tests/ (end-to-end on the dev environment) +… | 124, 177 |   |
| 6 | **621** | record_recommendation: save which KB entry, which tier and which… | B | backend: app/modules/feedback | 177, 620 (Gauri) |   |
| 6 | **194** | Settle: a closed work order creates a CANDIDATE KB entry. Automatic… | C | backend: app/modules/learning | 144 (Gauri), 193 (Gauri) | 545 (Siddharaj) |
| 7 | **581** | Graph tests with Fake LLM: Triage, Finish / Settle paths… | B | backend: tests/graphs | 178, 193 (Gauri) |   |
| 7 | **606** | Release config for the graphs: checkpointer tables migrated, MCP… | B | backend: app/modules/agents + app/db/migrations | 178, 603 (Deepali) |   |
| 8 | **680** | Self-healing simulation: scripted failed fix leads to a lesson… | C | backend: tests/ (self-healing simulation) | 626 (Gauri), 629 |   |

### Priyanshu (M4): 46 tasks left

| Stage | Task | What | Pri | Where | Merge only after | Can use fixtures until |
|---|---|---|---|---|---|---|
| 1 | **104** | Frontend CI: lint, type-check, test, npm build; publish the dist… | A | frontend: .github/workflows (build + artifact) | nothing: can merge now | 101 (Deepali) |
| 1 | **202** | My jobs list + ticket detail with visit pack (procedure, parts… | A | frontend: src/features/engineer | nothing: can merge now |   |
| 1 | **203** | Engineer Copilot chat UI: ticket context chip, streaming, photo via… | A | frontend: src/features/engineer/copilot | nothing: can merge now | 185 (Fatema) |
| 1 | **204** | One Finish job wizard: notes -> AI log review -> request customer… | A | frontend: src/features/engineer/finish | nothing: can merge now | 192 (Fatema), 331 (Gauri) |
| 1 | **205** | Mobile-first design system: 360 px → desktop layouts, 44 px touch… | A | frontend: src/components + src/styles | nothing: can merge now |   |
| 1 | **211** | Lead ticket board (priority, status, SLA risk filters) + Ticket 360… | A | frontend: src/features/lead | nothing: can merge now | 118 (Fatema) |
| 1 | **212** | Approvals queue: draft work orders over the cost threshold (money… | A | frontend: src/features/lead (approvals) | nothing: can merge now | 144 (Gauri) |
| 1 | **214** | Admin: users, certifications, customer contacts, cost threshold | A | frontend: src/features/admin | nothing: can merge now |   |
| 1 | **315** | Customer chat UI: phone + email login, streaming chat, quick-reply… | A | frontend: src/features/customer-chat | nothing: can merge now | 301 (Fatema) |
| 1 | **316** | Live ticket status in chat (SSE): triaged, engineer assigned, in… | A | frontend: src/features/customer-chat | nothing: can merge now | 117 (Fatema) |
| 1 | **402** | Upload widget: camera / gallery / file / drag-drop / paste, client… | A | frontend: src/features/images | nothing: can merge now |   |
| 1 | **528** | UX wireframes: customer chat, engineer screen, lead dashboard… | A | frontend: docs/ (wireframes) | nothing: can merge now |   |
| 1 | **571** | Streaming hook (SSE) for chat, notifications and ticket status with… | A | frontend: src/api + src/hooks (useSSE) | nothing: can merge now |   |
| 1 | **729** | Notification bell + in-app alert banner for all roles (review… | A | frontend: src/components + src/hooks (notifications) | nothing: can merge now | 117 (Fatema) |
| 1 | **730** | Separate entry and app shell per role (customer, engineer, lead… | A | frontend: src/app (route and nav registries) | nothing: can merge now |   |
| 1 | **168** | retrieval_logs + KB admin page (documents, status, re-ingest… | B | frontend: src/features/images | nothing: can merge now |   |
| 1 | **213** | Escalations inbox + audit log view with Undo | B | frontend: src/features/lead | nothing: can merge now | 143 (Gauri) |
| 1 | **215** | [Phase 2] Metric tiles read the latest eval-run JSON | B | frontend: src/features/lead | nothing: can merge now | 221 (Deepali) |
| 1 | **324** | Engineer UI: offers inbox + Kanban (To-do, In progress, Review… | B | frontend: src/features/engineer | nothing: can merge now | 323 (Fatema) |
| 1 | **334** | Review form data on Ticket 360: rating, remark, fixed yes/no (the… | B | frontend: src/features/customer-chat | nothing: can merge now | 331 (Gauri) |
| 1 | **342** | Admin panel: users/roles, customer session trace (bot → agent →… | B | frontend: src/features/admin | nothing: can merge now | 118 (Fatema) |
| 1 | **363** | Customer phone + email registered by admin (this is the login… | B | frontend: src/features/admin | nothing: can merge now |   |
| 1 | **382** | Bot analytics: drop-off per slot, completion time, CSAT trend | B | frontend: src/features/lead (analytics) + backend… | nothing: can merge now |   |
| 1 | **650** | Lead exception queue (money, safety, legal, proof flags only) +… | B | frontend: src/features/lead (exception queue, learning… | nothing: can merge now | 627 (Gauri), 646 (Gauri) |
| 1 | **657** | Consent line and privacy notice in upload and location permission… | B | frontend: src/features/images | nothing: can merge now | 655 (Gauri) |
| 1 | **697** | Runtime config endpoint consumed by the app: feature flags… | B | frontend: src/api + src/lib (runtime config) | nothing: can merge now | 690 (Gauri) |
| 1 | **728** | Knowledge upload page (admin and lead only): pick files, upload… | B | frontend: src/features/lead (knowledge upload) | nothing: can merge now |   |
| 1 | **354** | Phase 2 deploy to the app server, demo, retro | C | backend: .github/workflows + infra/ | nothing: can merge now |   |
| 1 | **566** | Continuous-ingestion tests: same case twice ingests once, reworded… | C | backend: tests/ (continuous ingestion) | nothing: can merge now |   |
| 1 | **681** | Fast-path tests: wrong-fault-code case, stale case, failed case… | C | backend: tests/ (fast path) | nothing: can merge now |   |
| 2 | **403** | Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge —… | B | docs/ (device test notes) + frontend tests | 205, 402 |   |
| 2 | **572** | Recommendation card on ticket detail: earlier fix, parts and how… | B | frontend: src/features/engineer (ticket detail) +… | 202 | 565 (Siddharaj) |
| 2 | **582** | Frontend tests: component tests + Playwright end-to-end for… | B | frontend: tests/ (unit and e2e) | 204, 212 |   |
| 2 | **605** | Frontend smoke test on the single server: open customer, engineer… | B | frontend: tests/ (smoke on the served build) | 104 | 603 (Deepali) |
| 2 | **645** | After-photo capture in the app only (no gallery) + QR / serial scan… | B | frontend: src/features/engineer/finish | 402 | 641 (Deepali) |
| 2 | **648** | Finish wizard step: "fix did not work" form with the required fields | B | frontend: src/features/engineer/finish | 204 | 622 (Fatema) |
| 2 | **660** | PWA service worker: offline shell, prefetch assigned jobs and visit… | B | frontend: src/hooks/useOffline + src/lib (offline) | 202 |   |
| 3 | **647** | Customer proof and review screen: before and after photos, parts… | B | frontend: src/features/engineer/finish | 204, 645 |   |
| 3 | **661** | Local drafts for the Finish wizard + queued photo uploads and sends… | B | frontend: src/hooks/useOffline + src/lib (offline) | 204, 660 |   |
| 3 | **713** | Storage resilience: request persistent storage, quota guard… | B | frontend: src/hooks/useOffline + src/lib (offline) | 660 |   |
| 3 | **573** | Accessibility + performance pass on mobile (Lighthouse mobile score… | C | frontend: src/components + src/styles | 582 |   |
| 4 | **710** | Deterministic conflict rules: notes, photos, chats and failure… | B | frontend: src/hooks/useOffline + src/lib (offline) | 661 | 711 (Gauri) |
| 4 | **712** | Sync engine: connectivity detection, exponential backoff with… | B | frontend: src/hooks/useOffline + src/lib (offline) | 661 | 711 (Gauri) |
| 4 | **682** | Offline tests: draft survives reload, queue syncs, duplicate send… | C | frontend: src/hooks/useOffline + src/lib (offline) | 661 |   |
| 5 | **683** | Proof tests: blurry photo, reused photo, wrong QR, far-away location | C | tests/ in backend + frontend | 642 (Deepali), 645 |   |
| 9 | **232** | Demo script (starts in the customer chat), 3 scenarios, two… | C | docs/ (one-page note in the repo) | 223 (Deepali) |   |

### Deepali (M5): 41 tasks left

| Stage | Task | What | Pri | Where | Merge only after | Can use fixtures until |
|---|---|---|---|---|---|---|
| 1 | **101** | Provision Azure resource group (India regions): PostgreSQL Flexible… | A | backend: app/modules/images | nothing: can merge now |   |
| 1 | **530** | Deployment design: environments, identity, Key Vault via managed… | A | docs/ (design note) | nothing: can merge now |   |
| 1 | **233** | README, runbook, deployed URLs, credentials handover | B | docs/ (one-page note in the repo) | nothing: can merge now |   |
| 1 | **381** | Semantic duplicate detection + customer FAQ answers from public… | B | backend: app/modules/agents/graphs/intake | nothing: can merge now |   |
| 1 | **529** | Evaluation design: metrics, labelled-ticket schema, acceptance… | B | docs/ (design note) | nothing: can merge now |   |
| 1 | **611** | Design image memory + proof of work: storage, hashes, camera-only… | B | docs/ (one-page note in the repo) | nothing: can merge now |   |
| 1 | **614** | Design privacy: data map (photos, location, contacts), consent… | B | docs/ (one-page note in the repo) | nothing: can merge now |   |
| 1 | **107** | Server hardening: HTTPS + reverse proxy, open ports, auto-restart… | C | backend: .github/workflows + infra/ | nothing: can merge now |   |
| 1 | **158** | Data generation note (method, seeds, validation checks) | C | docs/ (one-page note in the repo) | nothing: can merge now |   |
| 1 | **351** | P2 eval: assignment rule tests, login security tests, chatbot… | C | backend: app/modules/auth | nothing: can merge now |   |
| 1 | **371** | Network lock-down: PostgreSQL, Blob and Key Vault reachable only… | C | backend: app/modules/images | nothing: can merge now |   |
| 2 | **303** | svc.customer_contacts seed + customer-scoped read APIs (own assets… | A | backend: scripts/seed + fixtures/ | 122 (Gauri) |   |
| 2 | **602** | Environment and secrets matrix per repo (Key Vault references… | A | docs/ENVIRONMENTS.md in each repo | 530 |   |
| 2 | **603** | Release checklist, rollback steps and smoke tests for all three… | B | docs/ (one-page note in the repo) | 530 |   |
| 2 | **640** | Vision confidence + fault-code check against the catalogue; low… | B | backend: app/modules/images | 182 (Siddharaj), 611 |   |
| 2 | **667** | Held-out evaluation: 20 tickets and 20 questions written by real… | B | backend: eval/ | 529 |   |
| 2 | **723** | RLS leakage tests: customer sees only own rows, agent role cannot… | B | backend: tests/rls | 722 (Gauri) |   |
| 2 | **105** | [Phase 2] Infrastructure-as-code for the resources and a deployment… | C | backend: .github/workflows + infra/ | 101 |   |
| 2 | **222b** | Runners: simulated customer, record-answer exact match, chat →… | C | backend: eval/ | 158b (Gauri), 158c (Gauri) |   |
| 2 | **696** | No-hardcode checks in CI: flag business numbers and strings in… | C | backend: app/modules/core (config) + config/registry | 690 (Gauri) |   |
| 3 | **304** | svc.site_contacts + contact choice for the review request in Intake | A | backend: app/modules/agents/graphs/intake | 303 |   |
| 3 | **311** | Customer Intake graph: route_intent, identify_asset, dynamic slot… | A | backend: app/modules/agents | 303 |   |
| 3 | **583** | End-to-end scenario tests across all three repos: chat to ticket… | B | backend: app/modules/agents | 566 (Priyanshu), 582 (Priyanshu) |   |
| 3 | **641** | Private Blob storage by ticket, SHA-256 + perceptual hash… | B | backend: app/modules/images | 620 (Gauri) |   |
| 3 | **700** | Automatic gates for learning (no human): evidence gate, safety… | B | backend: app/modules/feedback (gates) | 694 (Gauri) |   |
| 3 | **106** | OpenTelemetry → App Insights; dashboards for latency, errors… | C | backend: app/core (telemetry) + Azure portal | 103 (Gauri) |   |
| 4 | **314** | classify_severity (rules first, model explains) + confirm_summary +… | A | backend: app/modules/agents | 141 (Gauri), 311 |   |
| 4 | **312** | [Phase 2] Language mirroring (store original + English copy) | B | backend: app/modules/agents/graphs/intake | 311 |   |
| 4 | **313** | [Phase 2] Duplicate check (same asset, open, same fault; semantic… | B | backend: app/modules/agents/graphs/intake | 311 |   |
| 4 | **642** | Reuse and anomaly detection: same photo on another ticket, capture… | B | backend: app/modules/images | 641 |   |
| 4 | **302** | Session resume: latest chat thread + open-ticket summary on login | C | backend: app/modules/agents/graphs/intake | 301 (Fatema), 311 |   |
| 4 | **395** | MCP contract tests (pytest over HTTP) + MCP Inspector checklist +… | C | backend: app/modules/mcp | 392 (Gauri) |   |
| 4 | **678** | Dashboards for the new features: fast-path hits and shadow… | C | backend: app/modules/auth | 106 |   |
| 5 | **714** | Chaos tests: network flapping, app killed mid-upload, duplicate… | C | backend: app/modules/tickets | 712 (Priyanshu), 713 (Priyanshu) |   |
| 5 | **715** | Late-synced photos: use claimed and server time together, lower… | C | backend: app/modules/images | 642, 711 (Gauri) |   |
| 7 | **221** | Eval harness: replay 60 tickets (40 dev / 20 hold-out) → diagnosis… | C | backend: eval/ | 178 (Fatema) |   |
| 8 | **223** | Tuning loop with agent owners; freeze prompts; final run | C | backend: eval/ + prompts/ | 221, 222 (Fatema) |   |
| 9 | **224** | Evaluation report (metrics, failure analysis, cost per ticket) | C | backend: eval/ (report) + docs/ | 223 |   |
| 9 | **671** | Nightly automation: eval run, stale-case revalidation, retention… | C | backend: app/modules/tool_gateway | 627 (Gauri), 656 (Gauri) |   |
| 9 | **702** | Regression gate (nightly): replay the evaluation and replay sets… | C | backend: app/modules/tickets | 667, 690 (Gauri), 701 (Gauri) |   |
| 10 | **677** | Acceptance report: one command computes every agreed target from… | C | backend: tests/ + eval/ | 224, 676 (Siddharaj) |   |

## 8. Already in `main`

| Person | Complete and checked | Built, still needs a review |
|---|---|---|
| Siddharaj | none | 162, 163, 165, 166, 183, 393, 522, 540, 541, 542, 543, 544, 549, 550, 561, 562, 564, 612, 624, 625, 628, 630, 631, 632, 633, 720, 721, 727 |
| Gauri | none | 121 |
| Fatema | 116, 157a, 171 | 114 |
| Priyanshu | none | none |
| Deepali | 151, 152, 153, 154, 156, 401 | none |

121 was delivered by Siddharaj's database schema and Deepali's seed loader, not by Gauri's branch.
Task details and each task's "done when" check are in the master plan and your guide in `docs/plan/`.
