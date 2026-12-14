# FieldServe AI: final folder structure (3 repos)

**For:** M1 Siddharaj | **Date:** Sun 29 Nov 2026 | **Status:** final for Phase 0. It replaces `BACKEND_REPO_STRUCTURE.md`, `FRONTEND_REPO_STRUCTURE.md` and `INGESTION_REPO_STRUCTURE.md` where they differ.

## 0. What changed from the older structure files
| # | Change | Why |
|---|---|---|
| 1 | **No Docker on laptops.** `docker/`, `docker-compose.yml` removed from backend and ingestion. A `deploy/Dockerfile` appears later, only for the Azure build (tasks 600 and the backend deploy task). | D-017 |
| 2 | **Contract files at the backend root:** `contracts/`, `spec/`, `config/`, `fixtures/`, `team/`. Frontend and ingestion hold read-only copies in their own `contracts/`. | Part 6 |
| 3 | **Foundation vs domain is visible in the tree.** Foundation folders are marked `[F]`. Only M1 edits them after Phase 0. | D-018, Part 4.7 |
| 4 | **Routers live inside each module** (`app/modules/<name>/router.py`). The app mounts them by folder convention. The old `app/api/v1/` folder is dropped. In the task guides, "app/api/v1" means "that module's `router.py`". | Drill (a), B17 |
| 5 | **Registries added:** router discovery, port/adapter registry, graph registry, MCP registry, job registry, route registry, nav registry. | B17, F9 |
| 6 | **Two different "core" names.** `app/core/` `[F]` is the foundation plumbing. `app/modules/core/` is a domain module (config values admin, policy and privacy rules, catalogue). Both exist on purpose. | Guides |
| 7 | **Frontend gets `src/mocks/` and `contracts/`.** Ingestion drops `docker/` and `jobs/` for tonight. | F4, D-017 |
| 8 | **Index schema (C2):** source of truth is the **ingestion repo** (`contracts/index_schema.json`). The backend keeps a pinned read-only copy. Tonight M1 writes it once and copies it to both. (Open question Q8 decides the copy check.) | C2 row, Q8 |

Legend: `[F]` foundation (Phase 0, M1 only after). `[D]` domain (owner in the SSOT). `[later]` do **not** create tonight. Owners: M1 Siddharaj, M2 Gauri, M3 Fatema, M4 Priyanshu, M5 Deepali.

---

## 1. Repo 1: `fieldserve-backend`
Modular monolith: one FastAPI app, one image, API and worker from the same code. Python 3.12.

