# FieldServe AI: Single Source of Truth (SSOT)

**Owner:** M1 Siddharaj. **Everyone follows this file. If the code and this file disagree, tell M1 the same day.**
**Last updated:** 16 Dec 2026 (task statuses synced to the 16 Dec table; 545 In Review). **Update rule:** section 13.

## 1. Goal and deadline
- Build FieldServe AI end to end as an MVP and demo it.
- **Deadline: Sun 20 Dec 2026.** Freeze 12:00. Demo rehearsal 14:00. Release tag `release-20dec` at 17:00.
- If something is not done, it moves to the next dates in section 6. No one cancels scope without M1.

## 2. Team and ownership
| Person | Role | Owns (folders) | CODEOWNERS |
|---|---|---|---|
| M1 Siddharaj | Lead, integrator. **Only M1 changes foundation files** (master plan Part 4.7) | ingestion repo; backend `retrieval/`, `learning/`, `feedback/`, `mcp/servers/knowledge/`; `contracts/kb_chunks.md`; `app/providers/*/interface.py`; `team/` | yes |
| M2 Gauri | Core backend | `auth/`, `mock_sms/`, `tool_gateway/`, `mcp/` (client, `servers/sms`), `core/` config, `sync/`; `config/registry.yaml` | yes |
| M3 Fatema | Agents and lifecycle | `agents/`, `tickets/`, `notifications/`, `jobs/`; `spec/states.yaml`; `prompts/` | yes |
| M4 Priyanshu | Frontend | whole frontend repo | yes |
| M5 Deepali | Data and platform | `fixtures/`, `scripts/seed/`, `images/`, `agents/graphs/intake/`, `eval/`, `infra/`, workflows (with owners) | yes |

## 3. Decisions
The full list is `team/DECISIONS.md`. The main ones:
- Deadline 20 Dec, all scope stays except the stretch list (D-001). M4 owns the whole frontend (D-003). Tasks stay with tracker owners (D-004).
- One shared Azure PostgreSQL, one database (D-008). Knowledge base inside the same PostgreSQL: pgvector + full-text, with RLS (D-009 replaced, D-019). Images in Blob. No containers, one server (D-021).
- Python 3.12, Node 22 LTS (D-010). pytest, Vitest, Playwright (D-011).
- Shell scripting only in CI and deployment files (D-006). No containers (D-017). Estimates: model builds, code checks, max 2 retries (D-020). Upload page for ingestion (D-022).
- Mocks (service system, Fake adapters) only in dev. No email, SMS or OTP exists; notifications are in-app only. Production refuses them.
- Every business value and prompt is configuration. No hard-coded wait times or messages.

## 4. Architecture in one page
- Three repos: `fieldserve-frontend`, `fieldserve-backend` (modular monolith: API and worker as two processes on one server, serving the built frontend; MCP servers in the same app), `fieldserve-ingestion` (batch job).
- Two stores: PostgreSQL (schemas `svc`, `app`, `kb`; `kb.chunks` holds text, vectors and full-text; RLS on), Azure Blob (files). AI: Microsoft Foundry. Safety: Prompt Shields + Content Safety.
- Graphs: Intake, Triage, Copilot, Finish and Settle. Agents change data only through MCP tools and the Tool Gateway.
- Learning: closed work order -> candidate case -> duplicate check -> automatic gates -> nightly regression test -> probation -> active. No human step.
- People are asked only for: money above the threshold, safety, the customer's review, and the engineer's own facts.
- Diagrams: `FieldServe_Architecture_v2.md` and `FieldServe_MVP_Fixes_Spec.md`.

## 5. Phase status
| Phase | Dates | Status | Gate result |
|---|---|---|---|
| Phase 0 (M1) | Sun 6 Dec night | In progress: backend built and tested (274 tests), frontend base, ingestion base, push and tag `phase0-v1` still open | Backend: all tests pass on a local PostgreSQL 16 with pgvector |
| Phase 1 | Mon 7 to Wed 9 Dec | Not started | |
| Phase 2 (Integration Day 1 on Sat 12 Dec) | Thu 10 to Sat 12 Dec | Not started | |
| Phase 3 (Integration Day 2 on Wed 16 Dec) | Sun 13 to Wed 16 Dec | Not started | |
| Phase 4 (freeze 12:00, demo) | Thu 17 to Sun 20 Dec | Not started | |
| Knowledge, RAG and learning (K1 to K12) | Fri 18 Dec | Done on the laptop with the fake AI (branch `feature/knowledge-rag-learning`) | Backend, ingestion, frontend and browser tests pass; see section 10 |

## 6. Task board
Status values: `To Do`, `In Progress`, `In Review`, `Done`, `Blocked`. **Only the owner changes the status of their own row.** Tier: A core flow, B important extras, C hardening. SP = story points.

