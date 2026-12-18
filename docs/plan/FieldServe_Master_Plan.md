# FieldServe AI: Master Plan, Contracts, Guides and Logs

**Version 2.0, written Sun 6 Dec 2026. Owner: M1 Siddharaj. Deadline: Sun 20 Dec 2026.**
Phase 0 (M1 alone) is tonight, Sun 6 Dec. Everyone else starts **Mon 7 Dec**. Only M2 Gauri finished Day 1 tasks (113, 392a, 613) in the old plan; nobody else has started.

## How to use this file
1. M1: read Part 9 (open questions) first. Answer them. Then start Phase 0 (Part 4).
2. Team: read Parts 1, 2, 6 and 7. Then read **your own guide** (Parts 10 to 14).
3. Everyone: the live copies of the Single Source of Truth (Part 15) and the Change Log (Part 16) go into the repos. This master file is a snapshot. After Phase 0 the repo copies win.

## The honest numbers
| Item | Value |
|---|---|
| Tasks in scope (after removing finished planning tasks and the ones Phase 0 covers) | 238 tasks, 453 SP |
| Time available after Phase 0 | 14 working days: Mon 7 Dec to Sun 20 Dec |
| Capacity used in this plan | 7 SP per person per day (M1: 6, because M1 also reviews and decides) |
| Scope that fits by 20 Dec | **453 of 453 SP (100 %)**. 10 low-value tasks are set aside as stretch (cut first) |
| Last task lands on | Day 14 = Sun 20 Dec |
| **Core flow (Tier A)** | 93 tasks, 191 SP. **Lands first.** |
| Important extras (Tier B: learning, proof of work, offline, config extras) | 100 tasks, 181 SP. all land by 20 Dec |
| Hardening and extras (Tier C: tests, load, security, Phase 2) | 45 tasks, 81 SP. all land by 20 Dec |

You said: finish everything by Sun 20 Dec, working all 14 days. Tasks are ordered so the **end-to-end demo flow is finished first (Tier A)**. Load is almost full (M1 83 of 84 SP, M3 97 of 98). If anyone slips, the stretch list (Part 8) and the cut order tell us what to drop first.

## Decisions still needed from M1 (short list)
These do not block Phase 0. The default in brackets is used until you change it. Full list is in Part 9.
1. **Customer login.** Phone number + email matched to admin-registered contacts. No OTP, no email, no SMS. [Default: as written. Open: whether a password is added later, see Part 9 Q1.]
2. **Shared database rules** (Part 3.4). Five people share one database. [Default: the rules in Part 3.4.]
3. **Privacy tasks.** You dropped the legal and HR review. Do the consent records and the 12-month retention job (FSA-655, 656, 657, 684) stay? [Default: they stay, as Tier B.]
4. **Azure resources.** Do Postgres (with pgvector allowed), Blob, Foundry, Content Safety and the app server already exist? [Default: M1 creates Postgres and Blob tonight; M5 does the rest on Day 1.]
5. **Corpus.** When do the manuals, SOPs and bulletins reach M1? [Default: before Day 2.]
6. **Weekend work.** 13 Dec and 20 Dec are Sundays. [Default: everyone works all 14 days.]
7. **Open stack choices (new).** Embedding model and size; RLS scope; where the calculator tool lives; hosting target (VM or other native service); how the upload page triggers ingestion. Defaults are in Part 9.

---

# Part 1. Project summary and decisions

## 1.1 What we build
- **FieldServe AI** is a field-service and work-order agent. We demo it end to end.
- **Customer:** chats with a bot, a ticket is created, sees before and after photos, writes a star rating and review in the app; that closes the job.
- **Triage graph:** classifies the ticket, finds the asset, creates the work order, asks for approval when the cost is over the threshold.
- **Engineer Copilot:** answers from the knowledge base with citations. Shows official safety procedures as written.
- **Finish and Settle graph:** engineer notes and photos, customer review in the app (or 48 hours with no review), close the work order.
- **Learning:** a closed work order becomes a candidate case. Duplicates are linked, never ingested twice. Self-healing and the fast path run with no human step.
- **Offline:** the engineer's app queues work and syncs by fixed rules.
- **Dynamic:** every business value, prompt and rule is configuration. Mocks sit behind ports.

## 1.2 Roles and who owns what
| Person | Owns | Why |
|---|---|---|
| M1 Siddharaj (lead) | Phase 0, the contracts, **ingestion repo, retrieval, learning, self-healing logic**, the SSOT | Lead and integrator |
| M2 Gauri | Core backend: auth, settings and config service, mock service system, Tool Gateway, MCP servers, approvals, Settle, sync API | Per tracker v6 |
| M3 Fatema | LangGraph graphs (Triage, Copilot, Finish), ticket state machine, job queue, offers, notifications, safety checks | Per tracker v6 |
| M4 Priyanshu | **The whole frontend:** customer, engineer, lead and admin screens, PWA, offline | Your decision |
| M5 Deepali | Data and seeds, Intake graph, uploads and images, evaluation, Azure and CI, observability | Per tracker v6 |

Ownership follows the tracker v6 task owners. Nobody is split by module beyond that.

## 1.3 Decisions already made (copied to the Decision Log, Part 16)
| ID | Decision |
|---|---|
| D-001 | Deadline is **20 Dec 2026** (moved from 6 Dec). All scope stays except the stretch list. |
| D-002 | Phase 0 is built by M1 alone on Sun 6 Dec night. Others start Mon 7 Dec. |
| D-003 | M4 owns the whole frontend (customer, engineer, lead, admin). |
| D-004 | Tasks stay with the tracker v6 owners. No module split. |
| D-005 | M1 owns ingestion and retrieval. Frontend and backend come first. Ingestion code starts on Day 1. |
| D-006 | Shell scripting only for CI and deployment, as little as possible. Everything else runs through Python or Node. |
| D-007 | CI is GitHub Actions. Every push is reviewed by another teammate. |
| D-008 | **One shared Azure Database for PostgreSQL, one database, used by all five.** |
| D-009 | **Replaced.** One PostgreSQL holds app data and the knowledge base (pgvector + full-text search). No separate vector database. Images live in Blob. |
| D-010 | Python 3.12 and Node 22 LTS. Lock files pinned. |
| D-011 | Tests: pytest (backend), Vitest with React Testing Library (frontend), Playwright (one end-to-end suite). |
| D-012 | Evaluation uses synthetic data. The 5 to 6 teammates act as the real engineers. |
| D-013 | **Replaced by D-023.** |
| D-023 | No Azure Communication Services, no SMTP, no OTP, no SMS. Customer gets an in-app notification and alert, writes stars + review + "Is the problem fixed?" and submits. Yes closes the job, No reopens it. No review in 48 hours closes the job. Customer login uses the registered phone number + email. Each role has its own separate entry in the frontend (no role cards). |
| D-014 | Legal and HR review of location and retention is out of scope. |
| D-015 | The manuals, SOPs and bulletins already exist. Details come later. |
| D-016 | M1 owns the Single Source of Truth. Integration days: Sat 12 Dec, Wed 16 Dec. Freeze and demo: Sun 20 Dec. |
| D-018 | Phase 0 is built change-proof for **this project only** (no template for other projects). Foundation and domain layers, extension points, six change drills (Part 4.7). Foundation changes need M1. |
| D-017 | No Docker on laptops and **no containers anywhere** (cost). Real Azure services (shared) replace local ones. |
| D-019 | Stack: React + TypeScript, Python + FastAPI, Azure PostgreSQL, pgvector, PostgreSQL full-text search, Microsoft Foundry (LLM + embeddings), Prompt Shields + Content Safety, RBAC + RLS, Blob. Every service sits behind an adapter so it can be swapped. |
| D-020 | Estimates: the model produces the estimate with working; Pydantic and Python check it; errors go back to the model (max 2 retries); then a draft needing review. Calculator tool added. Approved by TPM. |
| D-021 | No containers. `npm build` output is copied into the backend and served from one server (VM or other native host, target not fixed). Static Web Apps removed. |
| D-022 | Ingestion has a simple upload page in the main web app, admin and lead only. |

---

# Part 2. Rules for everyone

## 2.1 MVP rule
- Build the smallest thing that works end to end. No tuning, no production hardening, no clever code.
- Every file must be readable by a teammate in 5 minutes. Add a short comment on **why**, not what.
- Each module has a README with: what it does, how to run it, how to test it.

## 2.2 No shell scripting
- **Do not write** `.sh`, `.bat`, `.ps1` files or a Makefile. Do not suggest them.
- Typing a tool command in your terminal is fine (`pip`, `npm`, `pytest`, `alembic`, `git`). Writing a script that chains commands is not.
- Anything repeatable is a **Python or Node program** in the repo (for example `scripts/seed_demo.py`).
- The only allowed shell is inside `.github/workflows/*.yml` for CI and deployment. Keep each `run:` line to one tool call.

## 2.3 Versions and tools
| Item | Value |
|---|---|
| Python | 3.12 |
| Node | 22 LTS |
| Backend | FastAPI, LangGraph, Alembic, pytest, ruff |
| Frontend | React, TypeScript, Vite, Vitest, React Testing Library, Playwright |
| Dependencies | Pin every version. Commit the lock file. Add a package only with M1 approval (log it in the Decision Log). |

## 2.4 Git rules
- `main` is protected. Nobody pushes to `main` directly (after Phase 0).
- One branch per task: `feature/FSA-123-short-name`.
- One pull request per task. Keep it under one day of work.
- **Every pull request needs one approval from a teammate who is not the author.** Reviewer replies within 2 hours.
- Contract and migration pull requests also need M1 (Part 6).
- Commit message: `FSA-123: what changed` (one line).
- Never force-push `main`. Never commit secrets, `.env`, keys or real customer data.

## 2.5 Done means
A task is Done only when: code merged to `main`, CI green, its done check (in your guide) passes, README or docs updated if needed, Change Log entry written, SSOT status set to Done.

---

# Part 3. Data stores and data model

## 3.1 Two stores: PostgreSQL (app data and knowledge) and Blob (files)
```mermaid
flowchart LR
    APP["Backend API + worker"] -->|"relational rows only"| PG[("PostgreSQL<br/>one shared database<br/>schemas svc, app, kb<br/>pgvector + full-text + RLS")]
    APP -->|"private files, short-lived links"| BLOB[("Azure Blob<br/>customer and proof photos<br/>source documents")]
    ING["Ingestion repo<br/>(batch job)"] -->|"kb.* rows and vectors"| PG
    ING -->|"read corpus"| BLOB
    PG -.->|"ids only: blob_path"| BLOB
    class APP,ING svc
    class PG,BLOB data

    classDef ui fill:#d5f5f3,stroke:#0f766e,color:#000
    classDef svc fill:#dbeafe,stroke:#1d4ed8,color:#000
    classDef wf fill:#ede9fe,stroke:#6d28d9,color:#000
    classDef llm fill:#fce7f3,stroke:#be185d,color:#000
    classDef tool fill:#ffedd5,stroke:#c2410c,color:#000
    classDef data fill:#e0e7ff,stroke:#3730a3,color:#000
    classDef job fill:#dcfce7,stroke:#15803d,color:#000
    classDef sec fill:#fee2e2,stroke:#b91c1c,color:#000
    classDef human fill:#fef9c3,stroke:#a16207,color:#000
    classDef obs fill:#f3f4f6,stroke:#4b5563,color:#000
```

| Store | Holds | Never holds |
|---|---|---|
| **PostgreSQL** (one shared database) | App data (users, tickets, work orders, approvals, chat, audit, config, jobs, cases, lessons) **and** the knowledge base: `kb.documents` and `kb.chunks` (chunk text, vector, full-text column, ACL fields) | Image bytes |
| **Azure Blob** | Original documents, customer photos, proof photos | Anything searchable or relational |

**How they connect:** by ids and paths. `kb.chunks` rows point to `kb.documents`. Rows that refer to files store the `blob_path`. Search runs in **one SQL**: full-text rank + vector rank + access filter, then rank fusion (RRF) in code. **Row level security (RLS)** on the tables is a second guard: even if code forgets a filter, the database hides rows the caller may not see.

## 3.2 Schemas and the end-to-end data model (proposed v0, M1 reviews while writing the Phase 0 migration)
- Three schemas: `svc` (the mock service system, the system of record for tickets and work orders), `app` (the application), `kb` (knowledge metadata).
- Foreign keys **inside** a schema. **No foreign keys across schemas.** Cross-schema links are plain ids, checked in code and by a test.
- Migrations use Alembic, one linear chain.
- Column names below are the key ones only. M1 completes them in the migration.

### svc schema: the mock service system (seeded, changed only through the Tool Gateway)
| Table | Key columns | Links to | Built by |
|---|---|---|---|
| `svc.product_models` | model_id, name, family | | M5 seeds |
| `svc.fault_codes` | fault_id, model_id, code, title, severity | product_models | M5 |
| `svc.root_causes` | root_cause_id, fault_id, description, typical_fix, typical_hours | fault_codes | M5 |
| `svc.parts`, `svc.fault_parts` | part_id, part_no, name, unit_cost; (fault_id, part_id) | fault_codes | M5 |
| `svc.depots`, `svc.stock` | depot_id, city, lat, lon; (depot_id, part_id, qty) | parts | M2 |
| `svc.customers`, `svc.sites` | customer_id, name; site_id, customer_id, address, lat, lon | customers | M5 |
| `svc.customer_contacts` | contact_id, customer_id, name, email, phone, is_signoff | customers | M5 |
| `svc.assets` | asset_id, site_id, model_id, serial_no, qr_code, install_date | sites, product_models | M5 |
| `svc.contracts` | contract_id, customer_id, asset_id, response_hours | assets | M5 |
| `svc.engineers`, `svc.engineer_skills`, `svc.engineer_availability` | engineer_id, depot_id, name, email, phone; skills and cert expiry; slots | depots, product_models | M5 and M3 |
| `svc.tickets` | ticket_id, customer_id, asset_id, fault_id?, status (12 states), priority, created_at | assets | M2 |
| `svc.work_orders`, `svc.work_order_parts` | wo_id, ticket_id, engineer_id, status, est_cost, est_hours; parts used | tickets, parts | M2 |
| `svc.ticket_events` | event_id, ticket_id, type, payload, at | tickets | M3 |
| `svc.work_orders_history` | the 300 historical work orders (asset, fault, root cause, fix, hours) | | M5 |

### app schema: the application
| Group | Tables | Key columns | Built by |
|---|---|---|---|
| Identity | `app.users`, `app.refresh_tokens` | role, email, phone, contact_id or engineer_id; hashed password for staff | M2 |
| Chat | `app.chat_threads`, `app.chat_messages` | thread, ticket_id, language; text and English copy | M5 |
| Agents | `app.agent_runs`, `app.agent_steps` (+ LangGraph checkpoint tables) | graph, status, prompt_version, cost; node, tokens | M3 |
| Approvals and offers | `app.approvals`, `app.offers`, `app.action_proposals` | kind, status, due_at; engineer, expiry; tool, args | M2 and M3 |
| Visits and finish | `app.visits`, `app.visit_logs`, `app.signoffs`, `app.notifications` | scheduled, started, finished; notes raw and structured; review stars, text, fixed yes/no, submitted at | M3 and M2 |
| Images | `app.uploads`, `app.location_access_log` | blob_path, sha256, phash, kind (customer, before, after), caption, extracted code, trust, **location (lead-only)**; who viewed, when | M5 |
| Platform | `app.jobs`, `app.idempotency_keys`, `app.audit_log` | job type, status, run_after; key, response; before and after snapshot, inverse op | M3 and M2 |
| Config | `app.config_values`, `app.config_history`, `app.prompts`, `app.policy_rules`, `app.safety_tags` | key, scope, value, version; prompt name, version, variant; rule json | M2 |
| Learning | `app.recommendations`, `app.recommendation_outcomes`, `app.resolved_cases`, `app.case_links`, `app.lessons` | ticket, KB ref, tier, fix; followed, worked, actual fix; fingerprint, status, counts; duplicate links; gate results | M1 |
| Quality | `app.retrieval_logs`, `app.eval_runs`, `app.consents` | query, tier, hits, latency; metrics; notice version | M1, M5 |

### kb schema: knowledge metadata
| Table | Key columns | Built by |
|---|---|---|
| `kb.documents` | doc_id, doc_type, title, product_id, version, content_hash, blob_path, acl_role, status | M1 |
| `kb.chunks` | chunk_id (`doc:section:chunk`), doc_id, section_ref, content_hash, acl_role, product_id, chunk_text, embedding (vector), tsv (full-text), status. HNSW index on the vector, GIN index on tsv. | M1 |
| `kb.ingestion_runs`, `kb.ingestion_errors` | counts, orphans, status; stage and message | M1 |

### Status values you must not invent
`app.resolved_cases.status` and `app.lessons.status`: `candidate`, `probation`, `active`, `demoted`, `quarantined`. A candidate is **never** returned by search.
```mermaid
erDiagram
    svc_customers ||--o{ svc_sites : has
    svc_sites ||--o{ svc_assets : has
    svc_product_models ||--o{ svc_assets : "model of"
    svc_product_models ||--o{ svc_fault_codes : has
    svc_fault_codes ||--o{ svc_root_causes : has
    svc_assets ||--o{ svc_contracts : covered_by
    svc_customers ||--o{ svc_customer_contacts : has
    svc_assets ||--o{ svc_tickets : raises
    svc_tickets ||--o{ svc_work_orders : creates
    svc_work_orders ||--o{ svc_work_order_parts : uses
    svc_parts ||--o{ svc_work_order_parts : used_in
    svc_depots ||--o{ svc_engineers : base_of
    svc_engineers ||--o{ svc_work_orders : assigned
    svc_tickets ||--o{ svc_ticket_events : timeline
    app_users ||--o{ app_chat_threads : opens
    app_chat_threads ||--o{ app_chat_messages : has
    app_users ||--o{ app_refresh_tokens : has
    app_agent_runs ||--o{ app_agent_steps : has
    app_visits ||--o{ app_visit_logs : has
    app_visits ||--o| app_signoffs : ends_with

    classDef ui fill:#d5f5f3,stroke:#0f766e,color:#000
    classDef svc fill:#dbeafe,stroke:#1d4ed8,color:#000
    classDef wf fill:#ede9fe,stroke:#6d28d9,color:#000
    classDef llm fill:#fce7f3,stroke:#be185d,color:#000
    classDef tool fill:#ffedd5,stroke:#c2410c,color:#000
    classDef data fill:#e0e7ff,stroke:#3730a3,color:#000
    classDef job fill:#dcfce7,stroke:#15803d,color:#000
    classDef sec fill:#fee2e2,stroke:#b91c1c,color:#000
    classDef human fill:#fef9c3,stroke:#a16207,color:#000
    classDef obs fill:#f3f4f6,stroke:#4b5563,color:#000
```

Cross-schema links (ids only, no foreign key): `app.approvals.ticket_id`, `app.uploads.ticket_id`, `app.visits.wo_id`, `app.users.engineer_id`, `app.users.contact_id`, `app.agent_runs.ticket_id`, `app.resolved_cases.ticket_id`.
```mermaid
erDiagram
    kb_documents ||--o{ kb_chunks : has
    kb_ingestion_runs ||--o{ kb_ingestion_errors : logs
    app_recommendations ||--o{ app_recommendation_outcomes : gets
    app_resolved_cases ||--o{ app_case_links : linked
    app_resolved_cases ||--o{ app_lessons : produces
    app_recommendations }o--|| app_resolved_cases : "refers to"
    app_uploads ||--o{ app_location_access_log : "views logged"

    classDef ui fill:#d5f5f3,stroke:#0f766e,color:#000
    classDef svc fill:#dbeafe,stroke:#1d4ed8,color:#000
    classDef wf fill:#ede9fe,stroke:#6d28d9,color:#000
    classDef llm fill:#fce7f3,stroke:#be185d,color:#000
    classDef tool fill:#ffedd5,stroke:#c2410c,color:#000
    classDef data fill:#e0e7ff,stroke:#3730a3,color:#000
    classDef job fill:#dcfce7,stroke:#15803d,color:#000
    classDef sec fill:#fee2e2,stroke:#b91c1c,color:#000
    classDef human fill:#fef9c3,stroke:#a16207,color:#000
    classDef obs fill:#f3f4f6,stroke:#4b5563,color:#000
```

## 3.3 The learning loop and the three stores
| Step | Postgres (app tables) | Postgres (`kb.chunks`) | Blob |
|---|---|---|---|
| Closed work order becomes a case | `app.resolved_cases` row, status `candidate`, fingerprint | not yet | |
| Exact duplicate | fingerprint match: link in `app.case_links`, add counts, **stop** | nothing written | |
| New case passes the automatic gates and the nightly regression test | status `probation` then `active` | chunk inserted (`doc_type=resolved_case`) | |
| Failed fix | `app.recommendation_outcomes`, lesson row | lesson chunk inserted (`doc_type=lesson`) after the gates | |
| Photo | `app.uploads` row (hashes, caption, location) | caption embedding (`doc_type=image_case`) | photo bytes |

## 3.4 Rules for one shared database (PROPOSED, M1 approves or changes)
Five people share one database. The risk is that we overwrite each other's data. These rules reduce it. They do not remove it.
1. **Migrations:** write the migration in your branch. After the pull request is merged to `main`, apply it from an up-to-date `main` with the Alembic command. Then post `MIGRATED <revision>` in the channel. Do not apply a migration from an unmerged branch.
2. **Never** drop, truncate or delete tables or rows you did not create.
3. **Your test data:** tickets and users you create for testing start their name or subject with `[T-<your initials>]`. Automated tests use a rolled-back transaction or ids starting with `test_`.
4. **Seeds are idempotent.** Running a seed twice changes nothing.
5. **Database roles (RLS):** `app` (API), `agent` (graphs, least privilege), `worker`, `ingest` (write only to `kb.*`), `migrator` (owner). No one uses the admin login for daily work. Every request sets the user context inside its transaction.
6. **Vectors only in `kb.chunks`.** Do not add a vector column anywhere else without M1.
7. **Before Integration Day 1 and 2:** M1 takes a backup point (Azure automatic backup is on; M1 notes the time in the SSOT).

---

# Part 4. Phase 0: the foundation (M1 alone, Sun 6 Dec night)

**Goal:** after M1 pushes, every teammate pulls and builds their own tasks tomorrow with **no waiting on anyone**.

## 4.1 What the base must contain