```text
fieldserve-backend/
├── README.md                      # run steps, max 6
├── .env.example                   # names only
├── pyproject.toml                 # deps, ruff, pytest (pinned) + lock file
├── alembic.ini
├── .github/
│   ├── CODEOWNERS                 # [F] M1; domain folders per SSOT section 2
│   ├── pull_request_template.md   # Definition of Done
│   └── workflows/ci.yml           # [F] ruff, pytest, contract-version check (Python, not shell)
│
├── contracts/                     # [D] contract files, versioned
│   ├── VERSION
│   ├── openapi/fieldserve.v1.yaml # C1  (M1 until Phase 0 ends, then M2)
│   ├── index_schema.json          # C2  pinned copy (source: ingestion repo)
│   ├── mcp/
│   │   ├── sms-mcp.json           # C3  (M2)
│   │   └── knowledge-mcp.json     # C3  (M1)
│   └── jobs.yaml                  # C9  (M3)
├── spec/states.yaml               # [D] C4 ticket states (M3)
├── config/registry.yaml           # [D] C5 every config key (M2)
├── fixtures/                      # [D] C7 shared starter data (M5)
│   └── *.json
├── prompts/                       # [D] prompt store files + loader (M3)
├── team/                          # SSOT.md, CHANGELOG.md, CONTRACT_LOG.md, DECISIONS.md (M1)
│
├── docs/
│   ├── FOUNDATION.md              # [F] the list of foundation paths (CODEOWNERS reads it)
│   ├── ENVIRONMENTS.md            # (M5) resource names, no secrets
│   ├── plan/                      # the .md files from the kit
│   └── adr/                       # short decision notes
├── scripts/                       # Python only, no shell
│   ├── db_init.py                 # [F] schemas svc/app/kb + the five roles app, agent, worker, ingest, migrator
│   └── seed/                      # [D] loads fixtures and catalogue (M5)
├── eval/                          # [D] synthetic evaluation sets and runners (M5)
├── deploy/                        # [later] Dockerfile for the Azure build only
├── infra/                         # [later] Bicep (Phase 2)
│
├── app/
│   ├── main.py                    # [F] builds app, mounts routers + MCP by convention
│   ├── core/                      # [F] plumbing, no business logic
│   │   ├── settings.py            #     profiles: dev, test, production
│   │   ├── logging.py             #     JSON logs
│   │   ├── errors.py              #     RFC 7807
│   │   ├── security.py            #     tokens, cookies, role checks
│   │   ├── module_loader.py       #     finds app/modules/*/router.py
│   │   ├── startup_guard.py       #     production refuses Fake/mock adapters
│   │   ├── config_service/        #     reads config/registry.yaml, versioned, hot reload
│   │   ├── audit/                 #     audit log writer
│   │   └── idempotency/           #     Idempotency-Key handling
│   ├── db/                        # [F] sessions, base models, framework
│   │   ├── models/                #     per schema: svc, app, kb  [D] files added by owners
│   │   └── migrations/            #     [F] first migration; later ones [D] at the end of the chain
│   ├── providers/                 # [F] ports (C8): interface.py, fake.py, azure.py per port
│   │   ├── registry.py            #     adapter list, chosen by config key
│   │   ├── llm/
│   │   ├── embedder/
│   │   ├── vectorstore/
│   │   ├── guard/
│   │   ├── blobstore/
│   │   ├── notifier/
│   │   └── service_system/
│   ├── jobs/                      # runner [F]; handlers [D] (M3)
│   │   ├── runner.py              # [F] worker entry, Postgres job queue
│   │   ├── registry.py            # [F] reads contracts/jobs.yaml
│   │   └── handlers/              # [D] settle, learn_case, reflect_failure, retention
│   │
│   └── modules/                   # [D] each module: router.py, service.py, models, tests, README.md
│       ├── auth/                  # M2  login, refresh, lockout, roles as data
│       ├── core/                  # M2  config admin, policy and privacy rules, catalogue
│       ├── mock_sms/              # M2  mock service system (svc schema)
│       ├── tool_gateway/          # M2  schema, scope, policy, idempotency, audit, undo
│       ├── sync/                  # M2  offline batch sync
│       ├── mcp/                   # M2 client, servers/sms; M1 servers/knowledge
│       │   ├── client.py
│       │   ├── registry.py        #     MCP registry file
│       │   └── servers/{sms,knowledge,toolbox}/
│       ├── tickets/               # M3  12-state machine, approvals, timers, outbox
│       ├── notifications/         # M3  in-app, email, SSE stream
│       ├── agents/                # M3  (intake graph: M5)
│       │   ├── registry.py        #     graph registry
│       │   ├── checkpointer.py
│       │   ├── nodes/
│       │   ├── policy/            #     priority, estimator, confidence
│       │   └── graphs/{intake,triage,copilot,finish_settle}/
│       ├── images/                # M5  uploads, Blob, vision, similar search, retention
│       ├── retrieval/             # M1  query rewrite, hybrid search, re-check, citations
│       │   └── fastpath/          #     [later] Phase 2
│       ├── learning/              # M1  case builder, dedupe, approval, publish
│       └── feedback/              # M1  recommendations, outcomes, reflection, lessons
│
└── tests/                         # unit/, integration/, graphs/, contract/, drills/
```

**Rules:** a module owns its tables and exposes Python functions; other modules call those, never its tables. Agents never write SQL. Foundation code never imports `app/modules/*` (a test enforces it).

---

## 2. Repo 2: `fieldserve-frontend`
React + TypeScript + Vite PWA. Owner: M4 for everything. Node 22 LTS.