| Task | Task title | Owner | Tier | SP | Planned day | Status | Done on |
|---|---|---|---|---|---|---|---|
| 101 | Provision Azure resource group (India regions): PostgreSQL Flexible Server 16 with... | M5 | A | 3 | Mon 7 Dec | To Do | |
| 151 | Product catalogue: 5 models, ~50 fault codes, root-cause catalogue with fixes, parts BOM | M5 | A | 2 | Mon 30 Nov | Done | |
| 152 | Installed base: 30 sites, 120 assets, contracts + response times, 3 depots, stock | M5 | A | 2 | Mon 30 Nov | Done | |
| 114 | RBAC dependency (customer, engineer, lead, admin) + cert lookup + admin user/cert APIs | M3 | A | 2 | Mon 7 Dec | In Review |  |
| 117 | Notifications table + SSE stream + “ticket done / approval needed / escalation” events | M3 | A | 2 | Mon 7 Dec | In Progress |  |
| 157a | Seed safety set: 10 unsafe + 5 benign prompts | M3 | A | 1 | Mon 7 Dec | Done | by 16 Dec 2026 (checked) |
| 171 | LangGraph state, Postgres checkpointer, agent_runs/agent_steps tracer, token cost meter | M3 | A | 2 | Mon 30 Nov | Done | |
| 158b | 30 scripted customer personas with slot truth | M2 | C | 1 | Mon 7 Dec | To Do | |
| 690 | Config service: typed schema with bounds, versioned values in the database, scopes... | M2 | A | 3 | Mon 7 Dec | In Progress |  |
| 691 | Move business values into config: cost threshold, SLA and approval timers, priority... | M2 | A | 2 | Mon 7 Dec | In Progress |  |
| 724 | Calculator tool set in the MCP layer: sum, multiply, percent, time-to-SLA; deterministic... | M2 | A | 1 | Mon 7 Dec | To Do | |
| 202 | My jobs list + ticket detail with visit pack (procedure, parts, tools, hours, priority... | M4 | A | 3 | Mon 7 Dec | To Do | |
| 204 | One Finish job wizard: notes -> AI log review -> request customer review (in-app alert) /... | M4 | A | 2 | Mon 7 Dec | To Do | |
| 402 | Upload widget: camera / gallery / file / drag-drop / paste, client resize, progress, retry | M4 | A | 2 | Mon 7 Dec | To Do | |
| 524 | Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS... | M1 | A | 2 | Mon 7 Dec | To Do | |
| 540 | Ingestion repo bootstrap: package layout, config, CLI (ingest run), lint + test CI, Fake... | M1 | A | 2 | Mon 7 Dec | In Review | |
| 541 | Source loader: read corpus from Blob / local folder, manifest per document (doc_id... | M1 | A | 2 | Mon 7 Dec | In Review | |
| 154 | 300 historical work orders generated from the root-cause catalogue | M5 | A | 2 | Tue 1 Dec | Done | |
| 156 | 60 labelled tickets with ground truth (+ ~10 error-screen photos, 8 above threshold) | M5 | A | 3 | Tue 1 Dec | Done | |
| 530 | Deployment design: environments, identity, Key Vault via managed identity, single-server... | M5 | A | 2 | Tue 8 Dec | To Do | |
| 116 | Postgres job queue (jobs table, FOR UPDATE SKIP LOCKED, retries, dead-letter) + worker... | M3 | A | 2 | Tue 8 Dec | Done | by 16 Dec 2026 (checked) |
| 185 | Engineer Copilot API: SSE endpoint, ticket scope check, session persistence | M3 | A | 1 | Tue 8 Dec | To Do | |
| 191 | structure_notes + draft_visit_log | M3 | A | 2 | Tue 8 Dec | In Progress | |
| 192 | engineer_review interrupt + confirm API (edit before close) | M3 | A | 2 | Tue 8 Dec | In Review | |
| 115 | Settings service: cost threshold (admin-only, audited, cached 60 s) | M2 | A | 1 | Tue 8 Dec | To Do | |
| 121 | svc schema + migrations + staged idempotent seed loader (catalogue + assets D2 am; WOs D2... | M2 | A | 3 | Tue 8 Dec | In Review |  |
| 122 | Mock SMS REST API: assets, history, contracts, stock, engineers, tickets, work orders | M2 | A | 3 | Tue 8 Dec | In Progress |  |
| 104 | Frontend CI: lint, type-check, test, npm build; publish the dist folder as a build... | M4 | A | 2 | Tue 8 Dec | To Do | |
| 205 | Mobile-first design system: 360 px → desktop layouts, 44 px touch targets, bottom nav... | M4 | A | 2 | Tue 8 Dec | To Do | |
| 212 | Approvals queue: draft work orders over the cost threshold (money only), cost breakdown... | M4 | A | 2 | Tue 8 Dec | To Do | |
| 730 | Separate entry and app shell per role (customer, engineer, lead, admin). No role cards... | M4 | A | 1 | Tue 8 Dec | To Do | |
| 542 | Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes | M1 | A | 3 | Tue 8 Dec | In Review | |
| 720 | pgvector migration: extension, kb.chunks (text, vector, tsvector, ACL columns), HNSW +... | M1 | A | 2 | Tue 8 Dec | In Review |  |
| 721 | RLS design note: DB roles (app, agent, worker, ingest, migrator), per-transaction... | M1 | A | 1 | Tue 8 Dec | In Review |  |
| 153 | Engineers (~15) with skills/certifications + demo users for all roles | M5 | A | 1 | Wed 2 Dec | Done | |
| 303 | svc.customer_contacts seed + customer-scoped read APIs (own assets / tickets only) | M5 | A | 2 | Wed 9 Dec | To Do | |
| 311 | Customer Intake graph: route_intent, identify_asset, dynamic slot filling with interrupts | M5 | A | 3 | Wed 9 Dec | To Do | |
| 602 | Environment and secrets matrix per repo (Key Vault references, .env.example, who can read... | M5 | A | 1 | Wed 9 Dec | To Do | |
| 124 | ticket.created webhook (HMAC-signed) → api receiver → enqueue triage job | M3 | A | 2 | Wed 9 Dec | In Progress | |
| 172 | Nodes: load_context, extract_signals (vision), parallel retrieval fan-out | M3 | A | 3 | Wed 9 Dec | To Do | |
| 725 | Estimate and priority node: model builds the estimate with working using tools +... | M3 | A | 2 | Wed 9 Dec | To Do | |
| 123 | Server-side threshold hard limit (409), optimistic versioning, Idempotency-Key on writes | M2 | A | 2 | Wed 9 Dec | In Progress |  |
| 141 | Tool Gateway module: schema, policy, idempotency, before snapshot (runs inside sms-mcp) | M2 | A | 2 | Wed 9 Dec | To Do | |
| 144 | Approvals: 144a create approval + due time (D3); 144b approve / reject (re-scope, hold... | M2 | A | 2 | Wed 9 Dec | To Do | |
| 158c | 30 Copilot record questions generated from seed data | M2 | C | 1 | Wed 9 Dec | To Do | |
| 528 | UX wireframes: customer chat, engineer screen, lead dashboard, admin (360 px first) | M4 | A | 3 | Wed 9 Dec | To Do | |
| 571 | Streaming hook (SSE) for chat, notifications and ticket status with reconnect and resume | M4 | A | 2 | Wed 9 Dec | To Do | |
| 729 | Notification bell + in-app alert banner for all roles (review request, approval needed... | M4 | A | 2 | Wed 9 Dec | To Do | |
| 165 | Ingestion repo: VectorStore interface + pgvector store (kb.chunks) + FakeVectorStore... | M1 | A | 2 | Wed 9 Dec | In Review | |
| 543 | Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL) | M1 | A | 2 | Wed 9 Dec | In Review | |
| 544 | Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake... | M1 | A | 2 | Wed 9 Dec | In Review | |
| 304 | svc.site_contacts + contact choice for the review request in Intake | M5 | A | 1 | Thu 10 Dec | To Do | |
| 314 | classify_severity (rules first, model explains) + confirm_summary + create_ticket via... | M5 | A | 2 | Thu 10 Dec | To Do | |
| 401 | Upload API & service: POST /uploads, magic-byte sniff, HEIC → JPEG, re-encode, strip... | M5 | C | 2 | Thu 10 Dec | Done | by 16 Dec 2026 (checked) |
| 611 | Design image memory + proof of work: storage, hashes, camera-only capture, QR check... | M5 | B | 1 | Thu 10 Dec | To Do | |
| 614 | Design privacy: data map (photos, location, contacts), consent, purpose, retention... | M5 | B | 1 | Thu 10 Dec | To Do | |
| 155 | Corpus: hand over the existing manuals, SOPs and bulletins to M1 (ingestion corpus... | M3 | A | 3 | Thu 10 Dec | To Do | |
| 175 | Estimate checker: Pydantic format check + Python maths and facts check (sums, prices... | M3 | A | 3 | Thu 10 Dec | To Do | |
| 176 | assign_engineer rule (skill, cert, depot distance, load) | M3 | A | 1 | Thu 10 Dec | In Review | |
| 103 | Backend CI/CD (no containers): ruff + pytest, build frontend, copy dist into the backend... | M2 | A | 3 | Thu 10 Dec | To Do | |
| 193 | Settle job: on review submitted or 48 h without review -> close WO, consume parts, asset... | M2 | A | 1 | Thu 10 Dec | To Do | |
| 331 | Customer review at job end: in-app notification + alert, stars + written review + "Is the... | M2 | A | 2 | Thu 10 Dec | To Do | |
| 332 | No review within 48 h -> work order closed (flagged "no review"); review says not fixed... | M2 | A | 1 | Thu 10 Dec | To Do | |
| 203 | Engineer Copilot chat UI: ticket context chip, streaming, photo via upload widget, record... | M4 | A | 3 | Thu 10 Dec | To Do | |
| 214 | Admin: users, certifications, customer contacts, cost threshold | M4 | A | 2 | Thu 10 Dec | To Do | |
| 316 | Live ticket status in chat (SSE): triaged, engineer assigned, in progress, done | M4 | A | 1 | Thu 10 Dec | To Do | |
| 697 | Runtime config endpoint consumed by the app: feature flags, languages, limits; no... | M4 | B | 1 | Thu 10 Dec | To Do | |
| 162 | Hybrid retrieval in PostgreSQL: one SQL for full-text rank + pgvector rank + ACL filter... | M1 | A | 3 | Thu 10 Dec | In Review |  |
| 164 | Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved... | M1 | A | 1 | Thu 10 Dec | In Progress |  |
| 545 | Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register... | M1 | A | 2 | Thu 10 Dec | In Review |  |
| 106 | OpenTelemetry → App Insights; dashboards for latency, errors, tokens; 5xx alert | M5 | C | 2 | Fri 11 Dec | To Do | |
| 529 | Evaluation design: metrics, labelled-ticket schema, acceptance thresholds, test matrix | M5 | B | 2 | Fri 11 Dec | To Do | |
| 603 | Release checklist, rollback steps and smoke tests for all three repos | M5 | B | 1 | Fri 11 Dec | To Do | |
| 667 | Held-out evaluation: 20 tickets and 20 questions written by real engineers (human input)... | M5 | B | 2 | Fri 11 Dec | To Do | |
| 170 | spec/states.yaml + transition engine + property tests (no dead ends, all reachable) | M3 | A | 2 | Fri 11 Dec | In Review | |
| 177 | threshold_router → create WO or draft + approval row via repository stub (real API wired... | M3 | A | 2 | Fri 11 Dec | In Review | |
| 178 | End-to-end: webhook → job → graph → WO on deployed dev | M3 | A | 1 | Fri 11 Dec | To Do | |
| 181 | Copilot safety_guard (Content Safety + rules + mini classifier) → refuse + escalation +... | M3 | A | 2 | Fri 11 Dec | To Do | |
| 001 | Foundry quota request + model and India-region check; confirm pgvector extension is... | M2 | C | 1 | Fri 11 Dec | To Do | |
| 142 | audit_log writer + inverse-operation registry for every write tool | M2 | A | 2 | Fri 11 Dec | To Do | |
| 391 | MCP client wrapper: allow-lists per graph, acting-as token minting, tracing | M2 | A | 2 | Fri 11 Dec | To Do | |
| 722 | RLS roles + per-transaction context in the DB layer + policies on kb tables and agent... | M2 | A | 2 | Fri 11 Dec | To Do | |
| 211 | Lead ticket board (priority, status, SLA risk filters) + Ticket 360 timeline view | M4 | A | 3 | Fri 11 Dec | To Do | |
| 315 | Customer chat UI: phone + email login, streaming chat, quick-reply chips, photo, summary... | M4 | A | 3 | Fri 11 Dec | To Do | |
| 403 | Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge — login, chat, upload... | M4 | B | 1 | Fri 11 Dec | To Do | |
| 182 | Copilot vision_extract for error-screen / label photos (attachment_id) | M1 | A | 1 | Fri 11 Dec | In Progress |  |
| 183 | Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source | M1 | A | 2 | Fri 11 Dec | In Review |  |
| 184 | Copilot cited_answer with [S#] citations + verifier + canary scan | M1 | A | 3 | Fri 11 Dec | In Progress |  |
| 221 | Eval harness: replay 60 tickets (40 dev / 20 hold-out) → diagnosis acc, hours MAE... | M5 | C | 3 | Sat 12 Dec | To Do | |
| 640 | Vision confidence + fault-code check against the catalogue; low confidence triggers an... | M5 | B | 2 | Sat 12 Dec | To Do | |
| 696 | No-hardcode checks in CI: flag business numbers and strings in policy modules, config... | M5 | C | 1 | Sat 12 Dec | To Do | |
| 723 | RLS leakage tests: customer sees only own rows, agent role cannot read other customers... | M5 | B | 1 | Sat 12 Dec | To Do | |
| 173 | diagnose + validate_evidence (structured output, ≤ 2 retries, needs_review path) | M3 | A | 3 | Sat 12 Dec | To Do | |
| 175b | Shared policy module: priority with customer safety flag, approval due times, computed... | M3 | A | 2 | Sat 12 Dec | In Progress | |
| 176b | Approval timers: due by priority, CRITICAL fast lane, escalation chain | M3 | A | 2 | Sat 12 Dec | In Review | |
| 392 | sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping mock-sms; Tool Gateway... | M2 | A | 3 | Sat 12 Dec | To Do | |
| 662 | Idempotent endpoints, conflict handling and resumable uploads for the offline queue | M2 | B | 2 | Sat 12 Dec | To Do | |
| 726 | Serve the built frontend from the backend (API under /api, SPA fallback) and CI step that... | M2 | A | 2 | Sat 12 Dec | To Do | |
| 660 | PWA service worker: offline shell, prefetch assigned jobs and visit packs, offline banner | M4 | B | 2 | Sat 12 Dec | To Do | |
| 661 | Local drafts for the Finish wizard + queued photo uploads and sends with background sync... | M4 | B | 3 | Sat 12 Dec | To Do | |
| 713 | Storage resilience: request persistent storage, quota guard, compression, crash-safe... | M4 | B | 2 | Sat 12 Dec | To Do | |
| 166 | Provider adapters (LLM, Embedder, VectorStore, Guard, Mailer, Blob) for Foundry + 10 s... | M1 | A | 3 | Sat 12 Dec | In Review |  |
| 546 | Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolved... | M1 | A | 2 | Sat 12 Dec | To Do | |
| 549 | ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in... | M1 | A | 1 | Sat 12 Dec | In Review | |
| 105 | [Phase 2] Infrastructure-as-code for the resources and a deployment guide for the app... | M5 | C | 3 | Sun 13 Dec | To Do | |
| 158 | Data generation note (method, seeds, validation checks) | M5 | C | 1 | Sun 13 Dec | To Do | |
| 222b | Runners: simulated customer, record-answer exact match, chat → ticket timer | M5 | C | 2 | Sun 13 Dec | To Do | |
| 312 | [Phase 2] Language mirroring (store original + English copy) | M5 | B | 1 | Sun 13 Dec | To Do | |
| 118 | Ticket 360 timeline API: ticket_events + agent_steps + chat + audit merged by trace_id | M3 | A | 3 | Sun 13 Dec | In Progress | |
| 187 | action_proposals + confirm endpoint (Copilot proposes start visit / open Finish wizard /... | M3 | A | 1 | Sun 13 Dec | To Do | |
| 301 | Customer login with the registered phone number + email (matched to admin-registered... | M3 | A | 3 | Sun 13 Dec | To Do | |
| 143 | Undo endpoint with version-conflict detection; undo is itself audited | M2 | B | 3 | Sun 13 Dec | To Do | |
| 174 | build_visit_pack + check_spares (nearest depot with stock) | M2 | A | 2 | Sun 13 Dec | To Do | |
| 694 | Policy rules as data (rule format + evaluator) and the safety taxonomy as data; used by... | M2 | B | 2 | Sun 13 Dec | To Do | |
| 215 | [Phase 2] Metric tiles read the latest eval-run JSON | M4 | B | 1 | Sun 13 Dec | To Do | |
| 645 | After-photo capture in the app only (no gallery) + QR / serial scan that must match the... | M4 | B | 3 | Sun 13 Dec | To Do | |
| 712 | Sync engine: connectivity detection, exponential backoff with jitter, resumable chunked... | M4 | B | 3 | Sun 13 Dec | To Do | |
| 393 | knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry | M1 | A | 2 | Sun 13 Dec | In Review |  |
| 523 | Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and... | M1 | A | 2 | Sun 13 Dec | In Progress |  |
| 727 | Backend upload API (admin and lead only): store file in Blob, register document, enqueue... | M1 | A | 2 | Sun 13 Dec | In Review |  |
| 302 | Session resume: latest chat thread + open-ticket summary on login | M5 | C | 2 | Mon 14 Dec | To Do | |
| 313 | [Phase 2] Duplicate check (same asset, open, same fault; semantic match = stretch) →... | M5 | B | 2 | Mon 14 Dec | To Do | |
| 381 | Semantic duplicate detection + customer FAQ answers from public docs only | M5 | B | 3 | Mon 14 Dec | To Do | |
| 157 | Eval sets: 40 on-site Q&A with gold sections, 30 leakage, 25 unsafe + 15 benign-safety... | M3 | C | 2 | Mon 14 Dec | To Do | |
| 186 | Copilot job intents: route_intent, list_my_jobs / get_ticket / get_work_order / visit... | M3 | A | 2 | Mon 14 Dec | To Do | |
| 194 | Settle: a closed work order creates a CANDIDATE KB entry. Automatic gates decide (no lead... | M3 | C | 2 | Mon 14 Dec | To Do | |
| 610 | Design self-healing: failure signals, attribution rule (count a failure only if the... | M3 | B | 1 | Mon 14 Dec | To Do | |
| 526 | Tool Gateway design: scopes, policy, inverse-operation table, idempotency keys, undo rules | M2 | B | 1 | Mon 14 Dec | To Do | |
| 552 | retrieval_logs writer + KB admin APIs (document list, status, ingestion run status) | M2 | B | 1 | Mon 14 Dec | To Do | |
| 673 | Service-system client port + written contract so the mock can be swapped for the real... | M2 | B | 2 | Mon 14 Dec | To Do | |
| 711 | Sync API: batch apply, state-machine validation, superseded responses, server time... | M2 | B | 3 | Mon 14 Dec | To Do | |
| 334 | Review form data on Ticket 360: rating, remark, fixed yes/no (the form itself is FSA-647) | M4 | B | 1 | Mon 14 Dec | To Do | |
| 582 | Frontend tests: component tests + Playwright end-to-end for customer chat, engineer... | M4 | B | 3 | Mon 14 Dec | To Do | |
| 728 | Knowledge upload page (admin and lead only): pick files, upload, see ingestion status and... | M4 | B | 3 | Mon 14 Dec | To Do | |
| 522 | Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF)... | M1 | B | 2 | Mon 14 Dec | In Review |  |
| 550 | Query rewrite + embed query + same-SQL filter for active documents and role access (RLS... | M1 | A | 2 | Mon 14 Dec | In Review |  |
| 560 | Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks it... | M1 | B | 1 | Mon 14 Dec | In Progress |  |
| 612 | Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow... | M1 | B | 1 | Mon 14 Dec | In Review |  |
| 107 | Server hardening: HTTPS + reverse proxy, open ports, auto-restart of API and worker, CORS... | M5 | C | 2 | Tue 15 Dec | To Do | |
| 233 | README, runbook, deployed URLs, credentials handover | M5 | B | 1 | Tue 15 Dec | To Do | |
| 371 | Network lock-down: PostgreSQL, Blob and Key Vault reachable only from the app server... | M5 | C | 3 | Tue 15 Dec | To Do | |
| 395 | MCP contract tests (pytest over HTTP) + MCP Inspector checklist + scope tests | M5 | C | 1 | Tue 15 Dec | To Do | |
| 118b | Outbox with 60 s grace + correction notices on undo | M3 | C | 1 | Tue 15 Dec | To Do | |
| 222 | Runners: Q&A + citation correctness, leakage, unsafe refusal + false-refusal | M3 | C | 2 | Tue 15 Dec | To Do | |
| 321 | Engineer availability calendar API (slots, leave) | M3 | B | 2 | Tue 15 Dec | To Do | |
| 665 | High-voltage safety: tag critical procedures in the corpus; Copilot shows the official... | M3 | B | 2 | Tue 15 Dec | To Do | |
| 396 | [Phase 2] Reservation lifecycle: stock_reservations, reserve / release / consume +... | M2 | B | 2 | Tue 15 Dec | To Do | |
| 620 | Migration: recommendations, recommendation_outcomes, lessons, images, consents... | M2 | B | 2 | Tue 15 Dec | To Do | |
| 655 | Consent records and privacy notice versions (what, why, how long) stored per user | M2 | B | 2 | Tue 15 Dec | To Do | |
| 674 | MCP deploy-mode flag (servers can run standalone) + test that no write can bypass the... | M2 | B | 1 | Tue 15 Dec | To Do | |
| 213 | Escalations inbox + audit log view with Undo | M4 | B | 2 | Tue 15 Dec | To Do | |
| 363 | Customer phone + email registered by admin (this is the login identity), contact... | M4 | B | 2 | Tue 15 Dec | To Do | |
| 648 | Finish wizard step: "fix did not work" form with the required fields | M4 | B | 2 | Tue 15 Dec | To Do | |
| 657 | Consent line and privacy notice in upload and location permission flow | M4 | B | 1 | Tue 15 Dec | To Do | |
| 561 | Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix... | M1 | B | 2 | Tue 15 Dec | In Review |  |
| 562 | Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same... | M1 | B | 1 | Tue 15 Dec | In Review |  |
| 563 | Semantic near-duplicate check: embed the case, search resolved cases of the same model +... | M1 | B | 2 | Tue 15 Dec | In Progress |  |
| 564 | Duplicate outcome: do not ingest; link the work order to the existing entry and raise its... | M1 | B | 1 | Tue 15 Dec | In Review |  |
| 223 | Tuning loop with agent owners; freeze prompts; final run | M5 | C | 2 | Wed 16 Dec | To Do | |
| 641 | Private Blob storage by ticket, SHA-256 + perceptual hash, short-lived links | M5 | B | 2 | Wed 16 Dec | To Do | |
| 642 | Reuse and anomaly detection: same photo on another ticket, capture far from the site... | M5 | B | 2 | Wed 16 Dec | To Do | |
| 715 | Late-synced photos: use claimed and server time together, lower trust automatically... | M5 | C | 1 | Wed 16 Dec | To Do | |
| 322 | Candidate filter + scoring engine | M3 | B | 2 | Wed 16 Dec | To Do | |
| 394 | [Optional, cut first] MCP Toolbox: read-only tools.yaml, read-only role, safe views... | M3 | C | 1 | Wed 16 Dec | To Do | |
| 622 | Failure capture API: engineer "fix did not work" with required fields (followed the... | M3 | B | 2 | Wed 16 Dec | In Review | |
| 669 | Language detect + reply in the same language (English, Hindi, Marathi) in Intake and... | M3 | B | 2 | Wed 16 Dec | To Do | |
| 626 | Policy engine: money, safety and legal decisions go to a named human; every learning... | M2 | B | 3 | Wed 16 Dec | To Do | |
| 627 | Weekly transparency report (read-only, no action needed) and the exception queue for... | M2 | C | 1 | Wed 16 Dec | To Do | |
| 670 | Cost guard: per-ticket and daily budget, automatic switch to the mini model, alert when... | M2 | C | 2 | Wed 16 Dec | To Do | |
| 701 | Candidate state: a new case or lesson is not retrievable until the automatic gates pass... | M2 | B | 1 | Wed 16 Dec | To Do | |
| 168 | retrieval_logs + KB admin page (documents, status, re-ingest button); the upload page is... | M4 | B | 2 | Wed 16 Dec | To Do | |
| 382 | Bot analytics: drop-off per slot, completion time, CSAT trend | M4 | B | 2 | Wed 16 Dec | To Do | |
| 566 | Continuous-ingestion tests: same case twice ingests once, reworded case is not ingested... | M4 | C | 2 | Wed 16 Dec | To Do | |
| 572 | Recommendation card on ticket detail: earlier fix, parts and how many times the same... | M4 | B | 1 | Wed 16 Dec | To Do | |
| 547 | Incremental re-ingest: only changed documents (content hash), single-document mode used... | M1 | B | 1 | Wed 16 Dec | In Review | |
| 630 | Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top 2... | M1 | B | 2 | Wed 16 Dec | In Review |  |
| 631 | Fast path tier 2: one vector search over active (gate-passed) resolved cases only... | M1 | B | 2 | Wed 16 Dec | In Review |  |
| 676 | Acceptance criteria with the manager: measurable targets (diagnosis accuracy on the... | M1 | B | 1 | Wed 16 Dec | To Do | |
| 224 | Evaluation report (metrics, failure analysis, cost per ticket) | M5 | C | 2 | Thu 17 Dec | To Do | |
| 351 | P2 eval: assignment rule tests, login security tests, chatbot regression set | M5 | C | 2 | Thu 17 Dec | To Do | |
| 702 | Regression gate (nightly): replay the evaluation and replay sets with candidates on and... | M5 | C | 3 | Thu 17 Dec | To Do | |
| 527 | LangGraph design: Triage, Intake, Copilot, Finish / Settle - state, nodes, interrupts... | M3 | B | 2 | Thu 17 Dec | To Do | |
| 634 | Wire fast path into Triage and Copilot: show as a suggestion with stats, never auto-apply | M3 | B | 1 | Thu 17 Dec | To Do | |
| 692 | Versioned prompt store with variants (A/B) and a loader used by every graph; prompts... | M3 | B | 2 | Thu 17 Dec | To Do | |
| 693 | Data-driven graph wiring: tool allow-lists, routing rules and the state machine loaded... | M3 | B | 2 | Thu 17 Dec | To Do | |
| 362 | Entra ID SSO for staff roles (engineer, lead, admin) | M2 | B | 2 | Thu 17 Dec | To Do | |
| 604 | Deploy backend + built frontend to the app server: api, worker, mock-sms; smoke test | M2 | B | 1 | Thu 17 Dec | To Do | |
| 646 | Proof enforcement in Finish: after photo required, tamper and EXIF checks, lead-only... | M2 | B | 2 | Thu 17 Dec | To Do | |
| 656 | Retention job (12 months) and erasure on request: photo, index entry, rows; automated and... | M2 | B | 2 | Thu 17 Dec | To Do | |
| 324 | Engineer UI: offers inbox + Kanban (To-do, In progress, Review, Done) | M4 | B | 3 | Thu 17 Dec | To Do | |
| 605 | Frontend smoke test on the single server: open customer, engineer, lead and admin screens... | M4 | B | 1 | Thu 17 Dec | To Do | |
| 647 | Customer proof and review screen: before and after photos, parts used, engineer name... | M4 | B | 2 | Thu 17 Dec | To Do | |
| 682 | Offline tests: draft survives reload, queue syncs, duplicate send does not duplicate | M4 | C | 1 | Thu 17 Dec | To Do | |
| 194b | Settle to ingestion path: publish a gate-passed KB entry: embed + insert into pgvector... | M1 | C | 1 | Thu 17 Dec | In Progress |  |
| 624 | reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied... | M1 | B | 2 | Thu 17 Dec | In Review |  |
| 625 | Entry scoring: success / failure counts, caution flag after 1 attributed failure... | M1 | B | 2 | Thu 17 Dec | In Review |  |
| 628 | Retrieval returns worked AND failed cases and exposes an "already tried" block to the... | M1 | B | 1 | Thu 17 Dec | In Review |  |
| 677 | Acceptance report: one command computes every agreed target from the eval harness | M5 | C | 2 | Fri 18 Dec | To Do | |
| 700 | Automatic gates for learning (no human): evidence gate, safety classifier... | M5 | B | 2 | Fri 18 Dec | To Do | |
| 714 | Chaos tests: network flapping, app killed mid-upload, duplicate sends, clock skew... | M5 | C | 2 | Fri 18 Dec | To Do | |
| 420 | [Phase 2] Open-source fallbacks: Ollama LLM + embedder, Llama Guard (pgvector already... | M3 | C | 3 | Fri 18 Dec | To Do | |
| 606 | Release config for the graphs: checkpointer tables migrated, MCP allow-lists and prompts... | M3 | B | 1 | Fri 18 Dec | To Do | |
| 621 | record_recommendation: save which KB entry, which tier and which fix was shown, for every... | M3 | B | 2 | Fri 18 Dec | To Do | |
| 629 | Triage and Copilot prompts use "already tried, did not work" and propose a refined fix | M3 | B | 1 | Fri 18 Dec | To Do | |
| 343 | Log retention + PII redaction in prompts/logs | M2 | C | 2 | Fri 18 Dec | To Do | |
| 580 | Backend unit + integration test baseline (auth, RBAC, mock service system, Tool Gateway... | M2 | B | 2 | Fri 18 Dec | To Do | |
| 623 | Repeat-fault detector + reopen signal; attribution rule decides whether a signal counts... | M2 | B | 2 | Fri 18 Dec | To Do | |
| 684 | Privacy tests: erasure, retention, consent missing, location access log | M2 | B | 1 | Fri 18 Dec | To Do | |
| 232 | Demo script (starts in the customer chat), 3 scenarios, two rehearsals | M4 | C | 2 | Fri 18 Dec | To Do | |
| 342 | Admin panel: users/roles, customer session trace (bot → agent → engineer) | M4 | B | 3 | Fri 18 Dec | To Do | |
| 710 | Deterministic conflict rules: notes, photos, chats and failure reports are append-only... | M4 | B | 2 | Fri 18 Dec | To Do | |
| 600 | Ingestion repo packaging: Python package + ingest_run entry point; CI test and publish... | M1 | B | 2 | Fri 18 Dec | In Review | |
| 632 | Staleness: cases store source document versions; a changed document marks them stale... | M1 | B | 2 | Fri 18 Dec | In Review |  |
| 633 | Shadow mode: run full RAG in the background for fast-path hits, compare and log... | M1 | B | 2 | Fri 18 Dec | In Review |  |
| 583 | End-to-end scenario tests across all three repos: chat to ticket, triage, engineer visit... | M5 | B | 2 | Sat 19 Dec | To Do | |
| 671 | Nightly automation: eval run, stale-case revalidation, retention, audit digest, cost... | M5 | C | 3 | Sat 19 Dec | To Do | |
| 678 | Dashboards for the new features: fast-path hits and shadow disagreement, duplicate rate... | M5 | C | 2 | Sat 19 Dec | To Do | |
| 323 | Offers: accept / reject with reason, 30-min timeout, reassign, escalate after 3 | M3 | B | 3 | Sat 19 Dec | In Review | |
| 581 | Graph tests with Fake LLM: Triage, Finish / Settle paths, interrupts and retries | M3 | B | 2 | Sat 19 Dec | To Do | |
| 666 | Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from a taxonomy; red-team... | M3 | B | 2 | Sat 19 Dec | To Do | |
| 352 | Load test (Locust) on the single server; record limits and the safe user count | M2 | C | 2 | Sat 19 Dec | To Do | |
| 353 | Security review: OWASP ASVS L1 checklist, upload checks, rate limits | M2 | C | 2 | Sat 19 Dec | To Do | |
| 635 | Calibrate duplicate threshold on auto-generated labelled pairs, start strict, ambiguous... | M2 | B | 2 | Sat 19 Dec | To Do | |
| 354 | Phase 2 deploy to the app server, demo, retro | M4 | C | 2 | Sat 19 Dec | To Do | |
| 573 | Accessibility + performance pass on mobile (Lighthouse mobile score at least 90, 44 px... | M4 | C | 1 | Sat 19 Dec | To Do | |
| 650 | Lead exception queue (money, safety, legal, proof flags only) + read-only learning... | M4 | B | 3 | Sat 19 Dec | To Do | |
| 548 | Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fake... | M1 | B | 2 | Sat 19 Dec | In Review | |
| 601 | Run the initial bulk ingestion on the deployed environment and smoke-test retrieval | M1 | B | 1 | Sat 19 Dec | To Do | |
| 672 | Contract tests: kb.chunks table contract and chunk id checked in both the ingestion and... | M1 | C | 1 | Sat 19 Dec | In Review | |
| 698 | Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the... | M1 | B | 2 | Sat 19 Dec | In Progress |  |
| 341 | In-app notifications and alerts only (no email, no SMS); manager "job done" alerts | M3 | B | 2 | Sun 20 Dec | To Do | |
| 668 | Multilingual eval set (Hindi, Marathi, Hinglish) and checks | M3 | C | 1 | Sun 20 Dec | To Do | |
| 680 | Self-healing simulation: scripted failed fix leads to a lesson, probation, and a... | M3 | C | 2 | Sun 20 Dec | To Do | |
| 681 | Fast-path tests: wrong-fault-code case, stale case, failed case blocked, shadow... | M4 | C | 2 | Sun 20 Dec | To Do | |
| 683 | Proof tests: blurry photo, reused photo, wrong QR, far-away location | M4 | C | 2 | Sun 20 Dec | To Do | |
| 163 | Section viewer API (ACL-checked) behind citation chips | M1 | B | 1 | Sun 20 Dec | In Review |  |
| 565 | Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix... | M1 | B | 2 | Sun 20 Dec | In Progress |  |
| 643 | Index gate-passed image cases (caption + text embedding, doc_type image_case) and... | M1 | B | 2 | Sun 20 Dec | In Progress |  |

## 7. Contracts and versions
| ID | Contract | File | Version | Owner | Last change |
|---|---|---|---|---|---|
| C1 | API | `contracts/openapi/fieldserve.v1.yaml` | 1.0.0 | M1 then M2 | Phase 0 |
| C2 | Knowledge table contract (`kb.chunks`) | `contracts/kb_chunks.md` + migration | 1.0.0 | M1 | Phase 0 |
| C3 | MCP tool schemas | `contracts/mcp/*.json` | 1.0.0 | M2 (sms), M1 (knowledge) | Phase 0 |
| C4 | Ticket states | `spec/states.yaml` | 1.0.0 | M3 | Phase 0 |
| C5 | Config registry | `config/registry.yaml` | 1.0.0 | M2 | Phase 0 |
| C6 | DB migrations | `app/db/migrations/` | revision 0013 | table owners | 18 Dec (0013: Copilot answer tier) |
| C7 | Fixtures | `fixtures/*.json` | 1.0.0 | M5 | Phase 0 |
| C8 | Ports | `app/providers/*/interface.py` | 1.1.0 | M1 | 18 Dec (new `reranker` slot, D-169) |
| C9 | Jobs and webhooks | `contracts/jobs.yaml` | 1.0.0 | M3 | Phase 0 |

## 8. Environments and resources (M1 fills in Phase 0, M5 completes on Day 1)
| Item | Name or URL | Created by | Date |
|---|---|---|---|
| Azure subscription and resource group | | | |
| PostgreSQL server and database (shared) | | | |
| DB roles (app, agent, worker, ingest, migrator) and `vector` extension enabled | | | |
| Foundation version tag (starts at `phase0-v1`) | | | |
| Blob storage account and containers | | | |
| Microsoft Foundry project and deployments (chat, mini, vision, embeddings) | | | |
| App server (VM or other native host; target open) and HTTPS name | | | |
| Content Safety and Prompt Shields | | | |
| Shared dev backend URL | | | |
| Shared dev frontend URL | | | |
| GitHub repos and team channel | | | |
| Where secrets are kept and how to ask for them | | | |

## 9. Rules (short)
Part 2 and Part 7 of the master plan. No shell scripts. One branch per task. Every pull request is reviewed by someone else. Contracts change only by the contract rule. Never commit secrets.

## 10. Integration results
| Date | Run | Step | Result (pass / fail / not yet) | Owner of fix | Notes |
|---|---|---|---|---|---|
| Sat 12 Dec | Integration 1 | | | | |
| Wed 16 Dec | Integration 2 | | | | |
| Sun 20 Dec | Rehearsal | | | | |
| Fri 18 Dec | K1 to K12 local run | Backend, ingestion, frontend, browser journey | pass | M1 | Fake AI only. Retrieval on the real corpus: right document in top 3 85% (rules reranker), top 8 90%. Azure not tested. |

## 11. Blockers and bugs
| ID | Date raised | Raised by | Blocked task | Needs what, from whom | Needed by | Status | Solved on |
|---|---|---|---|---|---|---|---|

## 12. Open questions
| ID | Question | Asked by | Answer from M1 | Date |
|---|---|---|---|---|

## 13. How to update this file
1. **Who:** each person edits only their own rows (status, done date) and their own blockers. M1 edits everything else.
2. **When:** at 18:30 every day, and straight after any change in section 3, 7 or 8.
3. **How:** small pull request to `team/SSOT.md`. Title: `SSOT: <what changed>`. One approval.
4. **Every change** to section 3 (decisions) or 7 (contracts) also gets a line in `DECISIONS.md` or `CONTRACT_LOG.md`.
5. If something here is wrong, fix it. Do not leave it for later.