### Backend repo (`fieldserve-backend`)
| # | Item | Why the others need it |
|---|---|---|
| B1 | Folder structure from `BACKEND_REPO_STRUCTURE.md`, one README per module. No `docker-compose`, no Dockerfile. | Everyone knows where to put code |
| B2 | FastAPI app, settings, JSON logging, one error format (RFC 7807), `/health` | App runs on day 1 |
| B3 | Connection to the shared Postgres with the roles and the per-request user context. Three schemas created. | Shared place for data |
| B4 | **One Alembic migration with every table in Part 3.2** (empty tables) | Nobody waits for a table |
| B5 | Config service skeleton: registry file, typed values, `app.config_values`, read endpoint | Nobody hard-codes |
| B6 | **Ports with interfaces and Fake adapters:** LLM, Embedder, VectorStore, Guard, BlobStore, Notifier (in-app only), ServiceSystem. Foundry and Blob adapters where quick. | Every part can be built and tested without Azure |
| B7 | Review and 48-hour rule: review endpoint stub, the 48 h deadline read from config | No hard-coded wait time |
| B8 | **Startup guard:** the `production` profile refuses to start if any Fake or mock adapter is selected | Mocks cannot leak into production |
| B9 | **OpenAPI contract v1:** every endpoint listed in Part 6.2, answering from the shared fixtures | Frontend builds against it |
| B10 | Dev login endpoint (dev profile only) that returns a token for any of the 4 roles | Everyone can test role screens |
| B11 | Graph shells (Intake, Triage, Copilot, Finish and Settle) with the checkpointer wired; 3 MCP servers as stubs reading fixtures | M3, M2 start inside a working frame |
| B12 | Worker entry point and `app.jobs` table access | Background jobs have a home |
| B13 | pytest set up with one passing test per layer; ruff; CI workflow | Day-1 green build |
| B14 | `fixtures/` starter dataset (Part 6.3) | Everyone tests the same data |
| B15 | `contracts/` folder with all contract files (Part 6) | The agreement is in the repo |
| B16 | `.env.example`, README with the run steps (max 6 steps) | Fresh pull runs |
| B17 | **Extension points** (Part 4.7): router, port, graph, MCP server, job type, config key, role and doc type are all added by registering, not by editing foundation files | Major changes later need no Phase 0 edits |

### Frontend repo (`fieldserve-frontend`)
| # | Item | Why the others need it |
|---|---|---|
| F1 | Vite + React + TypeScript project, folders from `FRONTEND_REPO_STRUCTURE.md` | M4 knows where to put code |
| F2 | Routes and role guards for customer, engineer, lead, admin. One empty page per route. | All four apps have a shell |
| F3 | API client **generated** from the OpenAPI contract. Nobody edits it by hand. | Frontend cannot drift from backend |
| F4 | **Mock mode:** the app runs from the shared fixtures with no backend (library chosen by M1, logged in the Decision Log) | M4 never waits for the backend |
| F5 | Login stub (dev login), layout, bottom navigation, loading, empty and error components | Same look everywhere |
| F6 | Runtime config loader (feature flags, languages, limits) | No constants in the UI |
| F7 | Vitest set up with one passing test, Playwright set up with one passing smoke test, CI workflow | Day-1 green build |
| F8 | `.env.example` (`VITE_API_URL`, `VITE_MOCK_MODE`), README (max 5 steps) | Fresh pull runs |
| F9 | **One route registry file** (role, path, screen, feature flag) and one nav registry. A new screen or role is a new feature folder plus one registry line | Major changes need no Phase 0 edits |

### Ingestion repo (`fieldserve-ingestion`): minimal only
- Empty repo with README, `contracts/kb_chunks.md` (table contract v1), CI file placeholder, folder list.
- The ingestion code is M1's Day 1 to Day 5 work (FSA-524, 540 to 546, 720).

### Documents (all repos that need them)
`SSOT.md`, `CHANGELOG.md`, `CONTRACT_LOG.md`, `DECISIONS.md`, `CODEOWNERS`, pull request template. Text is in Parts 15 and 16.

## 4.2 Order of work tonight
Do the steps in this order. Finish each check before the next step.

| Step | Do this | Check |
|---|---|---|
| P0.0 | Confirm Azure access. Confirm the shared Postgres exists. If not, create it (PostgreSQL 16, one database `fieldserve`). Create Blob, Foundry and the other resources if missing (else M5 does it Day 1). Record names in SSOT section 8. | You can connect from your laptop |
| P0.1 | Create the three repos. Push an empty first commit. Add CODEOWNERS and the pull request template. | Repos exist |
| P0.2 | Create schemas `svc`, `app`, `kb`, the roles (app, agent, worker, ingest, migrator) and enable the `vector` extension. | `app` cannot write `kb.*`; `ingest` can; `CREATE EXTENSION vector` works |
| P0.3 | Backend: create the folders (B1), app, settings, logging, errors, `/health` (B2) | `/health` returns ok |
| P0.4 | Write the contract files first: OpenAPI v1, index schema, config registry, state spec, fixtures (Part 6). | Files lint with no errors |
| P0.5 | Write the Alembic migration for every table (B4). Apply to the shared DB. | All tables exist, upgrade and downgrade both run |
| P0.6 | Ports, Fake adapters, review stub, startup guard (B6 to B8) | Production profile refuses to start with a Fake adapter. Test proves it. |
| P0.7 | Endpoints from the contract answering from fixtures (B9, B10). Config service (B5). | Every endpoint in the contract returns data. A contract test checks this. |
| P0.8 | Backend tests and CI (B13) | CI green on a clean clone |
| P0.9 | Frontend: project, routes, guards, generated client, mock mode, login stub, config loader (F1 to F6) | Four role shells open in mock mode |
| P0.10 | Frontend tests and CI (F7). Run the app against the real backend. | Smoke path works (4.3) |
| P0.11 | Graph shells, MCP stubs, worker (B11, B12) | Each graph runs once with the Fake LLM |
| P0.12 | READMEs, SSOT, Change Log, Contract Log, Decisions (Parts 15, 16). Fill SSOT sections 2, 5, 6, 8. | A teammate can follow the README with no help |
| P0.13 | **Change drills** (Part 4.7). Prove six kinds of change need no foundation edit. | All six drills pass, `git diff` shows no foundation file changed |
| P0.14 | Protect `main` on all repos. Tag `phase0-v1`. Send the hand-off message (4.5). | Tag exists |

**If tonight runs out of time:** P0.11 (graph shells, MCP stubs, worker) and drills (e) and (f) in P0.13 may slip to Mon 7 Dec 11:00. Announce it in the channel. They do not block Day 1 tasks. **Nothing else may slip.** The contract, fixtures, migration and the runnable skeletons are what unblock the others.

## 4.3 "Complete" means all of these are true
1. On a fresh clone, the backend README steps run the API. `/health` is ok.
2. On a fresh clone, the frontend README steps run the app in **mock mode** and against the **real backend**.
3. CI is green in both repos.
4. All tables in Part 3.2 exist in the shared DB. Upgrade and downgrade both run.
5. Every endpoint in the contract answers with fixture data. A test proves it.
6. The generated client matches the contract. CI fails if it does not.
7. Smoke path works: dev login as customer, create a ticket, read it back; dev login as engineer, see the job list.
8. The production profile refuses to start with a Fake adapter.
9. No `.sh`, `.bat` or `.ps1` file and no Makefile exists in any repo.
10. SSOT, Change Log, Contract Log and Decision Log files exist and are filled in.
11. All six change drills pass (Part 4.7) and no foundation file changed during the drills.
12. Foundation files are listed in CODEOWNERS and need M1's approval to change.
13. Branch protection is on. The tag `phase0-v1` exists.

## 4.4 What M1 pushes at the end
| Repo | Content | Tag |
|---|---|---|
| `fieldserve-backend` | Everything in B1 to B16 | `phase0-v1` |
| `fieldserve-frontend` | Everything in F1 to F8 | `phase0-v1` |
| `fieldserve-ingestion` | README, `contracts/`, CI placeholder only | `phase0-v1` |

## 4.5 Hand-off message (send when the tag exists)
> **Phase 0 is done. Tag `phase0-v1`.**
> 1. Pull `main` in your repos.
> 2. Open Part 10 to 14 of the master file. Read **your** guide.
> 3. Do the first-run check in your guide (10 minutes).
> 4. Start your Day 1 tasks at 09:30 Mon 7 Dec.
> 5. Post "READY" in the channel when your first-run check passes. Post "BLOCKED" with the reason if it fails.

## 4.7 Making Phase 0 change-proof (for this project)
**Goal:** a major change from the manager is built **on top of** Phase 0. Nobody reopens Phase 0 to make it. Phase 0 is solid when the foundation has fixed places where new things plug in.

### The two layers
| Layer | What it is | Who may change it |
|---|---|---|
| **Foundation** (Phase 0) | `app/core/`, `app/providers/` (interfaces and registry), `app/db/` framework and the first migration, the config service, the audit log, idempotency, the job runner, the startup guard, the app entry point, CI files; frontend `src/app/`, `src/api/` (generated), the route and nav registries, `src/components/` base set | M1 only, by its own pull request, with a version tag (`phase0-v1.1`) |
| **Domain** | everything inside `app/modules/*`, `prompts/`, `fixtures/`, `contracts/*` content, `spec/states.yaml`, frontend `src/features/*` | The owners in the SSOT |

**Two import rules (a test enforces them):**
1. Domain code may use the foundation.
2. The foundation never imports domain code.

### The extension points (B17, F9)
| To add this | Do this (no foundation edit) |
|---|---|
| New endpoint or module | Create a folder under `app/modules/<name>/` with a `router.py`. The app finds and mounts every module router by folder convention. |
| New table | New migration file at the end of the chain. Never edit an earlier migration. |
| New config key or business value | One entry in `config/registry.yaml`. No code. |
| New prompt, rule, safety tag, doc type, notification text | A row or file in the prompt store, rule store, tags table, the `doc_type` list or the templates table. No code. |
| New outside service or provider | New adapter file under `app/providers/<port>/`, one line in the adapter list, one config key to select it. |
| New role | A row in the roles and permissions data, plus one policy rule. Roles are data, not a fixed list in code. |
| New ticket state | Edit `spec/states.yaml` (contract C4). The transition engine reads it. |
| New graph or MCP server | New folder, plus one entry in the graph registry or MCP registry file. |
| New job type | A handler file plus one entry in `contracts/jobs.yaml`. |
| New screen or role in the app | New folder under `src/features/<name>/` plus one line in the route registry. |
| New field on an API | Additive contract change (Part 6.4). The client regenerates. |

### The six change drills (P0.13, M1 runs them tonight)
Each drill adds a small throwaway thing as a test, in a scratch branch, and proves it works. Then you discard the branch. **A drill fails if you had to edit a foundation file.**

| Drill | Add | Pass means |
|---|---|---|
| (a) | A new endpoint in a new module | `/health`-style test calls it. No foundation file changed. |
| (b) | A new table and migration | Upgrade and downgrade both run on a scratch schema. |
| (c) | A new config key | Value reads back, changes without restart, is audited. |
| (d) | A new adapter for the Notifier port, selected by config | Selecting it works. Selecting a Fake in the production profile still refuses to start. |
| (e) | A new role with one screen | The route registry shows it. Role guard blocks the wrong role. |
| (f) | A new graph | The registry loads it and runs it once with the Fake LLM. |

### What a major change can still force
Honest list. These are decisions already made, so Phase 0 cannot hide them:
- Changing the database engine or the two-store split (PostgreSQL with pgvector, Blob files).
- Changing the monolith into services.
- Changing how login works at its core (for example a different identity provider for all roles). Adding one adapter is fine.
- Changing the three-repo split.

Anything else in the first table above is a normal change on top of Phase 0.

### Rules after Phase 0
1. If someone thinks a foundation file must change, they post `FOUNDATION CHANGE: what, why` in the channel. M1 decides within 2 hours.
2. M1 makes the change in its own pull request, tags `phase0-v1.1` and so on, and logs it in `CHANGELOG.md` and `DECISIONS.md`. Everyone merges `main` the same day.
3. Domain work never waits for a foundation change. Use the registry, a Fake or a stub until it lands.
4. Time cost tonight: the drills add about 45 to 60 minutes to Phase 0. That is the price of not reopening it later.

## 4.6 Phase 0B: the ingestion base (M1, Day 1 to Day 3)
M1 builds the ingestion code after Phase 0: the ingestion repo layout, the pgvector store, the parser, chunker, embedder and upserter (FSA-524, 165, 540 to 546). Until the real index exists, **everyone else uses the fixture retrieval** (the knowledge stub returns fixed answers). The real index replaces the stub when M1 announces `INDEX READY`. That change needs no code change in other people's parts, because the contract stays the same.

---

# Part 5. Phases from Phase 0 to 20 Dec

Dates and days: Day 1 = Mon 7 Dec. Day 14 = Sun 20 Dec. The task lists below come from the schedule in this file. Each task is `number (SP) title`. Full titles, done checks and folders are in each person's guide.

```mermaid
gantt
    title FieldServe: Phase 0 to 20 Dec
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    section Phases
    Phase 0 M1 alone            :p0, 2026-12-06, 1d
    Phase 1 Build on contracts  :p1, 2026-12-07, 3d
    Phase 2 Core real           :p2, 2026-12-10, 3d
    Phase 3 Full flow           :p3, 2026-12-13, 4d
    Phase 4 Learning fix freeze :p4, 2026-12-17, 4d
    section Milestones
    Integration Day 1           :m1, 2026-12-12, 1d
    Integration Day 2           :m2, 2026-12-16, 1d
    Freeze and demo             :m3, 2026-12-20, 1d
```

## Phase 1: Build against the contracts (Mon 7 Dec to Wed 9 Dec)
**Goal.** Every person builds their first blocks against the contracts and fixtures. Azure is ready. M1 starts ingestion. Nobody waits on another person.

**Order.** Do your tasks in the order listed (top to bottom). Tasks that other people need come first.

**Who works on what.**