```text
fieldserve-frontend/
├── README.md                      # run steps, max 5
├── .env.example                   # VITE_API_URL, VITE_MOCK_MODE
├── package.json                   # pinned + lock file
├── tsconfig.json
├── vite.config.ts
├── staticwebapp.config.json       # routing, headers, fallback (Azure Static Web Apps)
├── .github/
│   ├── CODEOWNERS                 # M4 owns all; [F] paths need M1
│   ├── pull_request_template.md
│   └── workflows/ci.yml           # install, lint, type-check, test, build; generated-client check
├── public/                        # PWA manifest, icons
├── contracts/                     # READ-ONLY copies from backend. Never edit here.
│   ├── VERSION
│   ├── openapi/fieldserve.v1.yaml # C1
│   ├── states.yaml                # C4
│   ├── registry.yaml              # C5
│   └── fixtures/*.json            # C7
├── docs/                          # plan/, wireframes, screen list, device matrix, ENVIRONMENTS.md
│
├── src/
│   ├── main.tsx
│   ├── app/                       # [F]
│   │   ├── router.tsx             #     builds itself from the route registry
│   │   ├── routes.registry.ts     #     one line per screen: role, path, screen, feature flag
│   │   ├── nav.registry.ts        #     bottom navigation entries
│   │   ├── guards/                #     role guards read the registry
│   │   ├── providers/             #     auth, runtime config, query client
│   │   └── layout/                #     shell, bottom navigation
│   ├── api/                       # [F] GENERATED client. Never edited by hand.
│   │   ├── generated/
│   │   └── sse.ts                 #     SSE helper
│   ├── mocks/                     # [F] mock mode: answers the contract from contracts/fixtures
│   ├── components/                # [F] base set: button, field, card, table, loading, empty, error
│   ├── hooks/                     # useSSE, useAuth, useUpload, useOffline, useRuntimeConfig
│   ├── styles/                    # design tokens, global CSS
│   ├── lib/                       # date and cost formatting, validation
│   ├── types/                     # UI-only types
│   └── features/                  # [D] one folder per area + one line in routes.registry.ts
│       ├── customer-chat/         #     sign-in, streaming chat, summary card, ticket status, feedback
│       ├── engineer/              #     jobs, visit pack, copilot/, finish/ (Finish wizard)
│       ├── lead/                  #     board, Ticket 360, approvals, escalations, audit + undo, KB admin
│       ├── admin/                 #     users, certifications, contacts, settings
│       ├── images/                #     upload widget, consent line, similar-images card
│       └── learning/              #     "fix didn't work" form, learning review queue
│
└── tests/
    ├── unit/                      # Vitest + React Testing Library
    └── e2e/                       # Playwright
```

**Rules:** no business rules, no database, no AI calls, no secrets. 360 px phone first. Touch targets 44 px or more. No token in local storage. Ingestion repo: no contact.

---

## 3. Repo 3: `fieldserve-ingestion`
Batch Python tool. Python 3.12. Owner: M1.

```text
fieldserve-ingestion/
├── README.md                      # purpose, pipeline, commands
├── .env.example                   # names only
├── pyproject.toml                 # ruff, pytest, pinned + lock file
├── .github/
│   ├── CODEOWNERS                 # M1
│   └── workflows/ci.yml           # install, ruff, pytest
├── contracts/                     # C2 source of truth
│   ├── VERSION
│   └── index_schema.json          # index fieldserve-kb, chunk id, doc_type list, acl_role, product_id
├── docs/                          # plan/, design note, duplicate rule, how to add a doc type
│
├── ingest/
│   ├── cli.py                     # run, run --doc <id>, run --dry-run, validate
│   ├── config.py                  # chunk size, overlap, batch size: config values, not constants
│   ├── pipeline.py                # load > parse > chunk > tag > embed > upsert > register > report
│   ├── loaders/                   # Blob or local folder; manifest
│   ├── parsers/                   # PDF to sections with section_ref
│   ├── chunking/                  # about 400 tokens, 15% overlap
│   ├── tagging/                   # acl_role, product_id, doc_type, canary tokens
│   ├── embedding/                 # batch embedder, retry, backoff
│   ├── providers/                 # Embedder, VectorStore: interface.py, fake.py, azure.py
│   ├── store/                     # index upsert/delete, kb.documents registration (role ingest_rw), run records
│   └── reports/                   # run summary, orphans, ten spot-check searches
│
├── corpus/                        # sample manuals, SOPs, bulletins: public/ and restricted/ (no real confidential files)
├── historical_work_orders/        # the 300 closed work orders for resolved cases
├── tests/                         # parser, chunker, idempotency, Fake-vs-Azure parity
└── deploy/                        # [later] Container Apps Job definition, Dockerfile (task 600)
```

**Rules:** knowledge chunks live in Postgres `kb.chunks` (text, `vector(1536)` and a generated full-text column; decision D-019, contract C2 version 2.0.0). Ingestion writes with the `ingest_rw` role. A re-run changes nothing.

---

## 4. Tonight: what to create
| Repo | Create tonight | Leave for later |
|---|---|---|
| Backend | Everything marked `[F]`, all module folders with a one-line `README.md`, `contracts/`, `spec/`, `config/`, `fixtures/`, `team/`, `docs/`, `scripts/db_init.py`, `tests/` | `deploy/`, `infra/`, `modules/retrieval/fastpath/` |
| Frontend | All folders above, the registries, `contracts/`, `mocks/`, `tests/` | none |
| Ingestion | README, `contracts/`, `ingest/` folders with one-line `README.md` each, `tests/`, CI file, `corpus/` | `deploy/`, pipeline code (Day 1 to 3) |

**One open point:** change 8 (C2 source of truth) and the shared-DB rules (Part 3.4) wait for your approval. Everything else follows decisions you already approved.