| Person | Tasks (number, SP, title) |
|---|---|
| M1 Siddharaj (18 SP) | Day 1: 524 (2) Split the repo skeleton into three repos (frontend, backend...<br>Day 1: 540 (2) Ingestion repo bootstrap: package layout, config, CLI (ingest run)...<br>Day 1: 541 (2) Source loader: read corpus from Blob / local folder, manifest per...<br>Day 2: 542 (3) Parser: PDF to sections with section_ref (headings + page), keeps...<br>Day 2: 720 (2) pgvector migration: extension, kb.chunks (text, vector, tsvector, ACL...<br>Day 2: 721 (1) RLS design note: DB roles (app, agent, worker, ingest, migrator)...<br>Day 3: 165 (2) Ingestion repo: VectorStore interface + pgvector store (kb.chunks) +...<br>Day 3: 543 (2) Chunker (~400 tokens, 15 % overlap) with metadata (doc, section...<br>Day 3: 544 (2) Embedder step: batches of 16 via the Embedder interface, retry with... |
| M2 Gauri (21 SP) | Day 1: 158b (1) 30 scripted customer personas with slot truth<br>Day 1: 690 (3) Config service: typed schema with bounds, versioned values in the...<br>Day 1: 691 (2) Move business values into config: cost threshold, SLA and approval...<br>Day 1: 724 (1) Calculator tool set in the MCP layer: sum, multiply, percent...<br>Day 2: 115 (1) Settings service: cost threshold (admin-only, audited, cached 60 s)<br>Day 2: 121 (3) svc schema + migrations + staged idempotent seed loader (catalogue +...<br>Day 2: 122 (3) Mock SMS REST API: assets, history, contracts, stock, engineers...<br>Day 3: 123 (2) Server-side threshold hard limit (409), optimistic versioning...<br>Day 3: 141 (2) Tool Gateway module: schema, policy, idempotency, before snapshot (runs...<br>Day 3: 144 (2) Approvals: 144a create approval + due time (D3); 144b approve / reject...<br>Day 3: 158c (1) 30 Copilot record questions generated from seed data |
| M3 Fatema (21 SP) | Day 1: 114 (2) RBAC dependency (customer, engineer, lead, admin) + cert lookup + admin...<br>Day 1: 117 (2) Notifications table + SSE stream + “ticket done / approval needed /...<br>Day 1: 157a (1) Seed safety set: 10 unsafe + 5 benign prompts<br>Day 1: 171 (2) LangGraph state, Postgres checkpointer, agent_runs/agent_steps tracer...<br>Day 2: 116 (2) Postgres job queue (jobs table, FOR UPDATE SKIP LOCKED, retries...<br>Day 2: 185 (1) Engineer Copilot API: SSE endpoint, ticket scope check, session...<br>Day 2: 191 (2) structure_notes + draft_visit_log<br>Day 2: 192 (2) engineer_review interrupt + confirm API (edit before close)<br>Day 3: 124 (2) ticket.created webhook (HMAC-signed) → api receiver → enqueue triage job<br>Day 3: 172 (3) Nodes: load_context, extract_signals (vision), parallel retrieval...<br>Day 3: 725 (2) Estimate and priority node: model builds the estimate with working... |
| M4 Priyanshu (21 SP) | Day 1: 202 (3) My jobs list + ticket detail with visit pack (procedure, parts, tools...<br>Day 1: 204 (2) One Finish job wizard: notes -> AI log review -> request customer...<br>Day 1: 402 (2) Upload widget: camera / gallery / file / drag-drop / paste, client...<br>Day 2: 104 (2) Frontend CI: lint, type-check, test, npm build; publish the dist folder...<br>Day 2: 205 (2) Mobile-first design system: 360 px → desktop layouts, 44 px touch...<br>Day 2: 212 (2) Approvals queue: draft work orders over the cost threshold (money...<br>Day 2: 730 (1) Separate entry and app shell per role (customer, engineer, lead...<br>Day 3: 528 (3) UX wireframes: customer chat, engineer screen, lead dashboard, admin...<br>Day 3: 571 (2) Streaming hook (SSE) for chat, notifications and ticket status with...<br>Day 3: 729 (2) Notification bell + in-app alert banner for all roles (review request... |
| M5 Deepali (21 SP) | Day 1: 101 (3) Provision Azure resource group (India regions): PostgreSQL Flexible...<br>Day 1: 151 (2) Product catalogue: 5 models, ~50 fault codes, root-cause catalogue with...<br>Day 1: 152 (2) Installed base: 30 sites, 120 assets, contracts + response times, 3...<br>Day 2: 154 (2) 300 historical work orders generated from the root-cause catalogue<br>Day 2: 156 (3) 60 labelled tickets with ground truth (+ ~10 error-screen photos, 8...<br>Day 2: 530 (2) Deployment design: environments, identity, Key Vault via managed...<br>Day 3: 153 (1) Engineers (~15) with skills/certifications + demo users for all roles<br>Day 3: 303 (2) svc.customer_contacts seed + customer-scoped read APIs (own assets /...<br>Day 3: 311 (3) Customer Intake graph: route_intent, identify_asset, dynamic slot...<br>Day 3: 602 (1) Environment and secrets matrix per repo (Key Vault references... |

**Who coordinates with whom, and what each person needs first.**

| Needs | From | What (ready on) |
|---|---|---|
| M5 Deepali | M3 Fatema | 171 (Day 1) for 311 |
| M5 Deepali | M2 Gauri | 122 (Day 2) for 303 |
| M3 Fatema | M2 Gauri | 122 (Day 2) for 124; 122 (Day 2) for 172; 724 (Day 1) for 725 |
| M2 Gauri | M5 Deepali | 151 (Day 1) for 121; 152 (Day 1) for 121 |
| M2 Gauri | M3 Fatema | 114 (Day 1) for 115 |
| M1 Siddharaj | M5 Deepali | 101 (Day 1) for 165 |

**How:** the producer posts `HANDOVER <task> merged` in the channel when the pull request is merged. The consumer replies `GOT IT` or `PROBLEM <what>` within 2 hours. Details: Part 7.3.

**How each person finishes end to end in this phase.** Each task is finished only when its done check passes (see your guide) and the pull request is merged. Then update SSOT status and the Change Log.

**Before the next phase starts (gate):**
- Every task above for Day 1 to Day 3 is Done, merged to `main`, CI green.
- Azure resources exist and their names are in SSOT section 8 (FSA-101, Day 1).
- Expanded fixtures (catalogue, installed base) are merged into `fixtures/` (FSA-151, 152, Day 1).
- Seed data is loaded in the shared DB and the mock service API answers (FSA-121, 122, Day 2).
- M1's ingestion repo is split out and has the pgvector store (FSA-524, 165, 720, Day 2). `contracts/kb_chunks.md` has not changed from v1, or the change has a contract entry.
- No contract pull request is open. Every person posted a 2-minute 'what I built' in the channel.
- Nobody is blocked. If someone is blocked, M1 decides the workaround before Day 3 starts.

## Phase 2: Core modules real, first joined run (Thu 10 Dec to Sat 12 Dec)
**Goal.** Core modules are real: login, seed data, mock service system, webhook, Triage, Intake, approvals, Copilot endpoint, customer chat and lead screens. First joined run on Sat 12 Dec.

**Order.** Same rule. If a task is blocked, take the next task in your list and raise the block (Part 7.4).

**Who works on what.**

| Person | Tasks (number, SP, title) |
|---|---|
| M1 Siddharaj (18 SP) | Day 4: 162 (3) Hybrid retrieval in PostgreSQL: one SQL for full-text rank + pgvector...<br>Day 4: 164 (1) Similar-WO search in backend retrieval: fault code + model match in...<br>Day 4: 545 (2) Upserter: id doc:section:chunk, content-hash idempotent, remove stale...<br>Day 5: 182 (1) Copilot vision_extract for error-screen / label photos (attachment_id)<br>Day 5: 183 (2) Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency +...<br>Day 5: 184 (3) Copilot cited_answer with [S#] citations + verifier + canary scan<br>Day 6: 166 (3) Provider adapters (LLM, Embedder, VectorStore, Guard, Mailer, Blob) for...<br>Day 6: 546 (2) Initial bulk ingestion of the full corpus plus the 300 historical work...<br>Day 6: 549 (1) ACL and product tagging on every chunk (acl_role, product_id) + canary... |
| M2 Gauri (21 SP) | Day 4: 103 (3) Backend CI/CD (no containers): ruff + pytest, build frontend, copy dist...<br>Day 4: 193 (1) Settle job: on review submitted or 48 h without review -> close WO...<br>Day 4: 331 (2) Customer review at job end: in-app notification + alert, stars +...<br>Day 4: 332 (1) No review within 48 h -> work order closed (flagged "no review")...<br>Day 5: 001 (1) Foundry quota request + model and India-region check; confirm pgvector...<br>Day 5: 142 (2) audit_log writer + inverse-operation registry for every write tool<br>Day 5: 391 (2) MCP client wrapper: allow-lists per graph, acting-as token minting...<br>Day 5: 722 (2) RLS roles + per-transaction context in the DB layer + policies on kb...<br>Day 6: 392 (3) sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping mock-sms...<br>Day 6: 662 (2) Idempotent endpoints, conflict handling and resumable uploads for the...<br>Day 6: 726 (2) Serve the built frontend from the backend (API under /api, SPA... |
| M3 Fatema (21 SP) | Day 4: 155 (3) Corpus: hand over the existing manuals, SOPs and bulletins to M1...<br>Day 4: 175 (3) Estimate checker: Pydantic format check + Python maths and facts check...<br>Day 4: 176 (1) assign_engineer rule (skill, cert, depot distance, load)<br>Day 5: 170 (2) spec/states.yaml + transition engine + property tests (no dead ends...<br>Day 5: 177 (2) threshold_router → create WO or draft + approval row via repository...<br>Day 5: 178 (1) End-to-end: webhook → job → graph → WO on deployed dev<br>Day 5: 181 (2) Copilot safety_guard (Content Safety + rules + mini classifier) →...<br>Day 6: 173 (3) diagnose + validate_evidence (structured output, ≤ 2 retries...<br>Day 6: 175b (2) Shared policy module: priority with customer safety flag, approval due...<br>Day 6: 176b (2) Approval timers: due by priority, CRITICAL fast lane, escalation chain |
| M4 Priyanshu (21 SP) | Day 4: 203 (3) Engineer Copilot chat UI: ticket context chip, streaming, photo via...<br>Day 4: 214 (2) Admin: users, certifications, customer contacts, cost threshold<br>Day 4: 316 (1) Live ticket status in chat (SSE): triaged, engineer assigned, in...<br>Day 4: 697 (1) Runtime config endpoint consumed by the app: feature flags, languages...<br>Day 5: 211 (3) Lead ticket board (priority, status, SLA risk filters) + Ticket 360...<br>Day 5: 315 (3) Customer chat UI: phone + email login, streaming chat, quick-reply...<br>Day 5: 403 (1) Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge —...<br>Day 6: 660 (2) PWA service worker: offline shell, prefetch assigned jobs and visit...<br>Day 6: 661 (3) Local drafts for the Finish wizard + queued photo uploads and sends...<br>Day 6: 713 (2) Storage resilience: request persistent storage, quota guard... |
| M5 Deepali (21 SP) | Day 4: 304 (1) svc.site_contacts + contact choice for the review request in Intake<br>Day 4: 314 (2) classify_severity (rules first, model explains) + confirm_summary +...<br>Day 4: 401 (2) Upload API & service: POST /uploads, magic-byte sniff, HEIC → JPEG...<br>Day 4: 611 (1) Design image memory + proof of work: storage, hashes, camera-only...<br>Day 4: 614 (1) Design privacy: data map (photos, location, contacts), consent...<br>Day 5: 106 (2) OpenTelemetry → App Insights; dashboards for latency, errors, tokens...<br>Day 5: 529 (2) Evaluation design: metrics, labelled-ticket schema, acceptance...<br>Day 5: 603 (1) Release checklist, rollback steps and smoke tests for all three repos<br>Day 5: 667 (2) Held-out evaluation: 20 tickets and 20 questions written by real...<br>Day 6: 221 (3) Eval harness: replay 60 tickets (40 dev / 20 hold-out) → diagnosis acc...<br>Day 6: 640 (2) Vision confidence + fault-code check against the catalogue; low...<br>Day 6: 696 (1) No-hardcode checks in CI: flag business numbers and strings in policy...<br>Day 6: 723 (1) RLS leakage tests: customer sees only own rows, agent role cannot read... |

**Who coordinates with whom, and what each person needs first.**

| Needs | From | What (ready on) |
|---|---|---|
| M5 Deepali | M3 Fatema | 178 (Day 5) for 221 |
| M5 Deepali | M2 Gauri | 103 (Day 4) for 106; 141 (Day 3) for 314; 690 (Day 1) for 696; 722 (Day 5) for 723 |
| M5 Deepali | M1 Siddharaj | 182 (Day 5) for 640 |
| M3 Fatema | M5 Deepali | 151 (Day 1) for 155; 153 (Day 3) for 176 |
| M3 Fatema | M2 Gauri | 141 (Day 3) for 177; 144 (Day 3) for 176b; 144 (Day 3) for 177 |
| M2 Gauri | M5 Deepali | 101 (Day 1) for 103; 311 (Day 3) for 331; 401 (Day 4) for 662 |
| M2 Gauri | M3 Fatema | 117 (Day 1) for 331; 171 (Day 1) for 391 |
| M2 Gauri | M4 Priyanshu | 104 (Day 2) for 726 |
| M2 Gauri | M1 Siddharaj | 721 (Day 2) for 722 |
| M1 Siddharaj | M5 Deepali | 154 (Day 2) for 164; 154 (Day 2) for 546; 156 (Day 2) for 182 |

**How:** the producer posts `HANDOVER <task> merged` in the channel when the pull request is merged. The consumer replies `GOT IT` or `PROBLEM <what>` within 2 hours. Details: Part 7.3.

**How each person finishes end to end in this phase.** Each task is finished only when its done check passes (see your guide) and the pull request is merged. Then update SSOT status and the Change Log.

**Before the next phase starts (gate):**
- Every task above for Day 4 to Day 6 is Done, merged to `main`, CI green.
- **Integration Day 1, Sat 12 Dec, 15:00 to 18:00.** Run the Integration 1 test (below). Write the result in SSOT section 10.
- Every failed step has an owner and a fix time in SSOT section 11 (blockers).
- No migration is waiting to be applied. M1 notes the DB backup time.

**Integration 1 test (Sat 12 Dec).** Each step has an owner. Run in order. Stop at the first failure and log it.
1. Log in as customer, engineer, lead, admin on the **real backend** (M2).
2. Customer opens the chat and describes a fault. The Intake graph asks for missing details and shows a summary (M5, M4).
3. A ticket is created. The webhook fires. The Triage graph runs and creates a work order or a draft that needs approval (M3, M2).
4. The lead sees the approval and decides (M4, M2).
5. The engineer sees the job and opens the visit pack (M4, M3).
6. The engineer asks the Copilot a question. An answer streams back (M3, M1).
7. The engineer finishes the job in the wizard. The customer gets an in-app alert and submits stars, review and "Is the problem fixed?" (M3, M2, M4).
8. Pass = steps 1 to 5 work on real data. Steps 6 and 7 may use fixtures. Write which steps used fixtures.

## Phase 3: Full flow wired, second joined run (Sun 13 Dec to Wed 16 Dec)
**Goal.** The whole flow is wired: real knowledge base, cited answers, finish and customer review, learning path starts, offline basics. Second joined run on Wed 16 Dec.

**Order.** Same rule. Bugs from Integration 1 come before new tasks.

**Who works on what.**

| Person | Tasks (number, SP, title) |
|---|---|
| M1 Siddharaj (24 SP) | Day 7: 393 (2) knowledge-mcp server: search_documents, get_section...<br>Day 7: 523 (2) Ingestion design: initial bulk run (parse, chunk, embed, upsert...<br>Day 7: 727 (2) Backend upload API (admin and lead only): store file in Blob, register...<br>Day 8: 522 (2) Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL...<br>Day 8: 550 (2) Query rewrite + embed query + same-SQL filter for active documents and...<br>Day 8: 560 (1) Learn-from-closed-work-order trigger: Settle emits an event and a...<br>Day 8: 612 (1) Design fast path: tier 1 exact + symptom match, tier 2 vector, gate...<br>Day 9: 561 (2) Resolved-case builder: structured summary (model, fault code, symptoms...<br>Day 9: 562 (1) Exact-duplicate check: fingerprint of model + fault code + root cause +...<br>Day 9: 563 (2) Semantic near-duplicate check: embed the case, search resolved cases of...<br>Day 9: 564 (1) Duplicate outcome: do not ingest; link the work order to the existing...<br>Day 10: 547 (1) Incremental re-ingest: only changed documents (content hash)...<br>Day 10: 630 (2) Fast path tier 1: exact match (model + fault code, asset history) +...<br>Day 10: 631 (2) Fast path tier 2: one vector search over active (gate-passed) resolved...<br>Day 10: 676 (1) Acceptance criteria with the manager: measurable targets (diagnosis... |
| M2 Gauri (28 SP) | Day 7: 143 (3) Undo endpoint with version-conflict detection; undo is itself audited<br>Day 7: 174 (2) build_visit_pack + check_spares (nearest depot with stock)<br>Day 7: 694 (2) Policy rules as data (rule format + evaluator) and the safety taxonomy...<br>Day 8: 526 (1) Tool Gateway design: scopes, policy, inverse-operation table...<br>Day 8: 552 (1) retrieval_logs writer + KB admin APIs (document list, status, ingestion...<br>Day 8: 673 (2) Service-system client port + written contract so the mock can be...<br>Day 8: 711 (3) Sync API: batch apply, state-machine validation, superseded responses...<br>Day 9: 396 (2) [Phase 2] Reservation lifecycle: stock_reservations, reserve / release...<br>Day 9: 620 (2) Migration: recommendations, recommendation_outcomes, lessons, images...<br>Day 9: 655 (2) Consent records and privacy notice versions (what, why, how long)...<br>Day 9: 674 (1) MCP deploy-mode flag (servers can run standalone) + test that no write...<br>Day 10: 626 (3) Policy engine: money, safety and legal decisions go to a named human...<br>Day 10: 627 (1) Weekly transparency report (read-only, no action needed) and the...<br>Day 10: 670 (2) Cost guard: per-ticket and daily budget, automatic switch to the mini...<br>Day 10: 701 (1) Candidate state: a new case or lesson is not retrievable until the... |
| M3 Fatema (28 SP) | Day 7: 118 (3) Ticket 360 timeline API: ticket_events + agent_steps + chat + audit...<br>Day 7: 187 (1) action_proposals + confirm endpoint (Copilot proposes start visit /...<br>Day 7: 301 (3) Customer login with the registered phone number + email (matched to...<br>Day 8: 157 (2) Eval sets: 40 on-site Q&A with gold sections, 30 leakage, 25 unsafe +...<br>Day 8: 186 (2) Copilot job intents: route_intent, list_my_jobs / get_ticket /...<br>Day 8: 194 (2) Settle: a closed work order creates a CANDIDATE KB entry. Automatic...<br>Day 8: 610 (1) Design self-healing: failure signals, attribution rule (count a failure...<br>Day 9: 118b (1) Outbox with 60 s grace + correction notices on undo<br>Day 9: 222 (2) Runners: Q&A + citation correctness, leakage, unsafe refusal +...<br>Day 9: 321 (2) Engineer availability calendar API (slots, leave)<br>Day 9: 665 (2) High-voltage safety: tag critical procedures in the corpus; Copilot...<br>Day 10: 322 (2) Candidate filter + scoring engine<br>Day 10: 394 (1) [Optional, cut first] MCP Toolbox: read-only tools.yaml, read-only...<br>Day 10: 622 (2) Failure capture API: engineer "fix did not work" with required fields...<br>Day 10: 669 (2) Language detect + reply in the same language (English, Hindi, Marathi)... |
| M4 Priyanshu (28 SP) | Day 7: 215 (1) [Phase 2] Metric tiles read the latest eval-run JSON<br>Day 7: 645 (3) After-photo capture in the app only (no gallery) + QR / serial scan...<br>Day 7: 712 (3) Sync engine: connectivity detection, exponential backoff with jitter...<br>Day 8: 334 (1) Review form data on Ticket 360: rating, remark, fixed yes/no (the form...<br>Day 8: 582 (3) Frontend tests: component tests + Playwright end-to-end for customer...<br>Day 8: 728 (3) Knowledge upload page (admin and lead only): pick files, upload, see...<br>Day 9: 213 (2) Escalations inbox + audit log view with Undo<br>Day 9: 363 (2) Customer phone + email registered by admin (this is the login...<br>Day 9: 648 (2) Finish wizard step: "fix did not work" form with the required fields<br>Day 9: 657 (1) Consent line and privacy notice in upload and location permission flow<br>Day 10: 168 (2) retrieval_logs + KB admin page (documents, status, re-ingest button)...<br>Day 10: 382 (2) Bot analytics: drop-off per slot, completion time, CSAT trend<br>Day 10: 566 (2) Continuous-ingestion tests: same case twice ingests once, reworded case...<br>Day 10: 572 (1) Recommendation card on ticket detail: earlier fix, parts and how many... |
| M5 Deepali (28 SP) | Day 7: 105 (3) [Phase 2] Infrastructure-as-code for the resources and a deployment...<br>Day 7: 158 (1) Data generation note (method, seeds, validation checks)<br>Day 7: 222b (2) Runners: simulated customer, record-answer exact match, chat → ticket...<br>Day 7: 312 (1) [Phase 2] Language mirroring (store original + English copy)<br>Day 8: 302 (2) Session resume: latest chat thread + open-ticket summary on login<br>Day 8: 313 (2) [Phase 2] Duplicate check (same asset, open, same fault; semantic match...<br>Day 8: 381 (3) Semantic duplicate detection + customer FAQ answers from public docs...<br>Day 9: 107 (2) Server hardening: HTTPS + reverse proxy, open ports, auto-restart of...<br>Day 9: 233 (1) README, runbook, deployed URLs, credentials handover<br>Day 9: 371 (3) Network lock-down: PostgreSQL, Blob and Key Vault reachable only from...<br>Day 9: 395 (1) MCP contract tests (pytest over HTTP) + MCP Inspector checklist + scope...<br>Day 10: 223 (2) Tuning loop with agent owners; freeze prompts; final run<br>Day 10: 641 (2) Private Blob storage by ticket, SHA-256 + perceptual hash, short-lived...<br>Day 10: 642 (2) Reuse and anomaly detection: same photo on another ticket, capture far...<br>Day 10: 715 (1) Late-synced photos: use claimed and server time together, lower trust... |

**Who coordinates with whom, and what each person needs first.**

| Needs | From | What (ready on) |
|---|---|---|
| M5 Deepali | M3 Fatema | 222 (Day 9) for 223; 301 (Day 7) for 302 |
| M5 Deepali | M2 Gauri | 158b (Day 1) for 222b; 158c (Day 3) for 222b; 392 (Day 6) for 395; 620 (Day 9) for 641; 711 (Day 8) for 715 |
| M5 Deepali | M1 Siddharaj | 393 (Day 7) for 395 |
| M3 Fatema | M5 Deepali | 303 (Day 3) for 301; 311 (Day 3) for 669 |
| M3 Fatema | M2 Gauri | 121 (Day 2) for 394; 144 (Day 3) for 194; 193 (Day 4) for 194; 392 (Day 6) for 186; 392 (Day 6) for 187; 620 (Day 9) for 622 |
| M3 Fatema | M1 Siddharaj | 183 (Day 5) for 669; 184 (Day 5) for 222 |
| M2 Gauri | M5 Deepali | 106 (Day 5) for 670; 611 (Day 4) for 620; 614 (Day 4) for 655 |
| M2 Gauri | M3 Fatema | 170 (Day 5) for 711; 171 (Day 1) for 670; 173 (Day 6) for 174; 194 (Day 8) for 626; 610 (Day 8) for 620 |
| M2 Gauri | M1 Siddharaj | 564 (Day 9) for 626; 612 (Day 8) for 620 |
| M4 Priyanshu | M1 Siddharaj | 564 (Day 9) for 566 |
| M1 Siddharaj | M3 Fatema | 116 (Day 2) for 560; 116 (Day 2) for 727; 194 (Day 8) for 564 |
| M1 Siddharaj | M2 Gauri | 193 (Day 4) for 560 |

**How:** the producer posts `HANDOVER <task> merged` in the channel when the pull request is merged. The consumer replies `GOT IT` or `PROBLEM <what>` within 2 hours. Details: Part 7.3.

**How each person finishes end to end in this phase.** Each task is finished only when its done check passes (see your guide) and the pull request is merged. Then update SSOT status and the Change Log.

**Before the next phase starts (gate):**
- Every task above for Day 7 to Day 10 is Done, merged to `main`, CI green.
- **Integration Day 2, Wed 16 Dec, all day.** Run the Integration 2 test (below) from a clean pull of `main` on two different laptops.
- Knowledge base loaded with the corpus (FSA-546) and Copilot answers with citations from it.
- Bugs from Integration 2 are in SSOT section 11 with an owner. Only bug fixes and the Day 11 to 14 tasks are allowed after 18:00.

**Integration 2 test (Wed 16 Dec).** Same steps as Integration 1, now with the real parts that exist by Day 10:
1. Copilot answers with citations from the **real knowledge base (pgvector)** and shows a safety procedure as written (M1, M3). Knowledge load is FSA-546 (and FSA-727 upload), cited answers FSA-184.
2. Customer review submit closes the work order; "not fixed" reopens it; no review for 48 hours closes it flagged "no review" (M2, M4).
3. Photos: the customer uploads a photo and the engineer sees it on the ticket (M5, M4). The in-app after-photo and the proof screen (FSA-645, 647) land on Day 7 and Day 11. Write 'not yet' if they are not Done.
4. Offline: open the visit pack with the network off (FSA-660). The queued drafts and sync (FSA-661, 712) are tested only if they are Done. Write which.
5. Change one config value (for example the cost threshold) in the admin screen. The behaviour changes with no deploy (M2, M4).
6. Learning: the closed work order becoming a candidate case (FSA-560) lands on Day 8. The duplicate proof (FSA-562 to 564) lands on Day 9. Write 'not yet' if not Done.

## Phase 4: Learning, hardening, fix, freeze, demo (Thu 17 Dec to Sun 20 Dec)
**Goal.** Finish learning, self-healing, proof, offline and hardening. Fix bugs from Integration 2. Freeze Sun 20 Dec 12:00. Rehearse 14:00. Release tag 17:00.

**Order.** Day 11 to 13: finish the listed tasks, bugs first. Day 14: only bug fixes, then rehearsal, then the demo.

**Who works on what.**

| Person | Tasks (number, SP, title) |
|---|---|
| M1 Siddharaj (23 SP) | Day 11: 194b (1) Settle to ingestion path: publish a gate-passed KB entry: embed +...<br>Day 11: 624 (2) reflect_failure job (automated): LLM only formats the lesson from the...<br>Day 11: 625 (2) Entry scoring: success / failure counts, caution flag after 1...<br>Day 11: 628 (1) Retrieval returns worked AND failed cases and exposes an "already...<br>Day 12: 600 (2) Ingestion repo packaging: Python package + ingest_run entry point; CI...<br>Day 12: 632 (2) Staleness: cases store source document versions; a changed document...<br>Day 12: 633 (2) Shadow mode: run full RAG in the background for fast-path hits, compare...<br>Day 13: 548 (2) Ingestion tests: parser and chunker unit tests, idempotency (run twice...<br>Day 13: 601 (1) Run the initial bulk ingestion on the deployed environment and...<br>Day 13: 672 (1) Contract tests: kb.chunks table contract and chunk id checked in both...<br>Day 13: 698 (2) Dynamic catalogue and taxonomy: fault codes, products and safety tags...<br>Day 14: 163 (1) Section viewer API (ACL-checked) behind citation chips<br>Day 14: 565 (2) Recurring-issue recommendation: Triage and Copilot use the matching...<br>Day 14: 643 (2) Index gate-passed image cases (caption + text embedding, doc_type... |
| M2 Gauri (20 SP) | Day 11: 362 (2) Entra ID SSO for staff roles (engineer, lead, admin)<br>Day 11: 604 (1) Deploy backend + built frontend to the app server: api, worker...<br>Day 11: 646 (2) Proof enforcement in Finish: after photo required, tamper and EXIF...<br>Day 11: 656 (2) Retention job (12 months) and erasure on request: photo, index entry...<br>Day 12: 343 (2) Log retention + PII redaction in prompts/logs<br>Day 12: 580 (2) Backend unit + integration test baseline (auth, RBAC, mock service...<br>Day 12: 623 (2) Repeat-fault detector + reopen signal; attribution rule decides whether...<br>Day 12: 684 (1) Privacy tests: erasure, retention, consent missing, location access log<br>Day 13: 352 (2) Load test (Locust) on the single server; record limits and the safe...<br>Day 13: 353 (2) Security review: OWASP ASVS L1 checklist, upload checks, rate limits<br>Day 13: 635 (2) Calibrate duplicate threshold on auto-generated labelled pairs, start... |
| M3 Fatema (26 SP) | Day 11: 527 (2) LangGraph design: Triage, Intake, Copilot, Finish / Settle - state...<br>Day 11: 634 (1) Wire fast path into Triage and Copilot: show as a suggestion with...<br>Day 11: 692 (2) Versioned prompt store with variants (A/B) and a loader used by every...<br>Day 11: 693 (2) Data-driven graph wiring: tool allow-lists, routing rules and the state...<br>Day 12: 420 (3) [Phase 2] Open-source fallbacks: Ollama LLM + embedder, Llama Guard...<br>Day 12: 606 (1) Release config for the graphs: checkpointer tables migrated, MCP...<br>Day 12: 621 (2) record_recommendation: save which KB entry, which tier and which fix...<br>Day 12: 629 (1) Triage and Copilot prompts use "already tried, did not work" and...<br>Day 13: 323 (3) Offers: accept / reject with reason, 30-min timeout, reassign, escalate...<br>Day 13: 581 (2) Graph tests with Fake LLM: Triage, Finish / Settle paths, interrupts...<br>Day 13: 666 (2) Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from a...<br>Day 14: 341 (2) In-app notifications and alerts only (no email, no SMS); manager "job...<br>Day 14: 668 (1) Multilingual eval set (Hindi, Marathi, Hinglish) and checks<br>Day 14: 680 (2) Self-healing simulation: scripted failed fix leads to a lesson... |
| M4 Priyanshu (24 SP) | Day 11: 324 (3) Engineer UI: offers inbox + Kanban (To-do, In progress, Review, Done)<br>Day 11: 605 (1) Frontend smoke test on the single server: open customer, engineer, lead...<br>Day 11: 647 (2) Customer proof and review screen: before and after photos, parts used...<br>Day 11: 682 (1) Offline tests: draft survives reload, queue syncs, duplicate send does...<br>Day 12: 232 (2) Demo script (starts in the customer chat), 3 scenarios, two rehearsals<br>Day 12: 342 (3) Admin panel: users/roles, customer session trace (bot → agent →...<br>Day 12: 710 (2) Deterministic conflict rules: notes, photos, chats and failure reports...<br>Day 13: 354 (2) Phase 2 deploy to the app server, demo, retro<br>Day 13: 573 (1) Accessibility + performance pass on mobile (Lighthouse mobile score at...<br>Day 13: 650 (3) Lead exception queue (money, safety, legal, proof flags only) +...<br>Day 14: 681 (2) Fast-path tests: wrong-fault-code case, stale case, failed case...<br>Day 14: 683 (2) Proof tests: blurry photo, reused photo, wrong QR, far-away location |
| M5 Deepali (20 SP) | Day 11: 224 (2) Evaluation report (metrics, failure analysis, cost per ticket)<br>Day 11: 351 (2) P2 eval: assignment rule tests, login security tests, chatbot...<br>Day 11: 702 (3) Regression gate (nightly): replay the evaluation and replay sets with...<br>Day 12: 677 (2) Acceptance report: one command computes every agreed target from the...<br>Day 12: 700 (2) Automatic gates for learning (no human): evidence gate, safety...<br>Day 12: 714 (2) Chaos tests: network flapping, app killed mid-upload, duplicate sends...<br>Day 13: 583 (2) End-to-end scenario tests across all three repos: chat to ticket...<br>Day 13: 671 (3) Nightly automation: eval run, stale-case revalidation, retention, audit...<br>Day 13: 678 (2) Dashboards for the new features: fast-path hits and shadow... |

**Who coordinates with whom, and what each person needs first.**

| Needs | From | What (ready on) |
|---|---|---|
| M5 Deepali | M2 Gauri | 627 (Day 10) for 671; 656 (Day 11) for 671; 690 (Day 1) for 702; 694 (Day 7) for 700; 701 (Day 10) for 702 |
| M5 Deepali | M4 Priyanshu | 566 (Day 10) for 583; 582 (Day 8) for 583; 712 (Day 7) for 714; 713 (Day 6) for 714 |
| M5 Deepali | M1 Siddharaj | 625 (Day 11) for 700; 632 (Day 12) for 671; 633 (Day 12) for 678; 676 (Day 10) for 677 |
| M3 Fatema | M5 Deepali | 603 (Day 5) for 606 |
| M3 Fatema | M2 Gauri | 193 (Day 4) for 581; 391 (Day 5) for 693; 620 (Day 9) for 621; 626 (Day 10) for 680; 690 (Day 1) for 692; 690 (Day 1) for 693 |
| M3 Fatema | M1 Siddharaj | 183 (Day 5) for 629; 183 (Day 5) for 634; 628 (Day 11) for 629; 631 (Day 10) for 634 |
| M2 Gauri | M5 Deepali | 603 (Day 5) for 604; 641 (Day 10) for 646; 641 (Day 10) for 656 |
| M2 Gauri | M3 Fatema | 192 (Day 2) for 646 |
| M2 Gauri | M1 Siddharaj | 563 (Day 9) for 635 |
| M4 Priyanshu | M5 Deepali | 223 (Day 10) for 232; 642 (Day 10) for 683 |
| M4 Priyanshu | M1 Siddharaj | 632 (Day 12) for 681; 633 (Day 12) for 681 |
| M1 Siddharaj | M5 Deepali | 101 (Day 1) for 600; 641 (Day 10) for 643 |
| M1 Siddharaj | M3 Fatema | 194 (Day 8) for 194b; 622 (Day 10) for 624 |
| M1 Siddharaj | M2 Gauri | 620 (Day 9) for 625; 690 (Day 1) for 698 |

**How:** the producer posts `HANDOVER <task> merged` in the channel when the pull request is merged. The consumer replies `GOT IT` or `PROBLEM <what>` within 2 hours. Details: Part 7.3.

**How each person finishes end to end in this phase.** Each task is finished only when its done check passes (see your guide) and the pull request is merged. Then update SSOT status and the Change Log.

**Before the next phase starts (gate):**
- **Sun 20 Dec 12:00: code freeze.** After 12:00 only bug fixes with M1's approval.
- 14:00: full demo rehearsal with all scenarios (Part 7.6). Fix list in SSOT section 11.
- 17:00: M1 tags `release-20dec`, writes the final SSOT status and lists anything not done.
- Anything not Done is named in SSOT section 11 with an owner. The stretch list (Part 5) was never in the plan.

## Stretch list (not scheduled)
These tasks are set aside so the rest fits by Sun 20 Dec. Do them only if someone finishes early. If anyone slips, cut in this order: the stretch list first, then optional MCP toolbox (394), then Tier C tasks from the end of the plan.

| Task | Owner | SP | Title |
|---|---|---|---|
| 231 | M1 Siddharaj | 2 | Architecture diagram + decision records (ADRs): as-built update after Phase 1 |
| 585 | M1 Siddharaj | 1 | Bug triage and fixes before Phase 1 demo (own area) |
| 644 | M5 Deepali | 3 | [Stretch, cut first] Visual image embedding (Azure AI Vision) alongside the caption for... |
| 704 | M3 Fatema | 2 | Autonomy tests: poisoned lesson, contradicting lessons, safety-critical lesson, breaker... |
| 589 | M5 Deepali | 1 | Bug triage and fixes before Phase 1 demo (own area) |
| 703 | M1 Siddharaj | 2 | Outcome monitor and circuit breaker: per-lesson repeat-fault and failure rates; automatic... |
| 588 | M4 Priyanshu | 1 | Bug triage and fixes before Phase 1 demo (own area) |
| 586 | M2 Gauri | 1 | Bug triage and fixes before Phase 1 demo (own area) |
| 587 | M3 Fatema | 1 | Bug triage and fixes before Phase 1 demo (own area) |
| 695 | M5 Deepali | 3 | Auto-tuner (nightly): tunes bounded parameters (duplicate threshold, fast-path gate... |

The five Bug triage tasks (585 to 589) are replaced by the rule: every day from Day 11 starts with the open bug list in SSOT section 11. The architecture diagram and ADRs (231) are replaced by the final diagram and decision list in this plan.

---

# Part 6. Contracts

**Rule:** a contract is a file in the repo. You build against the file, not against another person's code. If the file says it, it is true. If the file does not say it, ask before you assume.

## 6.1 Contract list
```mermaid
flowchart LR
    FE["Frontend (M4)"] -->|"C1 API file + C4 states + C5 config"| BE["Backend (M2, M3, M5)"]
    BE -->|"C2 kb.chunks contract + C6 kb tables"| ING["Ingestion (M1)"]
    BE -->|"C3 tool schemas"| MCP["MCP servers"]
    BE -->|"C8 ports"| EXT["Foundry, Blob and mock adapters"]
    ALL["Everyone"] -->|"C7 fixtures"| FE
    ALL -->|"C7 fixtures"| BE
    class FE,BE,ING,MCP,EXT svc
    class ALL ui

    classDef ui fill:#d5f5f3,stroke:#0f766e,color:#000
    classDef svc fill:#dbeafe,stroke:#1d4ed8,color:#000
    classDef wf fill:#ede9fe,stroke:#6d28d9,color:#000
    classDef llm fill:#fce7f3,stroke:#be185d,color:#000
    classDef tool fill:#ffedd5,stroke:#c2410c,color:#000
    classDef data fill:#e0e7ff,stroke:#3730a3,color:#000
    classDef job fill:#dcfce7,stroke:#15803d,color:#000
    classDef sec fill:#fee2e2,stroke:#b91c1c,color:#000
    classDef human fill:#fef9c3,stroke:#a16207,color:#000
    classDef obs fill:#f3f4f6,stroke:#4b5563,color:#000
```

| ID | Contract | File (repo) | Owner (writes) | Consumers (read) | Approves a change |
|---|---|---|---|---|---|
| C1 | API: endpoints, request and response, errors, auth, idempotency, SSE events | `contracts/openapi/fieldserve.v1.yaml` (backend, copied read-only to frontend `contracts/`) | M1 until Phase 0 ends, then M2 | M4, M3, M5 | Owner + M4 + M1 |
| C2 | Knowledge table contract: `kb.chunks` columns, chunk id `doc:section:chunk`, `doc_type` values, `acl_role`, `product_id` | `contracts/kb_chunks.md` + the migration (backend, pinned copy in ingestion) | M1 | M1 (retrieval), M3, M5 | M1 + any backend consumer |
| C3 | MCP tool schemas: `sms-mcp` (assets, contracts, stock, tickets, work orders), `knowledge-mcp` (search, section, similar work orders) | `contracts/mcp/*.json` (backend) | M2 (sms-mcp), M1 (knowledge-mcp) | M3, M5 | Owner + M3 + M1 |
| C4 | Ticket state machine: states, transitions, who may trigger | `spec/states.yaml` (backend, copied to frontend) | M3 | M2, M4, M5 | M3 + M2 + M4 + M1 |
| C5 | Config registry: every key, type, bounds, default, owner | `config/registry.yaml` (backend) | M2 | everyone | Key owner + M2. Adding a new key needs only M2 |
| C6 | Database tables and migrations, `kb.*` tables | `app/db/migrations/` (backend) | table owner (Part 3.2) | everyone | Table owner + M1 |
| C7 | Fixtures: the shared starter dataset | `fixtures/*.json` (backend, copied to frontend) | M5 | everyone | M5 + M1 |
| C8 | Ports: LLM, Embedder, VectorStore, Guard, BlobStore, Notifier (in-app only), ServiceSystem | `app/providers/*/interface.py` (backend) | M1 | M2, M3, M5 | M1 + the adapter owner |
| C9 | Jobs and webhooks: job types and payloads, `ticket.created` webhook with HMAC | `contracts/jobs.yaml` (backend) | M3 | M2, M5, M1 | M3 + M1 |

**How read-only copies stay in step (proposed):** each repo has a `contracts/VERSION` file. A CI check (a Python program, not a shell script) compares the copy with the source version and fails on a difference. The mechanism is in the Open Questions (Part 9, Q8).

## 6.2 C1: the minimum endpoint list (M1 writes it in Phase 0)
| Group | Endpoints (method path) | Roles |
|---|---|---|
| Auth | POST /auth/login (staff: email + password; customer: registered phone + email), /auth/refresh, /auth/logout; GET /me; POST /auth/dev-login (dev only) | all |
| Config | GET /config/runtime (flags, languages, limits); admin: GET and PUT /admin/config/{key} | all; admin |
| Customer chat | POST /chat/threads; GET /chat/threads/{id}; POST /chat/threads/{id}/messages; GET /chat/threads/{id}/stream (SSE); GET /customer/tickets | customer |
| Tickets | GET /tickets (filters); GET /tickets/{id}; GET /tickets/{id}/timeline; POST /tickets/{id}/feedback | per role |
| Approvals | GET /approvals; POST /approvals/{id}/decide | lead |
| Engineer | GET /engineer/jobs; GET /engineer/jobs/{id}/visit-pack; POST /engineer/offers/{id}/accept or reject; POST /engineer/jobs/{id}/start | engineer |
| Copilot | POST /copilot/sessions; POST /copilot/sessions/{id}/messages; GET /copilot/sessions/{id}/stream (SSE) | engineer |
| Finish | POST /jobs/{id}/notes; POST /jobs/{id}/draft-log; POST /jobs/{id}/confirm-log; POST /jobs/{id}/request-review; POST /jobs/{id}/review (stars, text, fixed yes/no); POST /jobs/{id}/fix-failed | engineer; customer |
| Uploads | POST /uploads (resumable); GET /uploads/{id}; GET /uploads/{id}/link (short-lived) | per role |
| Lead | GET /lead/board; GET /lead/exceptions; GET /audit; POST /audit/{id}/undo; GET /learning/report (read-only) | lead |
| Admin | users, certifications, customer contacts: GET, POST, PUT /admin/... | admin |
| KB admin | GET /kb/documents; GET /kb/sections/{chunk_id}; GET /kb/retrieval-logs; **POST /kb/uploads; GET /kb/ingestion-runs (new)** | lead, admin |
| Notifications | GET /notifications; GET /notifications/stream (SSE) | all |
| Sync | POST /sync/batch (idempotent) | engineer |
| Health | GET /health | none |

Shared rules in the file: every error is RFC 7807; every write accepts `Idempotency-Key`; every list is paged; ids are strings; times are ISO 8601 UTC.

## 6.3 C7: the starter fixture set (M1 writes it in Phase 0, M5 grows it on Day 1)
2 product models, 10 fault codes with root causes, 3 customers with sites, 6 assets, 3 contacts with phone and email (used for customer login), 3 engineers, 3 tickets (new, in progress, closed), 1 work order, 3 knowledge chunks with citations, 2 resolved cases. The same files drive the mock-mode frontend, backend endpoint answers and tests.

## 6.4 Contract change rule (simple)
1. **A contract change is its own pull request.** It changes only the contract file, the version number and `CONTRACT_LOG.md`. Label it `contract`.
2. **Announce first.** Post in the channel: `CONTRACT CHANGE <ID>: what, why, who is affected`.
3. **Approvals needed** (see the table above). **Additive** change (new optional field, new endpoint): owner + M1 + one consumer. **Breaking** change (rename, remove, change type or meaning): owner + **every consumer** + M1.
4. **Merge the contract before the code.** Both sides then update their code within one working day. CI checks both sides against the file.
5. **Version number:** additive changes raise the minor number, breaking changes raise the major number. Both go in `CONTRACT_LOG.md`.
6. **Emergency:** M1 alone can approve if the whole team is blocked. M1 writes the log entry within 1 hour and tells everyone.
7. **Never** change a contract by editing the code and hoping. If code and contract disagree, the contract wins and the code is the bug.

## 6.5 How each repo builds alone and still fits at the end
| Repo | Builds alone using | Proves it fits by |
|---|---|---|
| Frontend | The generated client and mock mode from the fixtures | Contract test: the client builds from the current C1. Playwright runs against the real backend on integration days. |
| Backend | Fake adapters (C8), fixtures (C7), stub MCP servers (C3) | Contract test: every endpoint in C1 answers and matches. MCP contract tests (FSA-395). |
| Ingestion | The Fake embedder, a Fake vector store, the sample corpus | Contract test: the kb.chunks contract and chunk id are checked in both CI pipelines (FSA-672). |

---

# Part 7. How we stay in sync every day

## 7.1 Daily rhythm (times are proposed; change them in the Decision Log)
| Time | What | Who | How long |
|---|---|---|---|
| 09:30 | **Stand-up.** Each person says: done yesterday, doing today, blocked by. | All | 10 min, voice or written in the channel |
| 09:40 | **Pull.** Pull `main` in every repo you touch. Run the tests once. | Each person | 5 min |
| 13:30 | **Mid-day sync.** Pull `main` again. Merge it into your branch. Post blockers. | Each person | 5 min |
| 18:00 | **Merge window closes.** Open pull requests must be reviewed. | Reviewers | |
| 18:30 | **End-of-day update.** Update SSOT status, Change Log, and post `EOD: done / not done / blocked`. | Each person | 10 min |
| 18:45 | **Main check.** M1 checks CI on `main` and posts `MAIN GREEN` or `MAIN RED <why>`. | M1 | 5 min |

## 7.2 Written stand-up format
```
DONE: FSA-720
TODAY: FSA-165, FSA-540
BLOCKED: none  (or: BLOCKED FSA-122 needs fixtures from M5, need by 11:00)
```

## 7.3 Handing work over
1. Finish your task. Pull request merged to `main`. CI green.
2. Post in the channel: `HANDOVER FSA-113 merged. Use: <one line how to use it>. Contract change: none.`
3. The receiver replies `GOT IT` or `PROBLEM <what>` within 2 hours.
4. If the receiver finds a problem, the producer fixes it first before starting new work.
5. Update SSOT section 6 (status) and section 7 (contract versions) the same day.

## 7.4 Blockers
1. **Raise a blocker within 30 minutes** of being stuck. Do not wait for stand-up.
2. Post: `BLOCKED FSA-<n> by <who or what>. I need <what> by <time>.`
3. The person named replies within **1 hour**. If no reply, M1 decides within **2 hours**.
4. While blocked: switch to **fixtures or mock mode** and continue, or take the next task in your list. Never sit idle.
5. Write the blocker in SSOT section 11. Close it when solved.

## 7.5 Avoiding overwriting each other
- **One owner per folder** (SSOT section 2, and CODEOWNERS). Only the owner changes it. Need a change in someone else's folder? Open a pull request and ask the owner to review. Or ask the owner to do it.
- **One branch per task.** Small pull requests, under one day of work.
- Pull `main` at 09:40 and 13:30. Merge `main` into your branch before you open the pull request.
- **Shared files** need care. Change them only with the rule shown:

| Shared file | Rule |
|---|---|
| `contracts/*` | Part 6.4 |
| `app/db/migrations/*` | One linear chain. Pull `main` right before you create a migration. If two migrations clash, the later pull request rebases and renames its revision. Apply only from `main` (Part 3.4). |
| `config/registry.yaml` | Add your keys at the end of your own section. M2 reviews. |
| `fixtures/*` | M5 owns. Ask M5 to add data. |
| `SSOT.md`, `CHANGELOG.md` | Edit **only your own rows and your own entries**. Do not reformat. |
| `package.json`, `pyproject.toml`, lock files | Add a package only with M1's approval. Never regenerate the whole lock file. |

- Never force-push to `main`. Never rewrite history on a branch someone else uses.

## 7.6 Joining and testing everything before 20 Dec
| When | What | Who runs it | Pass means |
|---|---|---|---|
| Every merge | CI: lint, type-check, unit tests, contract tests | CI | Green |
| Every day 18:45 | `main` check | M1 | MAIN GREEN |
| **Sat 12 Dec 15:00** | **Integration Day 1** (Part 5, Phase 2) | M1 leads, all join | Steps 1 to 5 pass on real data |
| **Wed 16 Dec** | **Integration Day 2** (Part 5, Phase 3) | M1 leads, all join | All listed steps pass, or each failure has an owner |
| Sun 20 Dec 12:00 | **Freeze** | M1 | Only approved bug fixes after this |
| Sun 20 Dec 14:00 | **Demo rehearsal** with the scenarios below | All | Each scenario run twice with no manual fix |
| Sun 20 Dec 17:00 | **Release tag** and final status | M1 | Tag `release-20dec` exists |

**Demo scenarios (the 5 to 6 teammates play the customers and engineers):**
- S1: customer reports a fault in chat, ticket and work order are created, the lead approves a high-cost one.
- S2: engineer asks the Copilot, gets a cited answer and a safety procedure as written.
- S3: engineer finishes the job, the customer gets an in-app alert, submits the review, the work order closes (and a no-review case closes after 48 hours).
- S4: the same case twice, the second one is linked and not ingested again.
- S5: a failed fix becomes a lesson and the next recommendation changes.
- S6: the app works offline and syncs.
- S7: a lead uploads a manual on the Knowledge page; it is ingested and the Copilot cites it.
- S8: an estimate with a wrong sum is caught by the checker and corrected, or saved as a draft that needs review.

**Integration captain:** on each integration day M1 runs the steps and writes each result in SSOT section 10. Each step has a named owner who fixes failures in that step.

---

# Part 8. Things missing from the plan (suggestions only, NOT added)

I will not add any of these until you approve. Reply with the numbers you want.

| # | Suggestion | Why |
|---|---|---|
| S-1 | **Shared secrets method.** Decide how the team gets keys and the DB password (Key Vault or another way). Until you decide, M1 sends dev values privately. | Without it, someone pastes secrets into chat or the repo |
| S-2 | **Foundry quota and spending limit.** Five people and nightly tests share one quota. Add a per-day cost alert and a rule for large test runs. | One person's test run can stop everyone |
| S-3 | **Test-data reset program** (Python). Removes only rows tagged `[T-..]` and `test_`. M1 runs it. | The shared DB gets messy |
| S-4 | **A deployed shared dev environment early** (backend and frontend URLs). Today FSA-103, 604 and 726 land mid-plan. | Integration is easier against one URL |
| S-5 | **One person on call per integration day** who can restart services and apply migrations. | Avoids waiting for M1 |
| S-6 | **Phone numbers and emails of the teammates** registered as customer contacts for login tests, plus which phones are the PWA test devices. | Login and device tests need real contacts |
| S-7 | **The corpus handover date and format** (manuals, SOPs, bulletins). | M1 needs it for FSA-541 to 546 |
| S-8 | **A written demo script owner and rehearsal slot earlier** than Day 15 . | The demo is the deadline |
| S-9 | **Laptop operating systems.** If some are Windows, path and line-ending rules go in the README. | Avoids "works on my machine" |
| S-10 | **Pre-commit checks** (lint and format run before each commit) so CI does not fail on style. | Saves review time |
| S-11 | **A central log view** (Application Insights) available from Day 2, not Day 5 (FSA-106). | Debugging a shared system without logs is slow |
| S-12 | **A rule for who can approve a pull request touching safety text** (SOP display, safety guard). Suggest M1 plus M3. | Safety rules must not change by accident |

---

# Part 9. Open questions for M1

Answer these. Defaults apply until you change them. None of them blocks Phase 0 except Q4 and Q9.

| # | Question | Default used in this plan |
|---|---|---|
| Q1 | **Customer login without any code.** Phone + email only checks that the contact is registered; anyone who knows both could log in. Add a password set by admin? | As decided: phone + email. Revisit before the demo. |
| Q2 | **Shared database rules** in Part 3.4. Approve or change. | Part 3.4 as written |
| Q3 | **Privacy tasks.** FSA-655 consent records, 656 retention job, 657 consent line, 684 privacy tests. Keep? (Legal review FSA-658 is removed.) | Keep, Tier B |
| Q4 | **Azure resources.** Do the Postgres server (with `vector` allowed), Blob, Foundry, Content Safety, and the app server exist? Who creates the missing ones? | M1 creates Postgres and Blob tonight. M5 does the rest on Day 1 (FSA-101). |
| Q5 | **Corpus.** When do M1 receive the manuals, SOPs and bulletins? Task FSA-155 (generate the corpus) is owned by M3 in the tracker. Does it stay, or is the corpus already done? | Corpus exists. FSA-155 becomes 'hand over the existing corpus and mark gold sections' (3 SP). |
| Q6 | **Weekends.** Is everyone working Sun 13 Dec and Sun 20 Dec and every day in between? | Yes, 14 days |
| Q7 | **M1 capacity.** M1 has the most Tier A work and review duties. I used 6 SP per day for M1. M1 has 83 of 84 SP in 14 days, so there is no slack. Three M1 tasks moved to M3/M4/M2 (566, 681, 635) and two to M4/M5 (354, 700). Accept? | Accept the dates (decision D-004 keeps tracker owners). |
| Q8 | **How the repos share contract files.** Each repo keeps a read-only copy of the files it consumes and a CI check compares versions. Or another way. | Copy plus version check (a Python program in CI) |
| Q9 | **Phase 0 mock library and the generated-client tool** for the frontend. You choose while building. Log it as a decision. | You decide tonight |
| Q10 | **Tier list.** I ranked tasks as Tier A (core flow), B (important extras), C (hardening). Is the Tier A list right? It decides what is built first. The full list is in SSOT section 6. | Tier A as in SSOT |
| Q11 | **Reviewers.** Any teammate except the author reviews. M1 also approves contract and migration pull requests. Approve? | As written (Part 2.4) |
| Q12 | **Meeting times** in Part 7.1. | As written |
| Q13 | **Sunday 20 Dec demo time and place.** | Not set |
| Q14 | **Where the team documents live** (SSOT, Change Log, Contract Log, Decision Log). Three repos, but one set of documents. | Backend repo, folder `team/`. Frontend and ingestion changes are logged there too, through a pull request. |
| Q15 | **Embedding model and vector size** (Foundry). The `vector` index limit is 2,000 dimensions; larger models need reduced size or `halfvec`. | M1 picks on Day 1. Default: a 1,536-dimension model. |
| Q16 | **RLS scope.** Which tables get row level security first. | `kb.*` and the agent role first, then customer-scoped tables (FSA-721 decides) |
| Q17 | **Calculator tool location.** | Own tool set in the MCP layer, not in the toolbox |
| Q18 | **Hosting target** for the single server (VM or other native service). Not fixed. | Plan is target-neutral. Decide before Day 5 (FSA-103 needs it). |
| Q19 | **Ingestion trigger.** Upload page queues an `ingest_run` job that the worker runs. Ingestion repo stays separate. | As written |
| Q20 | **Frontend copy.** Backend CI downloads the frontend build and copies it into the package. | As written |

## Task text I corrected so it matches your decisions
These task titles still described a human approving learning, or local Docker. I changed them in this plan only. The tracker file (v6) still has the old text until you approve.

| Task | Change |
|---|---|
| FSA-102 | Done by M2 but dropped: no containers. |
| FSA-101, 103, 104, 105, 107, 371, 600, 604, 605, 352, 354 | Rewritten for pgvector, Foundry and single-server hosting (no containers, no Static Web Apps) |
| FSA-372 | Removed (Front Door and WAF) |
| FSA-162, 165, 166, 175, 194b, 550, 672 | Rewritten for pgvector, adapters and the estimate checker |
| FSA-194, 194b, 564, 566, 631, 643 | 'Lead approval' and 'approved' replaced by 'automatic gates' and 'gate-passed' |
| FSA-212 | Approvals queue is for money only (draft work orders over the cost threshold) |
| FSA-582 | Playwright covers cost approval, not KB approval |

## New tasks added in this version
| Task | What | Owner |
|---|---|---|
| FSA-720 | pgvector migration (`kb.chunks`) | M1 |
| FSA-721 / 722 / 723 | RLS design, roles and policies, leakage tests | M1 / M2 / M5 |
| FSA-724 | Calculator tool set | M2 |
| FSA-725 | Estimate and priority node | M3 |
| FSA-726 | Serve built frontend from the backend + CI copy | M2 |
| FSA-727 | Backend upload API + `ingest_run` job | M1 |
| FSA-728 | Knowledge upload page (frontend) | M4 |

## Tasks removed from the schedule
| Tasks | Why |
|---|---|
| FSA-501 to 507, 511 to 517, 521, 234, 520, 525 | Planning, requirements and design documents are done or are replaced by this file and Phase 0 (DB design is Part 3, the OpenAPI file is Phase 0) |
| FSA-111, 112, 201, 570 | Built by M1 in Phase 0 |
| FSA-658 | Legal and HR review removed by D-014 |
| FSA-102, 113, 392a, 613 | Done by M2 Gauri |
| FSA-231, 585 to 589, 644, 695, 703, 704 | Stretch list (not scheduled), see Part 5 |


---

# Part 10. Guide for M1 Siddharaj

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 47 tasks, 83 SP. All of it is planned by Day 14 (Sun 20 Dec).

### 1. Your scope
You are the lead and the integrator. Tonight you build Phase 0. After that you own the **whole ingestion repo**, **retrieval** (hybrid search, knowledge MCP server, citations), the **learning loop** (case builder, duplicate checks, publish) and the **self-healing logic** (scoring, lessons, automatic gates, outcome monitor). You also own the contracts, the Single Source of Truth, the integration days and the final demo.

### 2. What you own
**Folders:**
- ingestion repo (everything)
- backend: `app/modules/retrieval/`, `app/modules/learning/`, `app/modules/feedback/`, `app/modules/mcp/servers/knowledge/`
- `contracts/kb_chunks.md`, `app/providers/*/interface.py` (C2, C8)
- `team/` documents (approve every edit to SSOT structure)

**Tables:** `kb.*`, `app.resolved_cases`, `app.case_links`, `app.lessons`, `app.recommendations`, `app.recommendation_outcomes`, `app.retrieval_logs`

**Contracts:** C2 index schema, C8 ports, C3 `knowledge-mcp` (and you approve every contract change)

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

### 3. What you get from Phase 0
- You built it. Check Part 4.3 and the hand-off message before Day 1.

### 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 541 | 155 Corpus: hand over the existing manuals, SOPs and... | M3 Fatema | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 165 | 101 Provision Azure resource group (India regions)... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 164 | 154 300 historical work orders generated from the... | M5 Deepali | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 182 | 156 60 labelled tickets with ground truth (+ ~10... | M5 Deepali | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 546 | 154 300 historical work orders generated from the... | M5 Deepali | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 727 | 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M3 Fatema | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 560 | 193 Settle job: on review submitted or 48 h without... | M2 Gauri | Day 4 (Thu 10 Dec) | Take the next task and raise a blocker |
| 560 | 116 Postgres job queue (jobs table, FOR UPDATE SKIP... | M3 Fatema | Day 2 (Tue 8 Dec) | Take the next task and raise a blocker |
| 564 | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 194b | 194 Settle: a closed work order creates a CANDIDATE... | M3 Fatema | Day 8 (Mon 14 Dec) | Take the next task and raise a blocker |
| 624 | 622 Failure capture API: engineer "fix did not work"... | M3 Fatema | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 625 | 620 Migration: recommendations... | M2 Gauri | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 600 | 101 Provision Azure resource group (India regions)... | M5 Deepali | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 698 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Take the next task and raise a blocker |
| 643 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 720 pgvector migration: extension, kb.chunks (text... | M2 Gauri | 722 | Day 2 (Tue 8 Dec) (they use fixtures first) |
| 721 RLS design note: DB roles (app, agent, worker... | M2 Gauri | 722 | Day 2 (Tue 8 Dec) |
| 162 Hybrid retrieval in PostgreSQL: one SQL for... | M3 Fatema | 173 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 162 Hybrid retrieval in PostgreSQL: one SQL for... | M4 Priyanshu | 168 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 545 Upserter: id doc:section:chunk, content-hash... | M3 Fatema | 194 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 545 Upserter: id doc:section:chunk, content-hash... | M2 Gauri | 552 | Day 4 (Thu 10 Dec) (they use fixtures first) |
| 182 Copilot vision_extract for error-screen / label... | M5 Deepali | 640 | Day 5 (Fri 11 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 629 | Day 5 (Fri 11 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 634 | Day 5 (Fri 11 Dec) |
| 183 Copilot fix path: query_rewrite + knowledge-mcp... | M3 Fatema | 669 | Day 5 (Fri 11 Dec) |
| 184 Copilot cited_answer with [S#] citations +... | M3 Fatema | 222 | Day 5 (Fri 11 Dec) |
| 166 Provider adapters (LLM, Embedder, VectorStore... | M3 Fatema | 420 | Day 6 (Sat 12 Dec) (they use fixtures first) |
| 393 knowledge-mcp server: search_documents... | M5 Deepali | 395 | Day 7 (Sun 13 Dec) |
| 727 Backend upload API (admin and lead only): store... | M4 Priyanshu | 728 | Day 7 (Sun 13 Dec) (they use fixtures first) |
| 612 Design fast path: tier 1 exact + symptom match... | M2 Gauri | 620 | Day 8 (Mon 14 Dec) |
| 563 Semantic near-duplicate check: embed the case... | M2 Gauri | 635 | Day 9 (Tue 15 Dec) |
| 564 Duplicate outcome: do not ingest; link the work... | M4 Priyanshu | 566 | Day 9 (Tue 15 Dec) |
| 564 Duplicate outcome: do not ingest; link the work... | M2 Gauri | 626 | Day 9 (Tue 15 Dec) |
| 631 Fast path tier 2: one vector search over active... | M3 Fatema | 634 | Day 10 (Wed 16 Dec) |
| 676 Acceptance criteria with the manager: measurable... | M5 Deepali | 677 | Day 10 (Wed 16 Dec) |
| 625 Entry scoring: success / failure counts, caution... | M5 Deepali | 700 | Day 11 (Thu 17 Dec) |
| 628 Retrieval returns worked AND failed cases and... | M3 Fatema | 629 | Day 11 (Thu 17 Dec) |
| 632 Staleness: cases store source document versions... | M5 Deepali | 671 | Day 12 (Fri 18 Dec) |
| 632 Staleness: cases store source document versions... | M4 Priyanshu | 681 | Day 12 (Fri 18 Dec) |
| 633 Shadow mode: run full RAG in the background for... | M5 Deepali | 678 | Day 12 (Fri 18 Dec) |
| 633 Shadow mode: run full RAG in the background for... | M4 Priyanshu | 681 | Day 12 (Fri 18 Dec) |
| 565 Recurring-issue recommendation: Triage and... | M4 Priyanshu | 572 | Day 14 (Sun 20 Dec) (they use fixtures first) |

### 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 7 Dec (Phase 1), 6 SP
- **524** (2 SP, tier A) Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS; shared contracts (index schema, OpenAPI)
  - Where: backend: see module in SSOT
  - Done when: Three repos exist with README, CI stub and owners
  - Why: Three repos need one shared base so nobody waits.
  - How (sub-tasks):
    1. Create the three repos.
    2. Add CODEOWNERS and the pull request template.
    3. Add the shared contract files.
    4. Protect main.
    5. (Phase 0 covers this; tick it when the tag exists.)
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **540** (2 SP, tier A) Ingestion repo bootstrap: package layout, config, CLI (ingest run), lint + test CI, Fake providers
  - Where: ingestion: repo root, ingest/cli.py, ingest/config.py
  - Done when: ingest run --dry-run works locally with fakes
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 524
- **541** (2 SP, tier A) Source loader: read corpus from Blob / local folder, manifest per document (doc_id, product_id, acl_role, version)
  - Where: ingestion: ingest/loaders
  - Done when: Every corpus file appears once in the manifest with its ACL role
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 155 (M3, Day 4)
  - After your own: 540

### Day 2: Tue 8 Dec (Phase 1), 6 SP
- **542** (3 SP, tier A) Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes
  - Where: ingestion: ingest/parsers
  - Done when: Every section has a stable section_ref; sample of 10 sections checked by hand
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 541
- **720** (2 SP, tier A) pgvector migration: extension, kb.chunks (text, vector, tsvector, ACL columns), HNSW + GIN indexes, kb.documents link
  - Where: backend: app/db/migrations (kb.chunks)
  - Done when: Migration runs up and down; one test row returns from vector and keyword search
  - Why: The knowledge base lives inside PostgreSQL now. It needs a table.
  - How (sub-tasks):
    1. Write one Alembic migration: enable `vector`, create `kb.chunks` (text, embedding, tsvector, acl_role, product_id), HNSW index on the vector, GIN index on the tsvector.
    2. Run up and down.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 540
- **721** (1 SP, tier A) RLS design note: DB roles (app, agent, worker, ingest, migrator), per-transaction context, policy list per table, FORCE RLS
  - Where: docs/RLS.md in the backend repo
  - Done when: Note reviewed by Gauri and Fatema; table list agreed
  - Why: Row level security must be planned before it is coded.
  - How (sub-tasks):
    1. Write a one-page note: DB roles, the per-request setting, which tables get policies, which role may do what.
    2. Review with M2 and M3.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 3: Wed 9 Dec (Phase 1), 6 SP
- **165** (2 SP, tier A) Ingestion repo: VectorStore interface + pgvector store (kb.chunks) + FakeVectorStore; table schema is the contract shared with the backend
  - Where: ingestion: ingest/providers
  - Done when: Index created from code; search via interface works with Fake and Azure
  - Why: Ingestion and backend must agree on the table.
  - How (sub-tasks):
    1. Define a VectorStore interface.
    2. Write the pgvector implementation over `kb.chunks`.
    3. Write a Fake for tests.
    4. Keep the table schema as the shared contract.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 101 (M5, Day 1)
  - After your own: 720
- **543** (2 SP, tier A) Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL)
  - Where: ingestion: ingest/chunking
  - Done when: No chunk crosses a section; overlap verified by test
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 542
- **544** (2 SP, tier A) Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake embedder for tests
  - Where: ingestion: ingest/embedding
  - Done when: Run with Azure and with Fake gives the same chunk ids
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 543, 165

### Day 4: Thu 10 Dec (Phase 2), 6 SP
- **162** (3 SP, tier A) Hybrid retrieval in PostgreSQL: one SQL for full-text rank + pgvector rank + ACL filter, merged by rank fusion (RRF) in code
  - Where: backend: app/modules/retrieval
  - Done when: Top-4 contains the gold section for ≥ 90 % of the 40 dev Q&A; restricted docs never returned to the wrong role
  - Why: Search is the heart of the Copilot.
  - How (sub-tasks):
    1. Write one SQL: full-text rank, vector rank, ACL filter.
    2. Merge the two ranks with rank fusion (RRF) in Python.
    3. Return top 8 with chunk ids.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 545
- **164** (1 SP, tier A) Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved cases from the KB through hybrid search
  - Where: backend: app/modules/retrieval
  - Done when: Returns ≥ 3 similar closed WOs for a seeded fault
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 154 (M5, Day 2)
- **545** (2 SP, tier A) Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register kb.documents and an ingest run record
  - Where: ingestion: ingest/store
  - Done when: Running twice changes nothing; stale chunks removed on re-run
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 544, 165

### Day 5: Fri 11 Dec (Phase 2), 6 SP
- **182** (1 SP, tier A) Copilot vision_extract for error-screen / label photos (attachment_id)
  - Where: backend: app/modules/agents/graphs/copilot
  - Done when: Error code read correctly on sample photos
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 156 (M5, Day 2)
- **183** (2 SP, tier A) Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source
  - Where: backend: app/modules/agents/graphs/copilot + app/modules/retrieval
  - Done when: Out-of-corpus question → explicit “no reliable source”
  - Why: Agents reach systems only through tools. Tools are allow-listed and audited.
  - How (sub-tasks):
    1. Write the tool schema first.
    2. Build the tool.
    3. Allow it for named graphs only.
    4. Test scope and the Tool Gateway.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162
- **184** (3 SP, tier A) Copilot cited_answer with [S#] citations + verifier + canary scan
  - Where: backend: app/modules/agents/graphs/copilot + app/modules/retrieval
  - Done when: Zero unverifiable citations on 40-question set
  - Why: Engineers need answers they can check.
  - How (sub-tasks):
    1. Build the answer with [S#] citations.
    2. A verifier checks every citation exists in the retrieved sections.
    3. A canary scan blocks restricted text.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 183

### Day 6: Sat 12 Dec (Phase 2), 6 SP
- **166** (3 SP, tier A) Provider adapters (LLM, Embedder, VectorStore, Guard, Mailer, Blob) for Foundry + 10 s timeout / 3-failure switch; any stack swappable by config
  - Where: backend: app/providers (adapters) and ingestion: ingest/providers
  - Done when: /healthz shows active providers; degraded banner appears when one is down
  - Why: Any stack must be swappable. Adapters make that true.
  - How (sub-tasks):
    1. One interface per service (LLM, Embedder, VectorStore, Guard, Mailer, Blob).
    2. One Foundry adapter and one Fake each.
    3. Select by config.
    4. Add a 10 second timeout and a switch after 3 failures.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 165
- **546** (2 SP, tier A) Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolved cases into dev; validation report (counts, orphans, 10 spot searches)
  - Where: ingestion: ingest/pipeline.py (run once, result in reports/)
  - Done when: Report shows 0 orphans and the 10 spot searches return the right section
  - Why: The Copilot needs real knowledge loaded.
  - How (sub-tasks):
    1. Run the full pipeline on the corpus and the 300 historical work orders.
    2. Write a report: counts, orphans, 10 spot searches.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 154 (M5, Day 2)
  - After your own: 545
- **549** (1 SP, tier A) ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in restricted bulletins
  - Where: ingestion: ingest/tagging
  - Done when: Leakage canary never appears in a customer-role search
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 543

### Day 7: Sun 13 Dec (Phase 3), 6 SP
- **393** (2 SP, tier A) knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry
  - Where: backend: app/modules/mcp/servers/knowledge
  - Done when: Uncertified token never receives restricted chunks
  - Why: The Copilot reads knowledge through one tool.
  - How (sub-tasks):
    1. Expose `search_documents`, `get_section`, `similar_work_orders`, `propose_kb_entry` as MCP tools over the retrieval code.
    2. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162
- **523** (2 SP, tier A) Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and continuous learning flow with the duplicate rule (fingerprint + semantic threshold)
  - Where: docs/ (design note in the ingestion repo)
  - Done when: Flow diagram + duplicate-rule decision table agreed with Fatema and Gauri
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **727** (2 SP, tier A) Backend upload API (admin and lead only): store file in Blob, register document, enqueue ingest_run job; status endpoint
  - Where: backend: app/modules/kb_admin + app/jobs (ingest_run)
  - Done when: Upload starts ingestion; status shows done or errors
  - Why: Admin and lead must be able to load documents without a developer.
  - How (sub-tasks):
    1. Add an upload endpoint (admin and lead only).
    2. Save the file in Blob.
    3. Register it in `kb.documents`.
    4. Queue an `ingest_run` job.
    5. Add a status endpoint.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 116 (M3, Day 2)
  - After your own: 545

### Day 8: Mon 14 Dec (Phase 3), 6 SP
- **522** (2 SP, tier B) Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF), top-8 to top-4, citations, confidence formula
  - Where: docs/ (design note)
  - Done when: One page per step with inputs, outputs and failure path
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **550** (2 SP, tier A) Query rewrite + embed query + same-SQL filter for active documents and role access (RLS as backstop)
  - Where: backend: app/modules/retrieval
  - Done when: A document deactivated in Postgres never reaches the answer
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162, 166
- **560** (1 SP, tier B) Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks it up (retries, dead-letter)
  - Where: backend: app/modules/learning
  - Done when: Closing a work order enqueues exactly one learn_case job
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 193 (M2, Day 4); needs 116 (M3, Day 2)
- **612** (1 SP, tier B) Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow comparison
  - Where: docs/ (one-page note in the repo)
  - Done when: Decision table for hit / miss / blocked
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 522

### Day 9: Tue 15 Dec (Phase 3), 6 SP
- **561** (2 SP, tier B) Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix steps, parts, hours) with personal data removed
  - Where: backend: app/modules/learning
  - Done when: Summary passes schema validation; no names, phones or emails in the text
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 560
- **562** (1 SP, tier B) Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same fingerprint means the case is NOT ingested again
  - Where: backend: app/modules/learning
  - Done when: Second identical case is skipped; fingerprint stored with the existing entry
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 561
- **563** (2 SP, tier B) Semantic near-duplicate check: embed the case, search resolved cases of the same model + fault code; similarity at or above the threshold (default 0.92, admin-tunable)...
  - Where: backend: app/modules/learning
  - Done when: A reworded copy of an existing case is detected as duplicate
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 562, 165
- **564** (1 SP, tier B) Duplicate outcome: do not ingest; link the work order to the existing entry and raise its occurrence count. Novel outcome: create a candidate entry; automatic gates...
  - Where: backend: app/modules/learning
  - Done when: Duplicate leaves the index unchanged; novel case appears in the approvals queue
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 194 (M3, Day 8)
  - After your own: 563

### Day 10: Wed 16 Dec (Phase 3), 6 SP
- **547** (1 SP, tier B) Incremental re-ingest: only changed documents (content hash), single-document mode used by the KB admin re-ingest button
  - Where: ingestion: ingest/pipeline.py
  - Done when: Changed document re-indexed in under 1 min; unchanged documents skipped
  - Why: The knowledge base must be loaded from documents, the same way every time.
  - How (sub-tasks):
    1. Build the step in the ingestion repo.
    2. Keep chunk ids stable.
    3. Run it twice and check nothing changes.
    4. Use the Fake embedder in tests.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 545
- **630** (2 SP, tier B) Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top 2 alternatives + success rate shown
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Wrong-fault-code case is not returned as the answer
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 612, 164
- **631** (2 SP, tier B) Fast path tier 2: one vector search over active (gate-passed) resolved cases only, threshold and gate (active, good record, no failure flag)
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Unapproved or failed cases never come back
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 630, 165
- **676** (1 SP, tier B) Acceptance criteria with the manager: measurable targets (diagnosis accuracy on the real-engineer set, auto-triage rate, safety refusals) and the demo scenarios
  - Where: docs/ (one-page note in the repo)
  - Done when: Targets and scenarios signed off
  - Why: Write the decision down before anyone builds on it.
  - How (sub-tasks):
    1. Write a one-page note in `docs/`.
    2. List the options and the choice.
    3. Name the owner of each part.
    4. Ask the affected people to review it.
    5. Link it in SSOT.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 11: Thu 17 Dec (Phase 4), 6 SP
- **194b** (1 SP, tier C) Settle to ingestion path: publish a gate-passed KB entry: embed + insert into pgvector (kb.chunks) and register in kb.documents (backend continuous-ingestion pipeline)
  - Where: backend: app/modules/learning (publish) + app/providers
  - Done when: Approved entry is retrievable by hybrid search within 1 min; failure leaves the entry pending
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 194 (M3, Day 8)
  - After your own: 545
- **624** (2 SP, tier B) reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied cause and fix; lesson without engineer facts is held, never published
  - Where: backend: app/jobs + app/modules/feedback
  - Done when: Lesson matches the engineer text; invented cause is rejected by the check
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 622 (M3, Day 10)
  - After your own: 561
- **625** (2 SP, tier B) Entry scoring: success / failure counts, caution flag after 1 attributed failure, demotion only after repeated failures, confidence penalty
  - Where: backend: app/modules/feedback
  - Done when: One failure never demotes a good fix
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 620 (M2, Day 9)
  - After your own: 624
- **628** (1 SP, tier B) Retrieval returns worked AND failed cases and exposes an "already tried" block to the graphs
  - Where: backend: app/modules/retrieval
  - Done when: Failed entry appears with its failure note
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 625, 164

### Day 12: Fri 18 Dec (Phase 4), 6 SP
- **600** (2 SP, tier B) Ingestion repo packaging: Python package + ingest_run entry point; CI test and publish; the job runs on the app server when started from the upload page or a command
  - Where: ingestion: ingest/cli.py + .github/workflows
  - Done when: Merge to main builds the job; a manual run starts from the portal or CLI
  - Why: Ingestion runs from the upload page. It needs to be a packaged job.
  - How (sub-tasks):
    1. Make `ingest_run` an entry point.
    2. CI tests it and publishes the package.
    3. The worker starts it when an upload job arrives.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 101 (M5, Day 1)
  - After your own: 540
- **632** (2 SP, tier B) Staleness: cases store source document versions; a changed document marks them stale; automatic re-validation job
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Updated bulletin makes dependent cases stale within one run
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 631, 547
- **633** (2 SP, tier B) Shadow mode: run full RAG in the background for fast-path hits, compare and log disagreement and timings
  - Where: backend: app/modules/retrieval/fastpath
  - Done when: Disagreement rate and latency visible per tier
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 631, 162

### Day 13: Sat 19 Dec (Phase 4), 6 SP
- **548** (2 SP, tier B) Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fake vs Azure parity
  - Where: ingestion: tests/
  - Done when: Tests run in the ingestion repo CI and pass
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 545
- **601** (1 SP, tier B) Run the initial bulk ingestion on the deployed environment and smoke-test retrieval
  - Where: ingestion: jobs/ + Azure (record result in SSOT)
  - Done when: Deployed API answers 5 sample questions with citations
  - Why: Prove the deployed system answers from the loaded knowledge.
  - How (sub-tasks):
    1. Run the bulk ingestion on the server.
    2. Ask 5 sample questions.
    3. Check each answer has citations.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 600, 546
- **672** (1 SP, tier C) Contract tests: kb.chunks table contract and chunk id checked in both the ingestion and backend CI
  - Where: backend: .github/workflows + infra/
  - Done when: Schema change fails the other repo build
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 524, 545
- **698** (2 SP, tier B) Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the database; ingestion registers new ones; no code deploy
  - Where: ingestion: ingest/store + backend: app/modules/core (catalogue tables)
  - Done when: New fault code appears in retrieval and vision checks after ingestion only
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 690 (M2, Day 1)
  - After your own: 545

### Day 14: Sun 20 Dec (Phase 4), 5 SP
- **163** (1 SP, tier B) Section viewer API (ACL-checked) behind citation chips
  - Where: backend: app/modules/retrieval + app/api/v1
  - Done when: Forbidden section → 404 (not 403) to avoid existence leak
  - Why: Answers must come from approved knowledge, with proof.
  - How (sub-tasks):
    1. Filter by role and active status in the same query.
    2. Return chunk ids.
    3. Log every search.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 162
- **565** (2 SP, tier B) Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix, parts, occurrence count) when the same issue comes again
  - Where: backend: app/modules/agents + app/modules/retrieval
  - Done when: Second ticket with the same fault shows the earlier fix as a cited recommendation
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 564, 164
- **643** (2 SP, tier B) Index gate-passed image cases (caption + text embedding, doc_type image_case) and similar-case lookup by photo description
  - Where: backend: app/modules/images + app/modules/learning
  - Done when: Lookup returns earlier cases with photos
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 641 (M5, Day 10)
  - After your own: 194b

### 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 182, they need 393, they need 625, they need 632, they need 633, they need 676 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 162, they need 166, they need 183, they need 184, they need 545, they need 628 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 545, they need 563, they need 564, they need 612, they need 720, they need 721 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 162, they need 564, they need 565, they need 632, they need 633, they need 727 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

### 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

### 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo and the ingestion repo.
2. Follow README steps 1 to 6. Ask M1 privately for the `.env` values.
3. Run the tests. All pass.
4. Start the API. Open `/health`. Call the dev login for your role.
5. Run your module's Fake-adapter test.
6. **Do not run any migration.** Tables already exist. Migrations follow Part 3.4.
7. Post `READY` or `BLOCKED <why>` in the channel.

### 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

### Stretch tasks (not scheduled; do them only if you finish early)
- 231 (2 SP) Architecture diagram + decision records (ADRs): as-built update after Phase 1
- 585 (1 SP) Bug triage and fixes before Phase 1 demo (own area)
- 703 (2 SP) Outcome monitor and circuit breaker: per-lesson repeat-fault and failure rates; automatic disable and...

### 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.


---

# Part 11. Guide for M2 Gauri

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 48 tasks, 90 SP. All of it is planned by Day 14 (Sun 20 Dec).
**Already done (Day 1 of the old plan):** 113 Auth, 392a sms-mcp schemas and stub, 613 approval-automation design. 102 (Dockerfile) is done but **dropped**: we do not use containers now. Merge your finished work onto the new Phase 0 skeleton in the first hour of Day 1.

### 1. Your scope
You own the **core backend**: login and roles, the config service, the mock service system (the system of record for tickets and work orders), the Tool Gateway (the only safe way for agents to change data), the `sms-mcp` server, approvals, audit and undo, the Settle job, customer review, the sync API, privacy and the policy engine.

### 2. What you own
**Folders:**
- backend: `app/modules/auth/`, `app/modules/mock_sms/`, `app/modules/tool_gateway/`, `app/modules/mcp/` (client and `servers/sms`), `app/core/` config, `app/modules/sync/`
- `config/registry.yaml`
- `contracts/mcp/sms-mcp.json`

**Tables:** `app.users`, `app.refresh_tokens`, `app.config_*`, `app.policy_rules`, `app.safety_tags`, `app.approvals`, `app.audit_log`, `app.idempotency_keys`, `app.signoffs`, `app.consents`, `svc.tickets`, `svc.work_orders`, `svc.work_order_parts`, `svc.depots`, `svc.stock`

**Contracts:** C1 (after Phase 0), C3 `sms-mcp`, C5 config registry

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

### 3. What you get from Phase 0
- Backend repo with the app, the migration with **every table already created**, ports with Fake adapters, the config service skeleton, endpoints answering from fixtures, graph shells, MCP stubs, worker entry, CI green.
- All contracts in `contracts/` and the fixtures in `fixtures/`.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start.

### 4. What you depend on, and who depends on you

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

### 5. What to do each day, and where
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

### 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 103, they need 122, they need 141, they need 158b, they need 158c, they need 392 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 121, they need 122, they need 141, they need 144, they need 193, they need 391 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 143, they need 144, they need 331, they need 627, they need 646, they need 655 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 193, they need 620, they need 690, you need 545, you need 563, you need 564 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

### 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

### 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo.
2. Follow README steps 1 to 6. Ask M1 privately for the `.env` values.
3. Run the tests. All pass.
4. Start the API. Open `/health`. Call the dev login for your role.
5. Run your module's Fake-adapter test.
6. **Do not run any migration.** Tables already exist. Migrations follow Part 3.4.
7. Post `READY` or `BLOCKED <why>` in the channel.

### 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

### Stretch tasks (not scheduled; do them only if you finish early)
- 586 (1 SP) Bug triage and fixes before Phase 1 demo (own area)

### 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.


---

# Part 12. Guide for M3 Fatema

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 50 tasks, 96 SP. All of it is planned by Day 14 (Sun 20 Dec).

### 1. Your scope
You own the **agents and the ticket lifecycle**: the LangGraph graphs (Triage, Copilot, Finish and Settle), the ticket state machine, the job queue, RBAC, notifications, engineer offers and availability, the Copilot safety guard, the prompt store and graph wiring, and failure capture.

### 2. What you own
**Folders:**
- backend: `app/modules/agents/` (graphs, nodes, policy), `app/modules/tickets/`, `app/modules/notifications/`, `app/jobs/`
- `spec/states.yaml`, `contracts/jobs.yaml`
- `prompts/` (the prompt store files and loader)

**Tables:** `svc.ticket_events`, `svc.engineer_availability`, `app.agent_runs`, `app.agent_steps`, checkpoint tables, `app.jobs`, `app.offers`, `app.action_proposals`, `app.visits`, `app.visit_logs`, `app.notifications`, `app.prompts`

**Contracts:** C4 state machine, C9 jobs and webhooks

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

### 3. What you get from Phase 0
- Backend repo with the app, the migration with **every table already created**, ports with Fake adapters, the config service skeleton, endpoints answering from fixtures, graph shells, MCP stubs, worker entry, CI green.
- All contracts in `contracts/` and the fixtures in `fixtures/`.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start.

### 4. What you depend on, and who depends on you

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

### 5. What to do each day, and where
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

### 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 155, they need 171, they need 178, they need 222, they need 301, you need 151 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 114, they need 117, they need 155, they need 170, they need 171, they need 173 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 114, they need 117, they need 118, they need 185, they need 192, they need 301 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 116, they need 155, they need 194, they need 622, you need 162, you need 166 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

### 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

### 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo.
2. Follow README steps 1 to 6. Ask M1 privately for the `.env` values.
3. Run the tests. All pass.
4. Start the API. Open `/health`. Call the dev login for your role.
5. Run your module's Fake-adapter test.
6. **Do not run any migration.** Tables already exist. Migrations follow Part 3.4.
7. Post `READY` or `BLOCKED <why>` in the channel.

### 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

### Stretch tasks (not scheduled; do them only if you finish early)
- 704 (2 SP) Autonomy tests: poisoned lesson, contradicting lessons, safety-critical lesson, breaker trip and resume
- 587 (1 SP) Bug triage and fixes before Phase 1 demo (own area)

### 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.


---

# Part 13. Guide for M4 Priyanshu

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 46 tasks, 94 SP. All of it is planned by Day 14 (Sun 20 Dec).

### 1. Your scope
You own **the complete frontend**: customer chat, engineer screens (jobs, Copilot, Finish wizard, offers), lead screens (board, Ticket 360, approvals, audit, KB admin, exception queue), admin screens, the PWA, offline drafts and sync, accessibility and the frontend tests.

### Frontend changes in this version (M4 read first)
1. **New page: Knowledge upload** (task 728). Admin and lead only. Pick files, upload, see ingestion status and errors. Sits next to the KB admin page (task 168). Needs backend 727. Build in mock mode first.
2. **API prefix is `/api`.** The built app is served by the backend on the same address, so no CORS and no separate frontend host. Set the API base path to `/api`.
3. **No Static Web Apps.** Tasks 104 and 605 now only build, test and publish the `dist` folder. The backend CI copies it (task 726). Remove `staticwebapp.config.json`.
4. **Estimate screens show the working.** Line items, hours, parts, totals, priority. Show a **Needs review** badge when the checker could not fix the estimate (task 175).
5. **Approval screen (task 212)** shows the same working, so the lead can see why the cost is over the threshold.
6. **OTP is gone.** The Finish wizard sends an in-app review request. The customer proof screen (647) ends with stars, a written review and "Is the problem fixed?" plus Submit. Task 729 adds a notification bell and alert banner for all roles.
7. **Separate entry per role (task 730).** No role cards or role picker. The account decides which app opens. Customer login: registered phone number + email.
8. **No other change** to the other existing screens. Contract C1 gets the new upload and ingestion-run endpoints (additive).

### 2. What you own
**Folders:**
- frontend repo (everything)
- `contracts/` copies are read-only for you

**Tables:** none (the frontend never touches the database)

**Contracts:** You consume C1, C4, C5, C7. You approve any change to C1 and C4.

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

### 3. What you get from Phase 0
- Frontend repo with routes and guards for the four roles, the generated API client, mock mode from fixtures, login stub, layout components, runtime config loader, Vitest and Playwright set up, CI green.
- The API file (C1), states file (C4), config registry (C5) and fixtures (C7) in `contracts/`.
- **You can build every screen without the backend.** Switch to the real backend when your guide says so.

### 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 204 | 192 engineer_review interrupt + confirm API (edit... | M3 Fatema | Day 2 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 204 | 331 Customer review at job end: in-app notification +... | M2 Gauri | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 402 | 401 Upload API & service: POST /uploads, magic-byte... | M5 Deepali | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 104 | 101 Provision Azure resource group (India regions)... | M5 Deepali | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 212 | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 9 Dec) | Build against the contract and fixtures until it is ready |
| 729 | 117 Notifications table + SSE stream + “ticket done /... | M3 Fatema | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 203 | 185 Engineer Copilot API: SSE endpoint, ticket scope... | M3 Fatema | Day 2 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 214 | 114 RBAC dependency (customer, engineer, lead, admin)... | M3 Fatema | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 316 | 117 Notifications table + SSE stream + “ticket done /... | M3 Fatema | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 697 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 211 | 118 Ticket 360 timeline API: ticket_events +... | M3 Fatema | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 315 | 301 Customer login with the registered phone number +... | M3 Fatema | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 215 | 221 Eval harness: replay 60 tickets (40 dev / 20... | M5 Deepali | Day 6 (Sat 12 Dec) | Build against the contract and fixtures until it is ready |
| 645 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 10 (Wed 16 Dec) | Build against the contract and fixtures until it is ready |
| 712 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 8 (Mon 14 Dec) | Build against the contract and fixtures until it is ready |
| 334 | 331 Customer review at job end: in-app notification +... | M2 Gauri | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 728 | 727 Backend upload API (admin and lead only): store... | M1 Siddharaj | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 213 | 143 Undo endpoint with version-conflict detection... | M2 Gauri | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 648 | 622 Failure capture API: engineer "fix did not work"... | M3 Fatema | Day 10 (Wed 16 Dec) | Build against the contract and fixtures until it is ready |
| 657 | 655 Consent records and privacy notice versions... | M2 Gauri | Day 9 (Tue 15 Dec) | Build against the contract and fixtures until it is ready |
| 168 | 162 Hybrid retrieval in PostgreSQL: one SQL for... | M1 Siddharaj | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 566 | 564 Duplicate outcome: do not ingest; link the work... | M1 Siddharaj | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 572 | 565 Recurring-issue recommendation: Triage and... | M1 Siddharaj | Day 14 (Sun 20 Dec) | Build against the contract and fixtures until it is ready |
| 324 | 323 Offers: accept / reject with reason, 30-min... | M3 Fatema | Day 13 (Sat 19 Dec) | Build against the contract and fixtures until it is ready |
| 605 | 603 Release checklist, rollback steps and smoke tests... | M5 Deepali | Day 5 (Fri 11 Dec) | Build against the contract and fixtures until it is ready |
| 232 | 223 Tuning loop with agent owners; freeze prompts... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 342 | 118 Ticket 360 timeline API: ticket_events +... | M3 Fatema | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 710 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 8 (Mon 14 Dec) | Build against the contract and fixtures until it is ready |
| 650 | 627 Weekly transparency report (read-only, no action... | M2 Gauri | Day 10 (Wed 16 Dec) | Build against the contract and fixtures until it is ready |
| 650 | 646 Proof enforcement in Finish: after photo... | M2 Gauri | Day 11 (Thu 17 Dec) | Build against the contract and fixtures until it is ready |
| 681 | 633 Shadow mode: run full RAG in the background for... | M1 Siddharaj | Day 12 (Fri 18 Dec) | Take the next task and raise a blocker |
| 681 | 632 Staleness: cases store source document versions... | M1 Siddharaj | Day 12 (Fri 18 Dec) | Take the next task and raise a blocker |
| 683 | 642 Reuse and anomaly detection: same photo on... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 104 Frontend CI: lint, type-check, test, npm build... | M2 Gauri | 726 | Day 2 (Tue 8 Dec) |
| 713 Storage resilience: request persistent storage... | M5 Deepali | 714 | Day 6 (Sat 12 Dec) |
| 712 Sync engine: connectivity detection, exponential... | M5 Deepali | 714 | Day 7 (Sun 13 Dec) |
| 582 Frontend tests: component tests + Playwright... | M5 Deepali | 583 | Day 8 (Mon 14 Dec) |
| 566 Continuous-ingestion tests: same case twice... | M5 Deepali | 583 | Day 10 (Wed 16 Dec) |

### 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 7 Dec (Phase 1), 7 SP
- **202** (3 SP, tier A) My jobs list + ticket detail with visit pack (procedure, parts, tools, hours, priority, SLA clock)
  - Where: frontend: src/features/engineer
  - Done when: Mobile-first, works at 375 px
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **204** (2 SP, tier A) One Finish job wizard: notes -> AI log review -> request customer review (in-app alert) / customer unavailable
  - Where: frontend: src/features/engineer/finish
  - Done when: Cannot reach IN_REVIEW without a confirmed visit log (API 409)
  - Why: Users need a clear screen for this step.
  - How (sub-tasks):
    1. Build against the API file in mock mode.
    2. Use the shared components.
    3. Check on a 360 px screen.
    4. Add a component test.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 192 (M3, Day 2); use fixtures until 331 (M2, Day 4)
- **402** (2 SP, tier A) Upload widget: camera / gallery / file / drag-drop / paste, client resize, progress, retry
  - Where: frontend: src/features/images
  - Done when: Camera opens directly on Android Chrome and iOS Safari
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 401 (M5, Day 4)

### Day 2: Tue 8 Dec (Phase 1), 7 SP
- **104** (2 SP, tier A) Frontend CI: lint, type-check, test, npm build; publish the dist folder as a build artifact for the backend CI (no Static Web Apps)
  - Where: frontend: .github/workflows (build + artifact)
  - Done when: CI runs lint, type-check, tests and npm build; the dist folder is published as a build artifact
  - Why: The frontend CI only builds and tests. The backend CI ships it.
  - How (sub-tasks):
    1. Add a workflow: install, lint, type-check, test, `npm run build`.
    2. Upload `dist` as a build artifact.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 101 (M5, Day 1)
- **205** (2 SP, tier A) Mobile-first design system: 360 px → desktop layouts, 44 px touch targets, bottom nav, PWA manifest
  - Where: frontend: src/components + src/styles
  - Done when: All screens pass the device checklist
  - Why: Users need a clear screen for this step.
  - How (sub-tasks):
    1. Build against the API file in mock mode.
    2. Use the shared components.
    3. Check on a 360 px screen.
    4. Add a component test.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **212** (2 SP, tier A) Approvals queue: draft work orders over the cost threshold (money only), cost breakdown, one-click decide
  - Where: frontend: src/features/lead (approvals)
  - Done when: Costly-ticket demo path works
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 144 (M2, Day 3)
- **730** (1 SP, tier A) Separate entry and app shell per role (customer, engineer, lead, admin). No role cards and no role picker; the account decides the app
  - Where: frontend: src/app (route and nav registries)
  - Done when: Each role sees only its own screens after login
  - Why: Users need a clear screen for this step.
  - How (sub-tasks):
    1. Build against the API file in mock mode.
    2. Use the shared components.
    3. Check on a 360 px screen.
    4. Add a component test.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 3: Wed 9 Dec (Phase 1), 7 SP
- **528** (3 SP, tier A) UX wireframes: customer chat, engineer screen, lead dashboard, admin (360 px first)
  - Where: frontend: docs/ (wireframes)
  - Done when: Wireframes for all screens reviewed by team
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Publish the result in the repo.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **571** (2 SP, tier A) Streaming hook (SSE) for chat, notifications and ticket status with reconnect and resume
  - Where: frontend: src/api + src/hooks (useSSE)
  - Done when: Chat keeps streaming after a dropped connection
  - Why: People need to see change as it happens.
  - How (sub-tasks):
    1. Write the event.
    2. Push over SSE.
    3. Reconnect and resume on drop.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **729** (2 SP, tier A) Notification bell + in-app alert banner for all roles (review request, approval needed, offers, escalations); reads the notifications stream
  - Where: frontend: src/components + src/hooks (notifications)
  - Done when: Alert appears live and links to the right screen
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 117 (M3, Day 1)

### Day 4: Thu 10 Dec (Phase 2), 7 SP
- **203** (3 SP, tier A) Engineer Copilot chat UI: ticket context chip, streaming, photo via upload widget, record / citation / action cards
  - Where: frontend: src/features/engineer/copilot
  - Done when: Restricted citation never rendered for uncertified user
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 185 (M3, Day 2)
- **214** (2 SP, tier A) Admin: users, certifications, customer contacts, cost threshold
  - Where: frontend: src/features/admin
  - Done when: Threshold change is admin-only
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 114 (M3, Day 1)
- **316** (1 SP, tier A) Live ticket status in chat (SSE): triaged, engineer assigned, in progress, done
  - Where: frontend: src/features/customer-chat
  - Done when: Status changes appear within 3 s
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 117 (M3, Day 1)
- **697** (1 SP, tier B) Runtime config endpoint consumed by the app: feature flags, languages, limits; no constants in the UI
  - Where: frontend: src/api + src/lib (runtime config)
  - Done when: Flag change shows in the app without a build
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 690 (M2, Day 1)

### Day 5: Fri 11 Dec (Phase 2), 7 SP
- **211** (3 SP, tier A) Lead ticket board (priority, status, SLA risk filters) + Ticket 360 timeline view
  - Where: frontend: src/features/lead
  - Done when: Lead can open any ticket’s full trace
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 118 (M3, Day 7)
- **315** (3 SP, tier A) Customer chat UI: phone + email login, streaming chat, quick-reply chips, photo, summary card, ticket cards
  - Where: frontend: src/features/customer-chat
  - Done when: Works on a phone browser end to end
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 301 (M3, Day 7)
- **403** (1 SP, tier B) Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge — login, chat, upload, Copilot, close-out
  - Where: docs/ (device test notes) + frontend tests
  - Done when: Checklist green on 3 devices
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 205, 402

### Day 6: Sat 12 Dec (Phase 2), 7 SP
- **660** (2 SP, tier B) PWA service worker: offline shell, prefetch assigned jobs and visit packs, offline banner
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Open job loads with no network
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 202
- **661** (3 SP, tier B) Local drafts for the Finish wizard + queued photo uploads and sends with background sync and retry
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Draft survives reload; queue syncs when back online
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 660, 204
- **713** (2 SP, tier B) Storage resilience: request persistent storage, quota guard, compression, crash-safe writes, automatic re-prefetch if the browser clears data
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Draft survives a forced app kill
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 660

### Day 7: Sun 13 Dec (Phase 3), 7 SP
- **215** (1 SP, tier B) [Phase 2] Metric tiles read the latest eval-run JSON
  - Where: frontend: src/features/lead
  - Done when: Numbers match eval report
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 221 (M5, Day 6)
- **645** (3 SP, tier B) After-photo capture in the app only (no gallery) + QR / serial scan that must match the ticket asset + capture details sent with the photo
  - Where: frontend: src/features/engineer/finish
  - Done when: Gallery upload not offered for the after photo; wrong QR blocks submit
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 641 (M5, Day 10)
  - After your own: 402
- **712** (3 SP, tier B) Sync engine: connectivity detection, exponential backoff with jitter, resumable chunked uploads, failure classification (retry or reject), automatic replay
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Queue drains by itself after reconnect; permanent failures are classified
  - Why: Closing, reopening and syncing work must be safe to repeat and easy to reverse.
  - How (sub-tasks):
    1. Write the job or endpoint.
    2. Make every write idempotent.
    3. Write an audit entry with a before snapshot.
    4. Test the repeat call and the undo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 711 (M2, Day 8)
  - After your own: 661

### Day 8: Mon 14 Dec (Phase 3), 7 SP
- **334** (1 SP, tier B) Review form data on Ticket 360: rating, remark, fixed yes/no (the form itself is FSA-647)
  - Where: frontend: src/features/customer-chat
  - Done when: Feedback stored with ticket
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 331 (M2, Day 4)
- **582** (3 SP, tier B) Frontend tests: component tests + Playwright end-to-end for customer chat, engineer Finish job and lead cost approval
  - Where: frontend: tests/ (unit and e2e)
  - Done when: Three end-to-end flows pass against the dev backend
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 204, 212
- **728** (3 SP, tier B) Knowledge upload page (admin and lead only): pick files, upload, see ingestion status and errors
  - Where: frontend: src/features/lead (knowledge upload)
  - Done when: Page hidden for other roles; upload and status work against mock and real API
  - Why: A simple page replaces command-line ingestion.
  - How (sub-tasks):
    1. Build one page under the lead and admin area.
    2. File picker, upload button, status list with errors.
    3. Hide it from other roles.
    4. Build in mock mode first.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 727 (M1, Day 7)

### Day 9: Tue 15 Dec (Phase 3), 7 SP
- **213** (2 SP, tier B) Escalations inbox + audit log view with Undo
  - Where: frontend: src/features/lead
  - Done when: Undo visible and audited
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 143 (M2, Day 7)
- **363** (2 SP, tier B) Customer phone + email registered by admin (this is the login identity), contact management by admin
  - Where: frontend: src/features/admin
  - Done when: Customer can log in by either
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **648** (2 SP, tier B) Finish wizard step: "fix did not work" form with the required fields
  - Where: frontend: src/features/engineer/finish
  - Done when: Form maps one to one to the failure API
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 622 (M3, Day 10)
  - After your own: 204
- **657** (1 SP, tier B) Consent line and privacy notice in upload and location permission flow
  - Where: frontend: src/features/images
  - Done when: Consent captured before the first photo
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 655 (M2, Day 9)

### Day 10: Wed 16 Dec (Phase 3), 7 SP
- **168** (2 SP, tier B) retrieval_logs + KB admin page (documents, status, re-ingest button); the upload page is FSA-728
  - Where: frontend: src/features/images
  - Done when: Lead sees which chunks the AI used for any answer
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 162 (M1, Day 4)
- **382** (2 SP, tier B) Bot analytics: drop-off per slot, completion time, CSAT trend
  - Where: frontend: src/features/lead (analytics) + backend: app/api/v1
  - Done when: Tiles on lead dashboard
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **566** (2 SP, tier C) Continuous-ingestion tests: same case twice ingests once, reworded case is not ingested, new case ingests only after it passes the automatic gates
  - Where: backend: tests/ (continuous ingestion)
  - Done when: All three cases pass in CI
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 564 (M1, Day 9)
- **572** (1 SP, tier B) Recommendation card on ticket detail: earlier fix, parts and how many times the same issue came again
  - Where: frontend: src/features/engineer (ticket detail) + src/features/learning
  - Done when: Second ticket with the same fault shows the earlier fix
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 565 (M1, Day 14)
  - After your own: 202

### Day 11: Thu 17 Dec (Phase 4), 7 SP
- **324** (3 SP, tier B) Engineer UI: offers inbox + Kanban (To-do, In progress, Review, Done)
  - Where: frontend: src/features/engineer
  - Done when: Reject requires reason
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 323 (M3, Day 13)
- **605** (1 SP, tier B) Frontend smoke test on the single server: open customer, engineer, lead and admin screens from the served build on phone and laptop
  - Where: frontend: tests/ (smoke on the served build)
  - Done when: Customer, engineer and lead screens load on the deployed URL
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 603 (M5, Day 5)
  - After your own: 104
- **647** (2 SP, tier B) Customer proof and review screen: before and after photos, parts used, engineer name, then stars + review + "Is the problem fixed?" + Submit
  - Where: frontend: src/features/engineer/finish
  - Done when: Customer cannot submit a review before seeing the before and after photos
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 645, 204
- **682** (1 SP, tier C) Offline tests: draft survives reload, queue syncs, duplicate send does not duplicate
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Three offline scenarios pass
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 661

### Day 12: Fri 18 Dec (Phase 4), 7 SP
- **232** (2 SP, tier C) Demo script (starts in the customer chat), 3 scenarios, two rehearsals
  - Where: docs/ (one-page note in the repo)
  - Done when: Demo runs in < 12 min without edits
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Publish the result in the repo.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 223 (M5, Day 10)
- **342** (3 SP, tier B) Admin panel: users/roles, customer session trace (bot → agent → engineer)
  - Where: frontend: src/features/admin
  - Done when: One screen tells the whole story
  - Why: People need to see change as it happens.
  - How (sub-tasks):
    1. Write the event.
    2. Push over SSE.
    3. Reconnect and resume on drop.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 118 (M3, Day 7)
- **710** (2 SP, tier B) Deterministic conflict rules: notes, photos, chats and failure reports are append-only; drafts merge by field clock; state changes are server-authoritative; superseded...
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Same input always gives the same result
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 711 (M2, Day 8)
  - After your own: 661

### Day 13: Sat 19 Dec (Phase 4), 6 SP
- **354** (2 SP, tier C) Phase 2 deploy to the app server, demo, retro
  - Where: backend: .github/workflows + infra/
  - Done when: Demo: offer accept/reject + customer review
  - Why: The team must ship safely and the same way each time.
  - How (sub-tasks):
    1. Write the workflow or document.
    2. Run it once end to end.
    3. Record the result in SSOT.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **573** (1 SP, tier C) Accessibility + performance pass on mobile (Lighthouse mobile score at least 90, 44 px targets, contrast)
  - Where: frontend: src/components + src/styles
  - Done when: Report attached; blockers fixed
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 582
- **650** (3 SP, tier B) Lead exception queue (money, safety, legal, proof flags only) + read-only learning report; location visible here only
  - Where: frontend: src/features/lead (exception queue, learning report)
  - Done when: Queue shows only exceptions; digest opens from the queue
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 627 (M2, Day 10); use fixtures until 646 (M2, Day 11)

### Day 14: Sun 20 Dec (Phase 4), 4 SP
- **681** (2 SP, tier C) Fast-path tests: wrong-fault-code case, stale case, failed case blocked, shadow disagreement
  - Where: backend: tests/ (fast path)
  - Done when: All four cases pass
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 633 (M1, Day 12); needs 632 (M1, Day 12)
- **683** (2 SP, tier C) Proof tests: blurry photo, reused photo, wrong QR, far-away location
  - Where: tests/ in backend + frontend
  - Done when: Each case is flagged or blocked as designed
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 642 (M5, Day 10)
  - After your own: 645

### 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 566, they need 582, they need 712, they need 713, you need 101, you need 221 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | you need 114, you need 117, you need 118, you need 185, you need 192, you need 301 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 104, you need 143, you need 144, you need 331, you need 627, you need 646 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | you need 162, you need 564, you need 565, you need 632, you need 633, you need 727 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

### 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

### 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the frontend repo.
2. Follow README steps 1 to 5.
3. Start the app in **mock mode**. Open each of the four role shells.
4. Run the unit tests and the Playwright smoke test.
5. Point the app at the real backend (ask M1 for the URL). Log in with the dev login.
6. Post `READY` or `BLOCKED <why>` in the channel.

### 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

### Stretch tasks (not scheduled; do them only if you finish early)
- 588 (1 SP) Bug triage and fixes before Phase 1 demo (own area)

### 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.


---

# Part 14. Guide for M5 Deepali

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 47 tasks, 90 SP. All of it is planned by Day 14 (Sun 20 Dec).

### 1. Your scope
You own **data and platform**: the Azure resources, seeds and fixtures, the Intake graph and customer session logic, uploads and images (storage, vision, proof checks), evaluation and the nightly regression gate, the auto-tuner, CI/CD, observability and chaos tests.

### 2. What you own
**Folders:**
- backend: `fixtures/`, `scripts/seed/`, `app/modules/images/`, `app/modules/agents/graphs/intake/`, `eval/`
- `infra/`, `.github/workflows/` (with each repo owner)
- `docs/ENVIRONMENTS.md` in each repo

**Tables:** `svc.product_models`, `svc.fault_codes`, `svc.root_causes`, `svc.parts`, `svc.customers`, `svc.sites`, `svc.customer_contacts`, `svc.assets`, `svc.contracts`, `svc.engineers`, `svc.engineer_skills`, `svc.work_orders_history`, `app.chat_threads`, `app.chat_messages`, `app.uploads`, `app.location_access_log`, `app.eval_runs`

**Contracts:** C7 fixtures

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

### 3. What you get from Phase 0
- Backend repo with the app, the migration with **every table already created**, ports with Fake adapters, the config service skeleton, endpoints answering from fixtures, graph shells, MCP stubs, worker entry, CI green.
- All contracts in `contracts/` and the fixtures in `fixtures/`.
- **You can build and test your part with Fake adapters and fixtures.** You never need another person's code to start.

### 4. What you depend on, and who depends on you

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

### 5. What to do each day, and where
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

### 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M3 Fatema | they need 151, they need 153, they need 303, they need 311, they need 603, you need 155 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 101, they need 106, they need 151, they need 152, they need 311, they need 401 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 101, they need 221, they need 223, they need 401, they need 603, they need 641 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | they need 101, they need 154, they need 156, they need 641, you need 182, you need 393 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

### 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

### 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the backend repo.
2. Follow README steps 1 to 6. Ask M1 privately for the `.env` values.
3. Run the tests. All pass.
4. Start the API. Open `/health`. Call the dev login for your role.
5. Run your module's Fake-adapter test.
6. **Do not run any migration.** Tables already exist. Migrations follow Part 3.4.
7. Post `READY` or `BLOCKED <why>` in the channel.

### 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

### Stretch tasks (not scheduled; do them only if you finish early)
- 644 (3 SP) [Stretch, cut first] Visual image embedding (Azure AI Vision) alongside the caption for true visual similarity
- 589 (1 SP) Bug triage and fixes before Phase 1 demo (own area)
- 695 (3 SP) Auto-tuner (nightly): tunes bounded parameters (duplicate threshold, fast-path gate, probation length, top-k)...

### 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.


---

# Part 15. Single Source of Truth (live copy: `team/SSOT.md`)



**Owner:** M1 Siddharaj. **Everyone follows this file. If the code and this file disagree, tell M1 the same day.**
**Last updated:** 6 Dec 2026 (re-plan to 20 Dec). **Update rule:** section 13.

### 1. Goal and deadline
- Build FieldServe AI end to end as an MVP and demo it.
- **Deadline: Sun 20 Dec 2026.** Freeze 12:00. Demo rehearsal 14:00. Release tag `release-20dec` at 17:00.
- If something is not done, it moves to the next dates in section 6. No one cancels scope without M1.

### 2. Team and ownership
| Person | Role | Owns (folders) | CODEOWNERS |
|---|---|---|---|
| M1 Siddharaj | Lead, integrator. **Only M1 changes foundation files** (master plan Part 4.7) | ingestion repo; backend `retrieval/`, `learning/`, `feedback/`, `mcp/servers/knowledge/`; `contracts/kb_chunks.md`; `app/providers/*/interface.py`; `team/` | yes |
| M2 Gauri | Core backend | `auth/`, `mock_sms/`, `tool_gateway/`, `mcp/` (client, `servers/sms`), `core/` config, `sync/`; `config/registry.yaml` | yes |
| M3 Fatema | Agents and lifecycle | `agents/`, `tickets/`, `notifications/`, `jobs/`; `spec/states.yaml`; `prompts/` | yes |
| M4 Priyanshu | Frontend | whole frontend repo | yes |
| M5 Deepali | Data and platform | `fixtures/`, `scripts/seed/`, `images/`, `agents/graphs/intake/`, `eval/`, `infra/`, workflows (with owners) | yes |

### 3. Decisions
The full list is `team/DECISIONS.md`. The main ones:
- Deadline 20 Dec, all scope stays except the stretch list (D-001). M4 owns the whole frontend (D-003). Tasks stay with tracker owners (D-004).
- One shared Azure PostgreSQL, one database (D-008). Knowledge base inside the same PostgreSQL: pgvector + full-text, with RLS (D-009 replaced, D-019). Images in Blob. No containers, one server (D-021).
- Python 3.12, Node 22 LTS (D-010). pytest, Vitest, Playwright (D-011).
- Shell scripting only in CI and deployment files (D-006). No containers (D-017). Estimates: model builds, code checks, max 2 retries (D-020). Upload page for ingestion (D-022).
- Mocks (service system, Fake adapters) only in dev. No email, SMS or OTP exists; notifications are in-app only. Production refuses them.
- Every business value and prompt is configuration. No hard-coded wait times or messages.

### 4. Architecture in one page
- Three repos: `fieldserve-frontend`, `fieldserve-backend` (modular monolith: API and worker as two processes on one server, serving the built frontend; MCP servers in the same app), `fieldserve-ingestion` (batch job).
- Two stores: PostgreSQL (schemas `svc`, `app`, `kb`; `kb.chunks` holds text, vectors and full-text; RLS on), Azure Blob (files). AI: Microsoft Foundry. Safety: Prompt Shields + Content Safety.
- Graphs: Intake, Triage, Copilot, Finish and Settle. Agents change data only through MCP tools and the Tool Gateway.
- Learning: closed work order -> candidate case -> duplicate check -> automatic gates -> nightly regression test -> probation -> active. No human step.
- People are asked only for: money above the threshold, safety, the customer's review, and the engineer's own facts.
- Diagrams: `FieldServe_Architecture_v2.md` and `FieldServe_MVP_Fixes_Spec.md`.

### 5. Phase status
| Phase | Dates | Status | Gate result |
|---|---|---|---|
| Phase 0 (M1) | Sun 6 Dec night | Planned | |
| Phase 1 | Mon 7 to Wed 9 Dec | Not started | |
| Phase 2 (Integration Day 1 on Sat 12 Dec) | Thu 10 to Sat 12 Dec | Not started | |
| Phase 3 (Integration Day 2 on Wed 16 Dec) | Sun 13 to Wed 16 Dec | Not started | |
| Phase 4 (freeze 12:00, demo) | Thu 17 to Sun 20 Dec | Not started | |

### 6. Task board
Status values: `To Do`, `In Progress`, `In Review`, `Done`, `Blocked`. **Only the owner changes the status of their own row.** Tier: A core flow, B important extras, C hardening. SP = story points.

| Task | Task title | Owner | Tier | SP | Planned day | Status | Done on |
|---|---|---|---|---|---|---|---|
| 101 | Provision Azure resource group (India regions): PostgreSQL Flexible Server 16 with... | M5 | A | 3 | Mon 7 Dec | To Do | |
| 151 | Product catalogue: 5 models, ~50 fault codes, root-cause catalogue with fixes, parts BOM | M5 | A | 2 | Mon 7 Dec | To Do | |
| 152 | Installed base: 30 sites, 120 assets, contracts + response times, 3 depots, stock | M5 | A | 2 | Mon 7 Dec | To Do | |
| 114 | RBAC dependency (customer, engineer, lead, admin) + cert lookup + admin user/cert APIs | M3 | A | 2 | Mon 7 Dec | To Do | |
| 117 | Notifications table + SSE stream + “ticket done / approval needed / escalation” events | M3 | A | 2 | Mon 7 Dec | To Do | |
| 157a | Seed safety set: 10 unsafe + 5 benign prompts | M3 | A | 1 | Mon 7 Dec | To Do | |
| 171 | LangGraph state, Postgres checkpointer, agent_runs/agent_steps tracer, token cost meter | M3 | A | 2 | Mon 7 Dec | To Do | |
| 158b | 30 scripted customer personas with slot truth | M2 | C | 1 | Mon 7 Dec | To Do | |
| 690 | Config service: typed schema with bounds, versioned values in the database, scopes... | M2 | A | 3 | Mon 7 Dec | To Do | |
| 691 | Move business values into config: cost threshold, SLA and approval timers, priority... | M2 | A | 2 | Mon 7 Dec | To Do | |
| 724 | Calculator tool set in the MCP layer: sum, multiply, percent, time-to-SLA; deterministic... | M2 | A | 1 | Mon 7 Dec | To Do | |
| 202 | My jobs list + ticket detail with visit pack (procedure, parts, tools, hours, priority... | M4 | A | 3 | Mon 7 Dec | To Do | |
| 204 | One Finish job wizard: notes -> AI log review -> request customer review (in-app alert) /... | M4 | A | 2 | Mon 7 Dec | To Do | |
| 402 | Upload widget: camera / gallery / file / drag-drop / paste, client resize, progress, retry | M4 | A | 2 | Mon 7 Dec | To Do | |
| 524 | Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS... | M1 | A | 2 | Mon 7 Dec | To Do | |
| 540 | Ingestion repo bootstrap: package layout, config, CLI (ingest run), lint + test CI, Fake... | M1 | A | 2 | Mon 7 Dec | To Do | |
| 541 | Source loader: read corpus from Blob / local folder, manifest per document (doc_id... | M1 | A | 2 | Mon 7 Dec | To Do | |
| 154 | 300 historical work orders generated from the root-cause catalogue | M5 | A | 2 | Tue 8 Dec | To Do | |
| 156 | 60 labelled tickets with ground truth (+ ~10 error-screen photos, 8 above threshold) | M5 | A | 3 | Tue 8 Dec | To Do | |
| 530 | Deployment design: environments, identity, Key Vault via managed identity, single-server... | M5 | A | 2 | Tue 8 Dec | To Do | |
| 116 | Postgres job queue (jobs table, FOR UPDATE SKIP LOCKED, retries, dead-letter) + worker... | M3 | A | 2 | Tue 8 Dec | To Do | |
| 185 | Engineer Copilot API: SSE endpoint, ticket scope check, session persistence | M3 | A | 1 | Tue 8 Dec | To Do | |
| 191 | structure_notes + draft_visit_log | M3 | A | 2 | Tue 8 Dec | To Do | |
| 192 | engineer_review interrupt + confirm API (edit before close) | M3 | A | 2 | Tue 8 Dec | To Do | |
| 115 | Settings service: cost threshold (admin-only, audited, cached 60 s) | M2 | A | 1 | Tue 8 Dec | To Do | |
| 121 | svc schema + migrations + staged idempotent seed loader (catalogue + assets D2 am; WOs D2... | M2 | A | 3 | Tue 8 Dec | To Do | |
| 122 | Mock SMS REST API: assets, history, contracts, stock, engineers, tickets, work orders | M2 | A | 3 | Tue 8 Dec | To Do | |
| 104 | Frontend CI: lint, type-check, test, npm build; publish the dist folder as a build... | M4 | A | 2 | Tue 8 Dec | To Do | |
| 205 | Mobile-first design system: 360 px → desktop layouts, 44 px touch targets, bottom nav... | M4 | A | 2 | Tue 8 Dec | To Do | |
| 212 | Approvals queue: draft work orders over the cost threshold (money only), cost breakdown... | M4 | A | 2 | Tue 8 Dec | To Do | |
| 730 | Separate entry and app shell per role (customer, engineer, lead, admin). No role cards... | M4 | A | 1 | Tue 8 Dec | To Do | |
| 542 | Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes | M1 | A | 3 | Tue 8 Dec | To Do | |
| 720 | pgvector migration: extension, kb.chunks (text, vector, tsvector, ACL columns), HNSW +... | M1 | A | 2 | Tue 8 Dec | To Do | |
| 721 | RLS design note: DB roles (app, agent, worker, ingest, migrator), per-transaction... | M1 | A | 1 | Tue 8 Dec | To Do | |
| 153 | Engineers (~15) with skills/certifications + demo users for all roles | M5 | A | 1 | Wed 9 Dec | To Do | |
| 303 | svc.customer_contacts seed + customer-scoped read APIs (own assets / tickets only) | M5 | A | 2 | Wed 9 Dec | To Do | |
| 311 | Customer Intake graph: route_intent, identify_asset, dynamic slot filling with interrupts | M5 | A | 3 | Wed 9 Dec | To Do | |
| 602 | Environment and secrets matrix per repo (Key Vault references, .env.example, who can read... | M5 | A | 1 | Wed 9 Dec | To Do | |
| 124 | ticket.created webhook (HMAC-signed) → api receiver → enqueue triage job | M3 | A | 2 | Wed 9 Dec | To Do | |
| 172 | Nodes: load_context, extract_signals (vision), parallel retrieval fan-out | M3 | A | 3 | Wed 9 Dec | To Do | |
| 725 | Estimate and priority node: model builds the estimate with working using tools +... | M3 | A | 2 | Wed 9 Dec | To Do | |
| 123 | Server-side threshold hard limit (409), optimistic versioning, Idempotency-Key on writes | M2 | A | 2 | Wed 9 Dec | To Do | |
| 141 | Tool Gateway module: schema, policy, idempotency, before snapshot (runs inside sms-mcp) | M2 | A | 2 | Wed 9 Dec | To Do | |
| 144 | Approvals: 144a create approval + due time (D3); 144b approve / reject (re-scope, hold... | M2 | A | 2 | Wed 9 Dec | To Do | |
| 158c | 30 Copilot record questions generated from seed data | M2 | C | 1 | Wed 9 Dec | To Do | |
| 528 | UX wireframes: customer chat, engineer screen, lead dashboard, admin (360 px first) | M4 | A | 3 | Wed 9 Dec | To Do | |
| 571 | Streaming hook (SSE) for chat, notifications and ticket status with reconnect and resume | M4 | A | 2 | Wed 9 Dec | To Do | |
| 729 | Notification bell + in-app alert banner for all roles (review request, approval needed... | M4 | A | 2 | Wed 9 Dec | To Do | |
| 165 | Ingestion repo: VectorStore interface + pgvector store (kb.chunks) + FakeVectorStore... | M1 | A | 2 | Wed 9 Dec | To Do | |
| 543 | Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL) | M1 | A | 2 | Wed 9 Dec | To Do | |
| 544 | Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake... | M1 | A | 2 | Wed 9 Dec | To Do | |
| 304 | svc.site_contacts + contact choice for the review request in Intake | M5 | A | 1 | Thu 10 Dec | To Do | |
| 314 | classify_severity (rules first, model explains) + confirm_summary + create_ticket via... | M5 | A | 2 | Thu 10 Dec | To Do | |
| 401 | Upload API & service: POST /uploads, magic-byte sniff, HEIC → JPEG, re-encode, strip... | M5 | C | 2 | Thu 10 Dec | To Do | |
| 611 | Design image memory + proof of work: storage, hashes, camera-only capture, QR check... | M5 | B | 1 | Thu 10 Dec | To Do | |
| 614 | Design privacy: data map (photos, location, contacts), consent, purpose, retention... | M5 | B | 1 | Thu 10 Dec | To Do | |
| 155 | Corpus: hand over the existing manuals, SOPs and bulletins to M1 (ingestion corpus... | M3 | A | 3 | Thu 10 Dec | To Do | |
| 175 | Estimate checker: Pydantic format check + Python maths and facts check (sums, prices... | M3 | A | 3 | Thu 10 Dec | To Do | |
| 176 | assign_engineer rule (skill, cert, depot distance, load) | M3 | A | 1 | Thu 10 Dec | To Do | |
| 103 | Backend CI/CD (no containers): ruff + pytest, build frontend, copy dist into the backend... | M2 | A | 3 | Thu 10 Dec | To Do | |
| 193 | Settle job: on review submitted or 48 h without review -> close WO, consume parts, asset... | M2 | A | 1 | Thu 10 Dec | To Do | |
| 331 | Customer review at job end: in-app notification + alert, stars + written review + "Is the... | M2 | A | 2 | Thu 10 Dec | To Do | |
| 332 | No review within 48 h -> work order closed (flagged "no review"); review says not fixed... | M2 | A | 1 | Thu 10 Dec | To Do | |
| 203 | Engineer Copilot chat UI: ticket context chip, streaming, photo via upload widget, record... | M4 | A | 3 | Thu 10 Dec | To Do | |
| 214 | Admin: users, certifications, customer contacts, cost threshold | M4 | A | 2 | Thu 10 Dec | To Do | |
| 316 | Live ticket status in chat (SSE): triaged, engineer assigned, in progress, done | M4 | A | 1 | Thu 10 Dec | To Do | |
| 697 | Runtime config endpoint consumed by the app: feature flags, languages, limits; no... | M4 | B | 1 | Thu 10 Dec | To Do | |
| 162 | Hybrid retrieval in PostgreSQL: one SQL for full-text rank + pgvector rank + ACL filter... | M1 | A | 3 | Thu 10 Dec | To Do | |
| 164 | Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved... | M1 | A | 1 | Thu 10 Dec | To Do | |
| 545 | Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register... | M1 | A | 2 | Thu 10 Dec | To Do | |
| 106 | OpenTelemetry → App Insights; dashboards for latency, errors, tokens; 5xx alert | M5 | C | 2 | Fri 11 Dec | To Do | |
| 529 | Evaluation design: metrics, labelled-ticket schema, acceptance thresholds, test matrix | M5 | B | 2 | Fri 11 Dec | To Do | |
| 603 | Release checklist, rollback steps and smoke tests for all three repos | M5 | B | 1 | Fri 11 Dec | To Do | |
| 667 | Held-out evaluation: 20 tickets and 20 questions written by real engineers (human input)... | M5 | B | 2 | Fri 11 Dec | To Do | |
| 170 | spec/states.yaml + transition engine + property tests (no dead ends, all reachable) | M3 | A | 2 | Fri 11 Dec | To Do | |
| 177 | threshold_router → create WO or draft + approval row via repository stub (real API wired... | M3 | A | 2 | Fri 11 Dec | To Do | |
| 178 | End-to-end: webhook → job → graph → WO on deployed dev | M3 | A | 1 | Fri 11 Dec | To Do | |
| 181 | Copilot safety_guard (Content Safety + rules + mini classifier) → refuse + escalation +... | M3 | A | 2 | Fri 11 Dec | To Do | |
| 001 | Foundry quota request + model and India-region check; confirm pgvector extension is... | M2 | C | 1 | Fri 11 Dec | To Do | |
| 142 | audit_log writer + inverse-operation registry for every write tool | M2 | A | 2 | Fri 11 Dec | To Do | |
| 391 | MCP client wrapper: allow-lists per graph, acting-as token minting, tracing | M2 | A | 2 | Fri 11 Dec | To Do | |
| 722 | RLS roles + per-transaction context in the DB layer + policies on kb tables and agent... | M2 | A | 2 | Fri 11 Dec | To Do | |
| 211 | Lead ticket board (priority, status, SLA risk filters) + Ticket 360 timeline view | M4 | A | 3 | Fri 11 Dec | To Do | |
| 315 | Customer chat UI: phone + email login, streaming chat, quick-reply chips, photo, summary... | M4 | A | 3 | Fri 11 Dec | To Do | |
| 403 | Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge — login, chat, upload... | M4 | B | 1 | Fri 11 Dec | To Do | |
| 182 | Copilot vision_extract for error-screen / label photos (attachment_id) | M1 | A | 1 | Fri 11 Dec | To Do | |
| 183 | Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source | M1 | A | 2 | Fri 11 Dec | To Do | |
| 184 | Copilot cited_answer with [S#] citations + verifier + canary scan | M1 | A | 3 | Fri 11 Dec | To Do | |
| 221 | Eval harness: replay 60 tickets (40 dev / 20 hold-out) → diagnosis acc, hours MAE... | M5 | C | 3 | Sat 12 Dec | To Do | |
| 640 | Vision confidence + fault-code check against the catalogue; low confidence triggers an... | M5 | B | 2 | Sat 12 Dec | To Do | |
| 696 | No-hardcode checks in CI: flag business numbers and strings in policy modules, config... | M5 | C | 1 | Sat 12 Dec | To Do | |
| 723 | RLS leakage tests: customer sees only own rows, agent role cannot read other customers... | M5 | B | 1 | Sat 12 Dec | To Do | |
| 173 | diagnose + validate_evidence (structured output, ≤ 2 retries, needs_review path) | M3 | A | 3 | Sat 12 Dec | To Do | |
| 175b | Shared policy module: priority with customer safety flag, approval due times, computed... | M3 | A | 2 | Sat 12 Dec | To Do | |
| 176b | Approval timers: due by priority, CRITICAL fast lane, escalation chain | M3 | A | 2 | Sat 12 Dec | To Do | |
| 392 | sms-mcp server (FastMCP, stateless Streamable HTTP) wrapping mock-sms; Tool Gateway... | M2 | A | 3 | Sat 12 Dec | To Do | |
| 662 | Idempotent endpoints, conflict handling and resumable uploads for the offline queue | M2 | B | 2 | Sat 12 Dec | To Do | |
| 726 | Serve the built frontend from the backend (API under /api, SPA fallback) and CI step that... | M2 | A | 2 | Sat 12 Dec | To Do | |
| 660 | PWA service worker: offline shell, prefetch assigned jobs and visit packs, offline banner | M4 | B | 2 | Sat 12 Dec | To Do | |
| 661 | Local drafts for the Finish wizard + queued photo uploads and sends with background sync... | M4 | B | 3 | Sat 12 Dec | To Do | |
| 713 | Storage resilience: request persistent storage, quota guard, compression, crash-safe... | M4 | B | 2 | Sat 12 Dec | To Do | |
| 166 | Provider adapters (LLM, Embedder, VectorStore, Guard, Mailer, Blob) for Foundry + 10 s... | M1 | A | 3 | Sat 12 Dec | To Do | |
| 546 | Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolved... | M1 | A | 2 | Sat 12 Dec | To Do | |
| 549 | ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in... | M1 | A | 1 | Sat 12 Dec | To Do | |
| 105 | [Phase 2] Infrastructure-as-code for the resources and a deployment guide for the app... | M5 | C | 3 | Sun 13 Dec | To Do | |
| 158 | Data generation note (method, seeds, validation checks) | M5 | C | 1 | Sun 13 Dec | To Do | |
| 222b | Runners: simulated customer, record-answer exact match, chat → ticket timer | M5 | C | 2 | Sun 13 Dec | To Do | |
| 312 | [Phase 2] Language mirroring (store original + English copy) | M5 | B | 1 | Sun 13 Dec | To Do | |
| 118 | Ticket 360 timeline API: ticket_events + agent_steps + chat + audit merged by trace_id | M3 | A | 3 | Sun 13 Dec | To Do | |
| 187 | action_proposals + confirm endpoint (Copilot proposes start visit / open Finish wizard /... | M3 | A | 1 | Sun 13 Dec | To Do | |
| 301 | Customer login with the registered phone number + email (matched to admin-registered... | M3 | A | 3 | Sun 13 Dec | To Do | |
| 143 | Undo endpoint with version-conflict detection; undo is itself audited | M2 | B | 3 | Sun 13 Dec | To Do | |
| 174 | build_visit_pack + check_spares (nearest depot with stock) | M2 | A | 2 | Sun 13 Dec | To Do | |
| 694 | Policy rules as data (rule format + evaluator) and the safety taxonomy as data; used by... | M2 | B | 2 | Sun 13 Dec | To Do | |
| 215 | [Phase 2] Metric tiles read the latest eval-run JSON | M4 | B | 1 | Sun 13 Dec | To Do | |
| 645 | After-photo capture in the app only (no gallery) + QR / serial scan that must match the... | M4 | B | 3 | Sun 13 Dec | To Do | |
| 712 | Sync engine: connectivity detection, exponential backoff with jitter, resumable chunked... | M4 | B | 3 | Sun 13 Dec | To Do | |
| 393 | knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry | M1 | A | 2 | Sun 13 Dec | To Do | |
| 523 | Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and... | M1 | A | 2 | Sun 13 Dec | To Do | |
| 727 | Backend upload API (admin and lead only): store file in Blob, register document, enqueue... | M1 | A | 2 | Sun 13 Dec | To Do | |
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
| 522 | Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF)... | M1 | B | 2 | Mon 14 Dec | To Do | |
| 550 | Query rewrite + embed query + same-SQL filter for active documents and role access (RLS... | M1 | A | 2 | Mon 14 Dec | To Do | |
| 560 | Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks it... | M1 | B | 1 | Mon 14 Dec | To Do | |
| 612 | Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow... | M1 | B | 1 | Mon 14 Dec | To Do | |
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
| 561 | Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix... | M1 | B | 2 | Tue 15 Dec | To Do | |
| 562 | Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same... | M1 | B | 1 | Tue 15 Dec | To Do | |
| 563 | Semantic near-duplicate check: embed the case, search resolved cases of the same model +... | M1 | B | 2 | Tue 15 Dec | To Do | |
| 564 | Duplicate outcome: do not ingest; link the work order to the existing entry and raise its... | M1 | B | 1 | Tue 15 Dec | To Do | |
| 223 | Tuning loop with agent owners; freeze prompts; final run | M5 | C | 2 | Wed 16 Dec | To Do | |
| 641 | Private Blob storage by ticket, SHA-256 + perceptual hash, short-lived links | M5 | B | 2 | Wed 16 Dec | To Do | |
| 642 | Reuse and anomaly detection: same photo on another ticket, capture far from the site... | M5 | B | 2 | Wed 16 Dec | To Do | |
| 715 | Late-synced photos: use claimed and server time together, lower trust automatically... | M5 | C | 1 | Wed 16 Dec | To Do | |
| 322 | Candidate filter + scoring engine | M3 | B | 2 | Wed 16 Dec | To Do | |
| 394 | [Optional, cut first] MCP Toolbox: read-only tools.yaml, read-only role, safe views... | M3 | C | 1 | Wed 16 Dec | To Do | |
| 622 | Failure capture API: engineer "fix did not work" with required fields (followed the... | M3 | B | 2 | Wed 16 Dec | To Do | |
| 669 | Language detect + reply in the same language (English, Hindi, Marathi) in Intake and... | M3 | B | 2 | Wed 16 Dec | To Do | |
| 626 | Policy engine: money, safety and legal decisions go to a named human; every learning... | M2 | B | 3 | Wed 16 Dec | To Do | |
| 627 | Weekly transparency report (read-only, no action needed) and the exception queue for... | M2 | C | 1 | Wed 16 Dec | To Do | |
| 670 | Cost guard: per-ticket and daily budget, automatic switch to the mini model, alert when... | M2 | C | 2 | Wed 16 Dec | To Do | |
| 701 | Candidate state: a new case or lesson is not retrievable until the automatic gates pass... | M2 | B | 1 | Wed 16 Dec | To Do | |
| 168 | retrieval_logs + KB admin page (documents, status, re-ingest button); the upload page is... | M4 | B | 2 | Wed 16 Dec | To Do | |
| 382 | Bot analytics: drop-off per slot, completion time, CSAT trend | M4 | B | 2 | Wed 16 Dec | To Do | |
| 566 | Continuous-ingestion tests: same case twice ingests once, reworded case is not ingested... | M4 | C | 2 | Wed 16 Dec | To Do | |
| 572 | Recommendation card on ticket detail: earlier fix, parts and how many times the same... | M4 | B | 1 | Wed 16 Dec | To Do | |
| 547 | Incremental re-ingest: only changed documents (content hash), single-document mode used... | M1 | B | 1 | Wed 16 Dec | To Do | |
| 630 | Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top 2... | M1 | B | 2 | Wed 16 Dec | To Do | |
| 631 | Fast path tier 2: one vector search over active (gate-passed) resolved cases only... | M1 | B | 2 | Wed 16 Dec | To Do | |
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
| 194b | Settle to ingestion path: publish a gate-passed KB entry: embed + insert into pgvector... | M1 | C | 1 | Thu 17 Dec | To Do | |
| 624 | reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied... | M1 | B | 2 | Thu 17 Dec | To Do | |
| 625 | Entry scoring: success / failure counts, caution flag after 1 attributed failure... | M1 | B | 2 | Thu 17 Dec | To Do | |
| 628 | Retrieval returns worked AND failed cases and exposes an "already tried" block to the... | M1 | B | 1 | Thu 17 Dec | To Do | |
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
| 600 | Ingestion repo packaging: Python package + ingest_run entry point; CI test and publish... | M1 | B | 2 | Fri 18 Dec | To Do | |
| 632 | Staleness: cases store source document versions; a changed document marks them stale... | M1 | B | 2 | Fri 18 Dec | To Do | |
| 633 | Shadow mode: run full RAG in the background for fast-path hits, compare and log... | M1 | B | 2 | Fri 18 Dec | To Do | |
| 583 | End-to-end scenario tests across all three repos: chat to ticket, triage, engineer visit... | M5 | B | 2 | Sat 19 Dec | To Do | |
| 671 | Nightly automation: eval run, stale-case revalidation, retention, audit digest, cost... | M5 | C | 3 | Sat 19 Dec | To Do | |
| 678 | Dashboards for the new features: fast-path hits and shadow disagreement, duplicate rate... | M5 | C | 2 | Sat 19 Dec | To Do | |
| 323 | Offers: accept / reject with reason, 30-min timeout, reassign, escalate after 3 | M3 | B | 3 | Sat 19 Dec | To Do | |
| 581 | Graph tests with Fake LLM: Triage, Finish / Settle paths, interrupts and retries | M3 | B | 2 | Sat 19 Dec | To Do | |
| 666 | Auto-generate 100+ unsafe, jailbreak and high-voltage prompts from a taxonomy; red-team... | M3 | B | 2 | Sat 19 Dec | To Do | |
| 352 | Load test (Locust) on the single server; record limits and the safe user count | M2 | C | 2 | Sat 19 Dec | To Do | |
| 353 | Security review: OWASP ASVS L1 checklist, upload checks, rate limits | M2 | C | 2 | Sat 19 Dec | To Do | |
| 635 | Calibrate duplicate threshold on auto-generated labelled pairs, start strict, ambiguous... | M2 | B | 2 | Sat 19 Dec | To Do | |
| 354 | Phase 2 deploy to the app server, demo, retro | M4 | C | 2 | Sat 19 Dec | To Do | |
| 573 | Accessibility + performance pass on mobile (Lighthouse mobile score at least 90, 44 px... | M4 | C | 1 | Sat 19 Dec | To Do | |
| 650 | Lead exception queue (money, safety, legal, proof flags only) + read-only learning... | M4 | B | 3 | Sat 19 Dec | To Do | |
| 548 | Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fake... | M1 | B | 2 | Sat 19 Dec | To Do | |
| 601 | Run the initial bulk ingestion on the deployed environment and smoke-test retrieval | M1 | B | 1 | Sat 19 Dec | To Do | |
| 672 | Contract tests: kb.chunks table contract and chunk id checked in both the ingestion and... | M1 | C | 1 | Sat 19 Dec | To Do | |
| 698 | Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the... | M1 | B | 2 | Sat 19 Dec | To Do | |
| 341 | In-app notifications and alerts only (no email, no SMS); manager "job done" alerts | M3 | B | 2 | Sun 20 Dec | To Do | |
| 668 | Multilingual eval set (Hindi, Marathi, Hinglish) and checks | M3 | C | 1 | Sun 20 Dec | To Do | |
| 680 | Self-healing simulation: scripted failed fix leads to a lesson, probation, and a... | M3 | C | 2 | Sun 20 Dec | To Do | |
| 681 | Fast-path tests: wrong-fault-code case, stale case, failed case blocked, shadow... | M4 | C | 2 | Sun 20 Dec | To Do | |
| 683 | Proof tests: blurry photo, reused photo, wrong QR, far-away location | M4 | C | 2 | Sun 20 Dec | To Do | |
| 163 | Section viewer API (ACL-checked) behind citation chips | M1 | B | 1 | Sun 20 Dec | To Do | |
| 565 | Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix... | M1 | B | 2 | Sun 20 Dec | To Do | |
| 643 | Index gate-passed image cases (caption + text embedding, doc_type image_case) and... | M1 | B | 2 | Sun 20 Dec | To Do | |

### 7. Contracts and versions
| ID | Contract | File | Version | Owner | Last change |
|---|---|---|---|---|---|
| C1 | API | `contracts/openapi/fieldserve.v1.yaml` | 1.0.0 | M1 then M2 | Phase 0 |
| C2 | Knowledge table contract (`kb.chunks`) | `contracts/kb_chunks.md` + migration | 1.0.0 | M1 | Phase 0 |
| C3 | MCP tool schemas | `contracts/mcp/*.json` | 1.0.0 | M2 (sms), M1 (knowledge) | Phase 0 |
| C4 | Ticket states | `spec/states.yaml` | 1.0.0 | M3 | Phase 0 |
| C5 | Config registry | `config/registry.yaml` | 1.0.0 | M2 | Phase 0 |
| C6 | DB migrations | `app/db/migrations/` | revision: (M1 fills) | table owners | Phase 0 |
| C7 | Fixtures | `fixtures/*.json` | 1.0.0 | M5 | Phase 0 |
| C8 | Ports | `app/providers/*/interface.py` | 1.0.0 | M1 | Phase 0 |
| C9 | Jobs and webhooks | `contracts/jobs.yaml` | 1.0.0 | M3 | Phase 0 |

### 8. Environments and resources (M1 fills in Phase 0, M5 completes on Day 1)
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

### 9. Rules (short)
Part 2 and Part 7 of the master plan. No shell scripts. One branch per task. Every pull request is reviewed by someone else. Contracts change only by the contract rule. Never commit secrets.

### 10. Integration results
| Date | Run | Step | Result (pass / fail / not yet) | Owner of fix | Notes |
|---|---|---|---|---|---|
| Sat 12 Dec | Integration 1 | | | | |
| Wed 16 Dec | Integration 2 | | | | |
| Sun 20 Dec | Rehearsal | | | | |

### 11. Blockers and bugs
| ID | Date raised | Raised by | Blocked task | Needs what, from whom | Needed by | Status | Solved on |
|---|---|---|---|---|---|---|---|

### 12. Open questions
| ID | Question | Asked by | Answer from M1 | Date |
|---|---|---|---|---|

### 13. How to update this file
1. **Who:** each person edits only their own rows (status, done date) and their own blockers. M1 edits everything else.
2. **When:** at 18:30 every day, and straight after any change in section 3, 7 or 8.
3. **How:** small pull request to `team/SSOT.md`. Title: `SSOT: <what changed>`. One approval.
4. **Every change** to section 3 (decisions) or 7 (contracts) also gets a line in `DECISIONS.md` or `CONTRACT_LOG.md`.
5. If something here is wrong, fix it. Do not leave it for later.


---

# Part 16. Logs (live copies: `team/CHANGELOG.md`, `team/CONTRACT_LOG.md`, `team/DECISIONS.md`)

## 16.1 Change Log

**Every merged change by every teammate gets one row here.** Three repos, one log. Contract changes also go in `CONTRACT_LOG.md`. Decisions go in `DECISIONS.md`.

## How to write an entry
1. Write it when you merge the pull request, not later.
2. One row per pull request. Add it at the **end** of the table. If two people add at the same time, keep both rows.
3. Fill every column. Write `none` instead of leaving it empty.
4. In "Affects others", name the person and say what they must do.

| ID | Date and time (IST) | Who | Repo | Task | Files or folders changed | What changed | Why | Part affected | Affects others? (who, and what they must do) | Pull request | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CL-001 | 6 Dec 2026 | M1 Siddharaj | all | Phase 0 | whole repos | Phase 0 base created | Start of build | everything | Everyone: pull `main`, read your guide | (link) | Merged |


## 16.2 Contract Log

**Every change to a contract file gets one row here.** Rule: master plan Part 6.4. Contract changes are their own pull request, labelled `contract`.

| ID | Date and time (IST) | Contract (C1 to C9) | Version before | Version after | Type (additive or breaking) | Changed by | What changed | Why | Who is affected | Approved by (owner, consumers, M1) | Code updated on (both sides) | Pull request |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CC-001 | 6 Dec 2026 | C1 to C9 | none | 1.0.0 | first version | M1 Siddharaj | All contracts created in Phase 0 | Start of build | Everyone | M1 | 6 Dec 2026 | (link) |

## Approval table (from the master plan)
| Contract | Approves a change |
|---|---|
| C1 API | Owner + M4 + M1 |
| C2 Index schema | M1 + any backend consumer |
| C3 MCP tools | Owner + M3 + M1 |
| C4 Ticket states | M3 + M2 + M4 + M1 |
| C5 Config registry | Key owner + M2 (new key: M2 only) |
| C6 DB tables | Table owner + M1 |
| C7 Fixtures | M5 + M1 |
| C8 Ports | M1 + adapter owner |
| C9 Jobs and webhooks | M3 + M1 |
Breaking change: every consumer must approve. Emergency: M1 alone, then log within 1 hour.


## 16.3 Decision Log

**Every team decision gets one row.** If it is not here, it was not decided. Write it the same day.

| ID | Date | Decision | Why | Decided by | Affects | Status |
|---|---|---|---|---|---|---|
| D-001 | 6 Dec 2026 | Deadline moved to 20 Dec 2026. All scope stays except the stretch list. | Team lead's choice | M1 | everyone | Active |
| D-002 | 6 Dec 2026 | Phase 0 built by M1 alone on Sun 6 Dec night. Others start Mon 7 Dec. | Unblock everyone | M1 | everyone | Active |
| D-003 | 29 Nov 2026 | M4 owns the whole frontend: customer, engineer, lead, admin. | Single owner | M1 | M4 | Active |
| D-004 | 29 Nov 2026 | Tasks stay with tracker v6 owners. No module split. | Keep plan simple | M1 | M2, M3, M5 | Active |
| D-005 | 29 Nov 2026 | M1 owns ingestion and retrieval. Ingestion code after Phase 0. | Lead owns shared pipeline | M1 | M1 | Active |
| D-006 | 29 Nov 2026 | Shell scripting only for CI and deployment, minimal. | Keep code readable | M1 | everyone | Active |
| D-007 | 29 Nov 2026 | CI is GitHub Actions. Every push reviewed by another teammate. | Quality | M1 | everyone | Active |
| D-008 | 29 Nov 2026 | One shared Azure PostgreSQL, one database for all five. | No local Postgres without Docker | M1 | everyone | Active |
| D-009 | 6 Dec 2026 | **Superseded by D-019.** (Was: no vectors in Postgres, Azure AI Search.) | Stack change | M1 | backend, ingestion | Superseded |
| D-010 | 29 Nov 2026 | Python 3.12, Node 22 LTS, pinned lock files. | Compatibility with future add-ons | M1 | everyone | Active |
| D-011 | 29 Nov 2026 | pytest, Vitest with React Testing Library, Playwright. | Standard tools | M1 | everyone | Active |
| D-012 | 29 Nov 2026 | Synthetic evaluation data. Teammates act as real engineers. | No real engineers | M1 | M5, M3 | Active |
| D-013 | 29 Nov 2026 | **Superseded by D-023.** | | M1 | | Superseded |
| D-014 | 29 Nov 2026 | Legal and HR review of location and retention is out of scope. | Not needed now | M1 | M2 | Active |
| D-015 | 29 Nov 2026 | Manuals, SOPs and bulletins already exist. Details later. | | M1 | M1, M3 | Active |
| D-016 | 6 Dec 2026 | M1 owns the SSOT. Integration days Sat 12 Dec and Wed 16 Dec. Freeze and demo Sun 20 Dec. | Sync | M1 | everyone | Active |
| D-017 | 6 Dec 2026 | No Docker on laptops and no containers anywhere. Shared Azure services instead. | Cost | M1 | everyone | Active |
| D-019 | 6 Dec 2026 | Stack: React+TS, Python+FastAPI, Azure PostgreSQL, pgvector, PG full-text, Foundry (LLM+embeddings), Prompt Shields, Content Safety, RBAC+RLS, Blob. All behind swappable adapters. | Manager and TPM direction | M1 | everyone | Active |
| D-020 | 6 Dec 2026 | Estimate flow: model builds with working, Pydantic + Python check, retry max 2, then draft needs review. Calculator tool added. | TPM approved | M1 | M2, M3 | Active |
| D-021 | 6 Dec 2026 | No containers. Frontend build copied into backend, one server (VM or other native host, target open). | Cost | M1 | M2, M5 | Active |
| D-023 | 6 Dec 2026 | No Azure Communication Services, SMTP, OTP or SMS. In-app notification + alert; customer submits stars + review + fixed yes/no; no review in 48 h closes the job. Customer login: registered phone + email. Separate entry per role, no role cards. | Simpler, no external cost | M1 | M2, M3, M4, M5 | Active |
| D-022 | 6 Dec 2026 | Ingestion upload page in the main web app, admin and lead only. | Simple ingestion | M1 | M1, M4 | Active |
| D-018 | 29 Nov 2026 | Phase 0 is change-proof for this project only (no reusable template). Foundation and domain layers, extension points, six change drills. Foundation changes need M1 and a version tag. | Major manager changes must not reopen Phase 0 | M1 | everyone | Active |
