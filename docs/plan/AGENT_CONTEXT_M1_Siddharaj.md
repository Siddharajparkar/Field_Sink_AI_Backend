---
name: agent-context-m1
description: Agent briefing for M1 Siddharaj: end-to-end FieldServe AI context, rules, stack-change playbook and own scope. Read first, then the person guide.
core_version: "CORE v1.0 - 6 Dec 2026"
---

# Agent Context for M1 Siddharaj

**Project:** FieldServe AI (Parkar AI Intern, Use Case 2). **Deadline:** Sun 20 Dec 2026. **Companion file:** `GUIDE_M1_Siddharaj.md` (task source). **Core version:** `CORE v1.0 - 6 Dec 2026`.
**Sections A to L are the same in all five context files. Sections M to R are only for M1 Siddharaj.**

## A. How to use this file

**What this file is.** It is the agent briefing for one team member. It gives a coding agent (a Claude session or any other agent) the same end-to-end context the planning partner has. It sits next to your person guide.

**Read in this order:**
1. This file (`AGENT_CONTEXT_Siddharaj.md`): who we are, the design, the rules, how to change the stack, and your own scope.
2. Your person guide (`GUIDE_Siddharaj.md`): the day-by-day task list with Why and How for every task. **This is the task source.**
3. `SSOT.md`: live task board, contract versions, environments, blockers. **If the SSOT and this file disagree on status, the SSOT wins. If they disagree on design, tell M1.**
4. `DECISIONS.md`, `CONTRACT_LOG.md`, `CHANGELOG.md`: what was decided and changed.
5. `FieldServe_Master_Plan.md`: the full plan. Open only the part you need (Part 2 rules, Part 3 data, Part 6 contracts).
6. The handoff PDF (`handoff docs.pdf`): six diagrams with a plain note in every box.
7. The contract files in the repo (`contracts/`, `spec/`, `config/`): **the contract wins over this text.**

**Core version:** `CORE v1.0 - 6 Dec 2026`. M1 updates the shared sections (A to L) in all five context files at the same time whenever a decision changes the design. If your copy is older than the one in the repo, stop and pull.

**First message to give an agent (copy this):**
> You are my coding agent on the FieldServe AI project. Read `AGENT_CONTEXT_Siddharaj.md`, then `GUIDE_Siddharaj.md`, then `SSOT.md`. Work on one task at a time, in the order of my guide. Before writing code for a task, tell me in 5 lines: the task id, the files you will touch, the contract it follows, the test that proves it, and any question. Do not change a contract, a dependency, a migration or the stack without my approval. Say when something here is unclear instead of guessing.

## B. The project in one page

**FieldServe AI** is a field-service and work-order agent. Parkar AI Intern project, Use Case 2. Deadline **Sunday 20 December 2026** (freeze 12:00, demo rehearsal 14:00, tag `release-20dec` at 17:00). It is an MVP: smallest thing that works end to end.

**The product flow:**
1. **Customer** chats with a bot (Intake graph). A ticket is created.
2. **Triage graph** classifies the fault, finds the asset, searches the knowledge base, builds an estimate, sets priority, picks an engineer and creates a work order. If the cost is over the threshold it creates a **draft** that the lead must approve.
3. **Engineer Copilot** answers from the knowledge base with citations. Official safety procedures are shown exactly as written.
4. **Engineer** finishes the job in a wizard (notes, photos, AI-reviewed visit log).
5. **Customer review (in the app only):** an in-app notification and alert arrives. The customer writes stars + review + "Is the problem fixed?" and presses Submit. **Yes** closes the job. **No** reopens it and alerts the lead. **No review in 48 hours** closes the job, flagged "no review". The 48 hours is a config value.
6. **Learning:** a closed work order can become a searchable case. A failed fix becomes a lesson. No human step: automatic gates only.
7. **Offline:** the engineer app queues work and syncs by fixed rules.

**Who is asked (only these):** the lead for money above the threshold; safety decisions; the customer for the review; the engineer for their own facts. Nobody else.

## C. Team and ownership

| Person | Role | Owns |
|---|---|---|
| M1 Siddharaj | Lead, integrator, **owns SSOT** | Phase 0 foundation, contracts, ingestion repo, retrieval, learning, knowledge-mcp, `app/providers/*/interface.py`. **Only M1 changes foundation files.** |
| M2 Gauri | Core backend | auth, config service, mock service system (`svc`), Tool Gateway, MCP client + sms-mcp + calculator tools, approvals, Settle, sync API, RLS roles and policies, CI/CD and serving the built frontend |
| M3 Fatema | Agents and lifecycle | LangGraph graphs (Triage, Copilot, Finish), ticket state machine, job queue, notifications, engineer offers, safety guard, prompt store, estimate node and checker |
| M4 Priyanshu | Frontend | whole frontend repo (customer, engineer, lead, admin) |
| M5 Deepali | Data and platform | Azure resources, seeds and fixtures, Intake graph, uploads and images, evaluation, observability, deployment |

Three repos: `fieldserve-frontend`, `fieldserve-backend` (modular monolith), `fieldserve-ingestion`. CODEOWNERS protect each owner's folders. **Nobody edits another person's folder. Ask the owner or open a pull request that the owner reviews.**

## D. Locked decisions (do not reopen without M1)

| ID | Decision |
|---|---|
| D-001 | Deadline 20 Dec 2026. All scope stays except the stretch list. |
| D-002 | Phase 0 built by M1 alone on Sun 6 Dec night. Others start Mon 7 Dec. |
| D-003 | M4 owns the whole frontend. |
| D-004 | Tasks stay with their tracker owners. No module split. |
| D-006 | Shell scripting only in CI and deployment files. Everything else is Python or Node. |
| D-007 | GitHub Actions for CI. Every push reviewed by another teammate. |
| D-008 | One shared Azure PostgreSQL, one database for all five. |
| D-010 | Python 3.12, Node 22 LTS, pinned lock files. |
| D-011 | pytest, Vitest + React Testing Library, Playwright. |
| D-012 | Synthetic evaluation data. Teammates act as engineers. |
| D-016 | M1 owns the SSOT. Integration days Sat 12 Dec and Wed 16 Dec. |
| D-017 | No Docker on laptops, no local Postgres, no containers anywhere. Shared Azure services instead. |
| D-018 | Phase 0 is change-proof: foundation and domain layers, extension points. Foundation changes need M1 and a version tag. |
| D-019 | Stack: React + TypeScript, Python + FastAPI, Azure PostgreSQL, pgvector, PostgreSQL full-text search, Microsoft Foundry (LLM + embeddings), Prompt Shields + Content Safety, RBAC + RLS, Blob. **Every service sits behind an adapter.** |
| D-020 | Estimates: the model builds the estimate with working; Pydantic checks shape; Python checks maths and facts; exact error returns to the model; max 2 retries; then a draft marked "needs review". Calculator tool added. Cost threshold enforced in code. Approved by the TPM. |
| D-021 | No containers. `npm build` output is copied into the backend and served from one server (VM or other native host; **target not fixed**). Static Web Apps removed. |
| D-022 | Ingestion has an upload page in the main web app, admin and lead only. |
| D-023 | No Azure Communication Services, SMTP, OTP or SMS. In-app notification + alert only. Customer login = registered phone + email (no code). No role cards; each role has its own separate entry. |

**Superseded (do not use):** D-009 (Azure AI Search), D-013 (OTP and email). Old text mentioning Azure OpenAI, Azure AI Search, Container Apps, ACR, Static Web Apps, OTP, Docker is stale.

**Open decisions (not answered yet; use the default and do not hard-code):**

| Decision | Default until M1 decides |
|---|---|
| Embedding model and vector size | A 1,536-dimension Foundry model. M1 chooses on Day 1. |
| RLS scope | `kb` tables and the agent role first, then customer-scoped tables |
| Calculator tool location | Own tool set in the MCP layer, not the toolbox |
| Hosting target for the single server | Not fixed. Deploy step stays neutral. Decide before Day 5. |
| Ingestion trigger | Upload page queues an `ingest_run` job run by the worker; ingestion repo stays separate |
| Customer login strength | Phone + email only, as decided. Weak: revisit (for example an admin-set password) before the demo. |

## E. Final technology stack and its swap point

| Layer | Choice | Swap point (adapter or place) |
|---|---|---|
| Frontend | React + TypeScript (Vite), PWA | Typed client generated from the OpenAPI file (C1); mock mode from fixtures (C7) |
| Backend | Python 3.12, FastAPI, Alembic, SQLAlchemy | Modules behind ports (C8) |
| Agents | LangGraph, Pydantic | Thin graphs over plain domain services |
| Tools | MCP (FastMCP, Streamable HTTP), inside the backend | Tool schemas (C3); allow-list per graph |
| Database | Azure Database for PostgreSQL 16 | Connection config; extensions allow-listed; roles |
| Vector search | pgvector (HNSW) in the same database, table `kb.chunks` | `VectorStore` port; table contract C2 |
| Keyword search | PostgreSQL full-text (tsvector + GIN) | Same SQL as the vector search |
| AI platform | Microsoft Foundry: chat, small, vision and embedding models | `LLM` and `Embedder` ports; model names in config |
| Prompt security | Prompt Shields | `Guard` port |
| Content safety | Azure AI Content Safety | `Guard` port |
| Authorization | RBAC in the API + PostgreSQL row level security | RBAC dependency; RLS lives in migrations |
| Files | Azure Blob Storage | `BlobStore` port |
| Notifications | In-app only (SSE + bell) | `Notifier` port (only an in-app adapter exists, D-023) |
| Service system | Mock in the `svc` schema | `ServiceSystem` port |
| Secrets, logs | Key Vault (managed identity); OpenTelemetry to Application Insights | Config and exporter settings |
| CI and hosting | GitHub Actions; one app server; no containers | One neutral deploy step |
| Tests | pytest, Vitest + RTL, Playwright | -- |

Every port has a **real adapter** and a **Fake** adapter. Config picks which one runs. The **production profile refuses to start** if a Fake or mock adapter is selected.

## F. Architecture (what runs where)

**Runtime.** One app server: reverse proxy with HTTPS; **API process** (FastAPI; serves `/api` and the built frontend; every other path opens the app); **Worker process** (Postgres job table, `FOR UPDATE SKIP LOCKED`, retry and dead-letter). Managed Azure services: PostgreSQL, Blob, Key Vault, Foundry, Content Safety + Prompt Shields, Application Insights. Deployment: frontend CI builds `dist`; backend CI downloads it, copies it into the package, zips, deploys; the deploy step copies the package, runs migrations (from main only), restarts API and worker, and checks `/health`.

**Agent layer.**
- Graphs: **Intake**, **Triage**, **Copilot**, **Finish and Settle**. The model does the business thinking; code checks and enforces hard limits. State is saved in Postgres (LangGraph checkpointer; `app.agent_runs`, `app.agent_steps`).
- **MCP servers** (inside the backend): `sms-mcp` (read + write), `knowledge-mcp` (read + propose: `search_documents`, `get_section`, `similar_work_orders`, `propose_kb_entry`), calculator tools (sum, multiply, percent, hours-to-SLA; no side effects). An allow-list per graph and a signed acting-as token on every call. An optional MCP toolbox is the first thing cut.
- **Tool Gateway** is the only door for writes. Seven steps: check schema, check scope, check policy, check idempotency key, save before-snapshot, execute, write audit entry with the inverse operation. Undo is itself audited and detects version conflicts. A server-side hard limit blocks a work order above the cost threshold (HTTP 409).
- Graphs never call each other directly. They react to saved records and queued jobs. A `ticket.created` HMAC-signed webhook queues a triage job.

**Estimate flow (D-020).** Triage node builds the estimate with working. Pydantic checks the shape. Python recomputes sums, compares prices and stock with the database, recomputes time to SLA. A failed check returns the exact error to the model, at most 2 retries, then a draft marked "needs review". Over the cost threshold the draft waits for the lead.

**Database.** One PostgreSQL 16 with the `vector` extension. Schemas: `svc` (mock service system), `app` (application), `kb` (knowledge base). Foreign keys stay inside a schema.
- `kb.documents`: doc_id, doc_type, title, product_id, version, content_hash, blob_path, acl_role, status.
- `kb.chunks`: chunk_id = `doc:section:chunk`; text, `embedding` (vector), `tsv` (tsvector), content_hash, acl_role, product_id, status. **HNSW index** on the vector, **GIN index** on the tsvector. The pgvector index limit is 2,000 dimensions: a larger model needs reduced dimensions or `halfvec`.
- **Hybrid search:** rewrite the question, embed it (Foundry), run **one SQL** (full-text rank + vector rank + role and active filter), merge with RRF in code (top 8), re-check active and role (top 4), answer with `[S#]` citations and a verifier.
- **RLS:** database roles `app`, `agent`, `worker`, `ingest`, `migrator`. Each request sets user id and role inside its transaction. Missing context returns zero rows. `FORCE` RLS applies to table owners too. Customers read only their own rows.
- **Candidate** cases are never returned by search.

**Learning loop.** `wo.closed` -> `learn_case` -> case builder (personal data removed) -> same fingerprint? (link, stop) -> similar case at 0.92 or more? (link, stop) -> automatic gates (evidence gate + safety classifier) -> candidate -> nightly regression -> probation -> active. A failed fix runs `reflect_failure`: writes a lesson, raises the failure count, blocks the fast path; the lesson goes through the same gates. Fast path ladder: Tier 1 exact match (model, fault code, asset history); Tier 2 one vector search over active cases. Fast-path answers are suggestions, never applied automatically.

**Knowledge loading.** Upload page (lead or admin) -> `POST /kb/uploads` -> Blob + `kb.documents` row -> `ingest_run` job -> parse (keeps section numbers, tables, warning boxes) -> chunk (about 400 tokens, 15 percent overlap) -> embed (Foundry, batches of 16, retries) -> upsert `kb.chunks` (skips unchanged text by hash, removes old chunks) -> status in `kb.ingestion_runs`. The same code serves the first bulk load. Running twice changes nothing.

**Images.** EXIF stripped, SHA-256 and perceptual hashes, private Blob, short-lived links, 12-month retention job. Location is visible to the lead only and every view is logged.

**Frontend.** One React + TypeScript PWA with four separate role apps (customer, engineer, lead, admin) over one foundation: generated API client, mock mode, one route registry (no role cards, no picker), SSE hook, service worker and local drafts for offline, runtime config. Notification bell + alert for all roles. Knowledge upload page for lead and admin. Customer login: phone + email. Approval and estimate screens show the working and a "Needs review" badge. API base path is `/api`.

**API groups** (full list in C1): Auth, Config, Customer chat, Tickets, Approvals, Engineer, Copilot, Finish and review (`/jobs/{id}/request-review`, `/jobs/{id}/review`), Uploads, Lead, Admin, KB (`POST /kb/uploads`, `GET /kb/ingestion-runs`), Notifications, Sync, Health. Rules: every error is RFC 7807; every write accepts `Idempotency-Key`; lists are paged; ids are strings; times are ISO 8601 UTC.

## G. Contracts (the contract wins over the code and over this text)

| ID | Contract | File | Owner |
|---|---|---|---|
| C1 | API | `contracts/openapi/fieldserve.v1.yaml` | M1 then M2 |
| C2 | `kb.chunks` table | `contracts/kb_chunks.md` + migration | M1 |
| C3 | MCP tool schemas | `contracts/mcp/*.json` | M2 (sms), M1 (knowledge) |
| C4 | Ticket states | `spec/states.yaml` | M3 |
| C5 | Config registry | `config/registry.yaml` | M2 |
| C6 | DB migrations | `app/db/migrations/` | table owners |
| C7 | Fixtures | `fixtures/*.json` | M5 |
| C8 | Ports | `app/providers/*/interface.py` | M1 |
| C9 | Jobs and webhooks | `contracts/jobs.yaml` | M3 |

**Contract change rule:** (1) a contract change is its own pull request, labelled `contract`, touching only the file, the version and `CONTRACT_LOG.md`; (2) announce first: `CONTRACT CHANGE <ID>: what, why, who is affected`; (3) additive change needs owner + M1 + one consumer, breaking change needs owner + every consumer + M1; (4) merge the contract before the code; (5) additive raises the minor version, breaking raises the major; (6) M1 alone may approve an emergency and logs it within 1 hour; (7) never change a contract by editing the code. If code and contract disagree, the code is the bug.

## H. No business value in code

Thresholds, timers (including the 48 hours), the cost threshold, the 2-retry limit, prompts, tool allow-lists, routing rules, messages and languages come from **config** (C5, versioned in the database) or the **prompt store** (`prompts/`, versioned). Roles are data. If you are about to type a number or a message into code, stop and add a config key (a new key needs only M2) or a prompt. **Mocks and Fakes only in development.**

## I. Working rules

- **MVP rule:** smallest thing that works end to end. No tuning, no clever code. Every file readable in 5 minutes. Short comment on **why**. Each module has a README: what it does, how to run it, how to test it.
- **No shell scripts.** No `.sh`, `.bat`, `.ps1`, no Makefile. Typing `pip`, `npm`, `pytest`, `alembic`, `git` in a terminal is fine. Anything repeatable is a Python or Node program. Shell appears only in `.github/workflows/*.yml`, one tool call per `run:` line.
- **No local Postgres, no Docker, no containers.** Use the shared Azure services and Fake adapters.
- **Versions:** Python 3.12, Node 22 LTS. Pin every version, commit the lock file. **Adding a package needs M1 approval and a Decision Log line.**
- **Git:** `main` is protected. One branch per task: `feature/FSA-123-short-name`. One pull request per task, under one day of work. Every pull request needs one approval from someone who is not the author (reviewer replies within 2 hours). Contract and migration pull requests also need M1. Commit message: `FSA-123: what changed`. Never force-push `main`. **Never commit secrets, `.env`, keys or real customer data.**
- **Migrations:** one linear Alembic chain. Write it in your branch, apply it from an up-to-date `main` only, then post `MIGRATED`. Never edit an earlier migration. Seeds are idempotent. Test data is tagged `[T-initials]` or `test_`. Nobody drops or truncates tables they did not create. In Phase 0 the migration already created every table: **do not run a migration on Day 1.**
- **Done means all of:** (1) the task's "Done when" check passes; (2) a test is written or updated, passes locally and in CI; (3) pull request approved and merged to `main`; (4) README or docs updated if usage changed; (5) a row in `CHANGELOG.md`; (6) status set to Done in SSOT section 6 (only the owner edits their own rows); (7) `HANDOVER` posted if anyone depends on it.
- **Daily rhythm:** stand-up 09:30; pull `main` at 09:40 and 13:30; merge window closes 18:00; end-of-day SSOT update 18:30. Post a blocker within 30 minutes; voice call if blocked over 1 hour. **Never wait idle:** use fixtures or take the next task.
- **Channel messages:** `HANDOVER` (my part is ready for you), `GOT IT`, `READY`, `BLOCKED <why>`, `MIGRATED`, `CONTRACT CHANGE <ID>: ...`.
- **Integration days:** Sat 12 Dec and Wed 16 Dec. Any failed step in your area is fixed the same day. Freeze Sun 20 Dec 12:00, rehearsal 14:00, release tag 17:00.
- **Tests:** unit and integration (pytest); graph tests with a Fake LLM; RLS leakage tests; contract tests for `kb.chunks` and for every endpoint in C1; estimate-checker tests; frontend Vitest + RTL; one Playwright suite (customer chat, finish job, lead approval); offline-sync chaos tests; a held-out evaluation set.

## J. Stack change playbook (read this before touching any outside service)

**Principle.** Every outside service sits behind an adapter or a contract. A stack change should touch only: (a) one adapter, (b) config values, (c) a contract file if the shape changes, (d) a migration if stored data changes. It should **not** touch graphs, screens or business rules. If a plan seems to need that, stop and tell M1.

**The 10 steps for any stack change (the agent follows them in order and does not skip):**
1. **Raise it.** The member tells M1: what changes and why.
2. **M1 decides and logs it** as a new `D-0xx` in `DECISIONS.md`. Nothing starts before that.
3. **Find the impact** in the table below. List every file, table and person affected.
4. **Contract first.** If a shape changes (C1 to C9), open the `contract` pull request first (section G).
5. **Add the new adapter** next to the old one. Do not delete the old one yet. Select by config.
6. **Test with the Fake**, then with the real service in dev. Add or update the contract test.
7. **Migration if stored data changes.** Table owner writes it; M1 approves. Never edit an old migration.
8. **Switch config** in dev, run the integration check, then switch the production profile.
9. **Remove the old adapter** only after one clean integration run.
10. **Update the docs the same day:** `SSOT.md`, `CHANGELOG.md`, `CONTRACT_LOG.md`, the Master Plan part that describes it, the handoff PDF figure if a box changed, and the shared sections of **all five** `AGENT_CONTEXT_*.md` files (M1 bumps the core version).

**Impact table:**

| Change | What changes | What must NOT change | Owner of the work | Watch out for |
|---|---|---|---|---|
| Replace the chat or vision model, or the provider | `LLM` adapter; model names and budgets in config (C5); prompts re-tested | Graphs, tools, prompts' business rules | M1 (port), M3 (prompts and graph tests) | Re-run the evaluation set; the cost guard budgets; token meter units |
| Replace the embedding model or change the vector size | `Embedder` adapter; the `embedding` column and HNSW index in `kb.chunks` (migration, C2 major bump); **re-embed every chunk and every active resolved case** | Chunk ids, text, citations | M1 | 2,000-dimension index limit (reduce or `halfvec`); search quality regression; do not mix old and new vectors in one index; M1 designs how unchanged-hash chunks are forced to re-embed |
| Replace pgvector with another vector store | `VectorStore` port + new adapter; C2; the hybrid SQL moves out of Postgres or is split; RLS and role filter must be re-implemented in the new store | The cited-answer contract, `kb.documents` rows | M1 | The role and active filter must stay in the same query as the ranking; second check after ranking stays |
| Move to another PostgreSQL host or version | Connection config; allow-list the `vector` extension; recreate roles `app/agent/worker/ingest/migrator`; run migrations; run RLS tests | Migrations, RLS policies, SQL | M5 (platform), M2 (RLS) | Extension availability; `FORCE` RLS; the job queue relies on `SKIP LOCKED`; checkpointer tables |
| Move off PostgreSQL entirely | **Not a swap.** The design relies on RLS, pgvector, full-text, `SKIP LOCKED` and the checkpointer. Needs a new decision and a plan. | -- | M1 | Treat as a project change |
| Replace Prompt Shields or Content Safety | `Guard` adapter; safety tests (unsafe and benign sets) re-run | Where the guard is called in graphs | M3 | Latency; false positives on safety procedures |
| Replace Blob storage | `BlobStore` adapter; `blob_path` values in `kb.documents` and uploads; short-lived link logic | Table shapes | M5 | Private access; link expiry; existing paths |
| Add another notification channel (email, push) | New `Notifier` adapter; **D-023 forbids external channels now**, so a new decision is needed first | The review rule, the 48-hour close, in-app bell | M3 | Opt-in and consent; cost |
| Replace the mock service system with a real one | `ServiceSystem` adapter; `sms-mcp` tool bodies; C3 only if the shape changes | Graphs, Tool Gateway steps, the `svc` seed (stays for tests) | M2 | Identity of assets and tickets; idempotency keys |
| Change the hosting target | The single deploy step in the workflow; environment settings; reverse proxy; `/health` | App code, the package layout | M5, M2 | Do **not** introduce containers without a new decision (D-021) |
| Change the login method (for example Microsoft Entra ID) | Auth module; login endpoints in C1; RBAC dependency; user context for RLS | Roles as data, RLS policies | M2 | Customer phone + email login is a decision (D-023); do not remove it silently |
| Change the frontend library or UI kit | Frontend only; keep the generated client, route registry, mock mode, runtime config | C1, fixtures | M4 | Offline drafts and SSE hook behaviour |
| Change the agent framework | Graph shells and nodes in `agents/`; checkpointer | MCP tools, Tool Gateway, config, prompts store | M3 | Interrupts (human steps) and resumable state |
| Change a business number, timer, message or prompt | **Config or prompt store only.** No code. | Code | The key's owner | Versioned values; audit |
| Add a role or a product model | Data (roles are data); fixtures; route registry entry | Code paths per role | M2, M4, M5 | RLS policy and RBAC dependency still apply |
| Change Python or Node version | CI, lock files, README | Source | M1 | D-010; run all tests |
| Change the observability tool | OpenTelemetry exporter config | Instrumentation in code | M5 | Trace ids in `kb` retrieval logs |

**If a change is not in the table:** do not improvise. Write what you think is affected and ask M1.

## K. How the agent must behave

**Always:**
- Work on **one task at a time**, in guide order. Open the task's **Why / How / Done when** in your guide before coding.
- Before coding, state in 5 lines: task id, files to touch, contract followed, test that proves it, open questions.
- Read the relevant contract file first. **Code follows the contract.**
- Write the test with the code. Run lint, type-check and tests before saying done.
- Keep each pull request to one task and under one day of work.
- Use fixtures (C7), Fake adapters (C8) and mock mode so you never wait for another person.
- Say plainly when something is missing, wrong or contradictory. Quote the file and line.
- Prefer plain, short, command-style language in README and comments.

**Ask the member (who asks M1) before:**
- changing any contract, migration, dependency, port, config key shape or the stack;
- adding a package or a new file outside your folders;
- choosing between two reasonable technical options that are not already decided;
- touching a foundation file (only M1 does this).

**Never:**
- write a shell script, use Docker or a container, or run a local Postgres;
- hard-code a business value, a prompt, a threshold or a message;
- let a graph write data except through the Tool Gateway;
- paraphrase or shorten official safety procedures (they are shown as written);
- select a Fake or mock adapter for the production profile;
- commit secrets, `.env`, keys or real customer data;
- run a migration on Day 1, edit an old migration, or drop or truncate tables you did not create;
- edit another person's folder, or invent a fact that is not in the contract, the plan or the SSOT;
- mark a task Done without its check passing.

**Cut order if time runs short (M1 decides):** stretch list first, then the optional MCP toolbox. Nothing else is cut without M1.

## L. Glossary (plain words)

| Term | Plain meaning |
|---|---|
| Adapter / port | A small wrapper around an outside service so we can swap it. The port is the shape; the adapter is the real or Fake implementation. |
| Fake | A test stand-in for an adapter. Never used in production. |
| MCP | A standard way for an agent to call tools. Our tool servers run inside the backend. |
| Tool Gateway | The single checked door through which all agent writes pass. Every write is audited and can be undone. |
| pgvector | An open-source PostgreSQL extension that stores and searches vectors (meaning-based search). |
| HNSW / GIN | Index types: HNSW for vector search, GIN for keyword (full-text) search. |
| RRF | Reciprocal rank fusion: merges the keyword and vector result lists into one ranking. |
| RLS | Row level security: the database itself hides rows a user must not see. |
| Chunk | A small piece of a document stored with its vector. |
| Candidate / probation / active | Stages of a learned case. A candidate is never returned by search; probation and active cases are searchable. |
| Fast path | A quick answer from an exact or similar past case, shown as a suggestion. |
| SSE | Server-sent events: a one-way live stream from server to browser (chat, notifications, status). |
| SP | Story points (task size). Tier A core flow, B important extras, C hardening. |
| HANDOVER | The channel message that says your output is ready for someone else. |
| Phase 0 | The foundation M1 builds on Sun 6 Dec night (tag `phase0-v1`). |

---

# Only for M1 Siddharaj

## M. Your focus

**Your role in one line:** lead, integrator and keeper of the contracts and the SSOT.

**What you decide (nobody else does):** every contract change, every migration approval, every new package, every foundation-file change, the open decisions in section D, and the cut order if time runs short.

**Your technical centre of gravity:**
- **Phase 0 (tonight, Sun 6 Dec):** three repos, CODEOWNERS, the migration that creates every table, the ports and Fakes, config skeleton, endpoints answering from fixtures, graph shells, MCP stubs, worker entry, CI green, contracts C1 to C9, tag `phase0-v1`. Do not build more than the plan says; others start Mon 7 Dec 09:30.
- **Knowledge side:** pgvector migration and `kb.chunks` (C2), hybrid retrieval in one SQL, RRF merge, cited answer with `[S#]` and verifier, the ingestion repo (loader, parser, chunker, embedder, upserter), the upload API and `ingest_run` job, knowledge-mcp, the learning loop, self-healing and the fast path.
- **Day 1 decision you owe the team:** the embedding model and vector size (default 1,536). Everything in `kb.chunks` depends on it.
- **You review:** every contract and migration pull request, within 2 hours.
- **Stack changes:** you own steps 2, 4 and 10 of the playbook in section J, and you bump the core version in all five context files.

## N. Your scope, files and dependencies (copied from your guide; the guide is the source)

## 1. Your scope
You are the lead and the integrator. Tonight you build Phase 0. After that you own the **whole ingestion repo**, **retrieval** (hybrid search, knowledge MCP server, citations), the **learning loop** (case builder, duplicate checks, publish) and the **self-healing logic** (scoring, lessons, automatic gates, outcome monitor). You also own the contracts, the Single Source of Truth, the integration days and the final demo.

## 2. What you own
**Folders:**
- ingestion repo (everything)
- backend: `app/modules/retrieval/`, `app/modules/learning/`, `app/modules/feedback/`, `app/modules/mcp/servers/knowledge/`
- `contracts/kb_chunks.md`, `app/providers/*/interface.py` (C2, C8)
- `team/` documents (approve every edit to SSOT structure)

**Tables:** `kb.*`, `app.resolved_cases`, `app.case_links`, `app.lessons`, `app.recommendations`, `app.recommendation_outcomes`, `app.retrieval_logs`

**Contracts:** C2 index schema, C8 ports, C3 `knowledge-mcp` (and you approve every contract change)

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

## 3. What you get from Phase 0
- You built it. Check Part 4.3 and the hand-off message before Day 1.

## 4. What you depend on, and who depends on you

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

## O. Your task index (47 scheduled tasks, 83 SP)

Source: `GUIDE_M1_Siddharaj.md`. For every task read **Why** and **How (sub-tasks)** in the guide before you start. Planned days are Day 1 = Mon 7 Dec to Day 14 = Sun 20 Dec. Do them in this order.

| Day | Task | SP | Tier | Title | Where | Done when |
|---|---|---|---|---|---|---|
| Day 1 (Mon 7 Dec) | 524 | 2 | A | Split the repo skeleton into three repos (frontend, backend, ingestion); CODEOWNERS; shared contracts (index schema, OpenAPI) | backend: see module in SSOT | Three repos exist with README, CI stub and owners |
| Day 1 (Mon 7 Dec) | 540 | 2 | A | Ingestion repo bootstrap: package layout, config, CLI (ingest run), lint + test CI, Fake providers | ingestion: repo root, ingest/cli.py, ingest/config.py | ingest run --dry-run works locally with fakes |
| Day 1 (Mon 7 Dec) | 541 | 2 | A | Source loader: read corpus from Blob / local folder, manifest per document (doc_id, product_id, acl_role, version) | ingestion: ingest/loaders | Every corpus file appears once in the manifest with its ACL role |
| Day 2 (Tue 8 Dec) | 542 | 3 | A | Parser: PDF to sections with section_ref (headings + page), keeps tables and warning boxes | ingestion: ingest/parsers | Every section has a stable section_ref; sample of 10 sections checked by hand |
| Day 2 (Tue 8 Dec) | 720 | 2 | A | pgvector migration: extension, kb.chunks (text, vector, tsvector, ACL columns), HNSW + GIN indexes, kb.documents link | backend: app/db/migrations (kb.chunks) | Migration runs up and down; one test row returns from vector and keyword search |
| Day 2 (Tue 8 Dec) | 721 | 1 | A | RLS design note: DB roles (app, agent, worker, ingest, migrator), per-transaction context, policy list per table, FORCE RLS | docs/RLS.md in the backend repo | Note reviewed by Gauri and Fatema; table list agreed |
| Day 3 (Wed 9 Dec) | 165 | 2 | A | Ingestion repo: VectorStore interface + pgvector store (kb.chunks) + FakeVectorStore; table schema is the contract shared with the backend | ingestion: ingest/providers | Index created from code; search via interface works with Fake and Azure |
| Day 3 (Wed 9 Dec) | 543 | 2 | A | Chunker (~400 tokens, 15 % overlap) with metadata (doc, section, product, ACL) | ingestion: ingest/chunking | No chunk crosses a section; overlap verified by test |
| Day 3 (Wed 9 Dec) | 544 | 2 | A | Embedder step: batches of 16 via the Embedder interface, retry with backoff, Fake embedder for tests | ingestion: ingest/embedding | Run with Azure and with Fake gives the same chunk ids |
| Day 4 (Thu 10 Dec) | 162 | 3 | A | Hybrid retrieval in PostgreSQL: one SQL for full-text rank + pgvector rank + ACL filter, merged by rank fusion (RRF) in code | backend: app/modules/retrieval | Top-4 contains the gold section for ≥ 90 % of the 40 dev Q&A; restricted docs never returned to the wrong role |
| Day 4 (Thu 10 Dec) | 164 | 1 | A | Similar-WO search in backend retrieval: fault code + model match in SQL, plus resolved cases from the KB through hybrid search | backend: app/modules/retrieval | Returns ≥ 3 similar closed WOs for a seeded fault |
| Day 4 (Thu 10 Dec) | 545 | 2 | A | Upserter: id doc:section:chunk, content-hash idempotent, remove stale chunks, register kb.documents and an ingest run record | ingestion: ingest/store | Running twice changes nothing; stale chunks removed on re-run |
| Day 5 (Fri 11 Dec) | 182 | 1 | A | Copilot vision_extract for error-screen / label photos (attachment_id) | backend: app/modules/agents/graphs/copilot | Error code read correctly on sample photos |
| Day 5 (Fri 11 Dec) | 183 | 2 | A | Copilot fix path: query_rewrite + knowledge-mcp search + sufficiency + no-reliable-source | backend: app/modules/agents/graphs/copilot + app/modules/retrieval | Out-of-corpus question → explicit “no reliable source” |
| Day 5 (Fri 11 Dec) | 184 | 3 | A | Copilot cited_answer with [S#] citations + verifier + canary scan | backend: app/modules/agents/graphs/copilot + app/modules/retrieval | Zero unverifiable citations on 40-question set |
| Day 6 (Sat 12 Dec) | 166 | 3 | A | Provider adapters (LLM, Embedder, VectorStore, Guard, Mailer, Blob) for Foundry + 10 s timeout / 3-failure switch; any stack swappable by config | backend: app/providers (adapters) and ingestion: ingest/providers | /healthz shows active providers; degraded banner appears when one is down |
| Day 6 (Sat 12 Dec) | 546 | 2 | A | Initial bulk ingestion of the full corpus plus the 300 historical work orders as resolved cases into dev; validation report (counts, orphans, 10 spot searches) | ingestion: ingest/pipeline.py (run once, result in reports/) | Report shows 0 orphans and the 10 spot searches return the right section |
| Day 6 (Sat 12 Dec) | 549 | 1 | A | ACL and product tagging on every chunk (acl_role, product_id) + canary tokens in restricted bulletins | ingestion: ingest/tagging | Leakage canary never appears in a customer-role search |
| Day 7 (Sun 13 Dec) | 393 | 2 | A | knowledge-mcp server: search_documents, get_section, similar_work_orders, propose_kb_entry | backend: app/modules/mcp/servers/knowledge | Uncertified token never receives restricted chunks |
| Day 7 (Sun 13 Dec) | 523 | 2 | A | Ingestion design: initial bulk run (parse, chunk, embed, upsert, idempotent ids) and continuous learning flow with the duplicate rule (fingerprint + semantic threshold) | docs/ (design note in the ingestion repo) | Flow diagram + duplicate-rule decision table agreed with Fatema and Gauri |
| Day 7 (Sun 13 Dec) | 727 | 2 | A | Backend upload API (admin and lead only): store file in Blob, register document, enqueue ingest_run job; status endpoint | backend: app/modules/kb_admin + app/jobs (ingest_run) | Upload starts ingestion; status shows done or errors |
| Day 8 (Mon 14 Dec) | 522 | 2 | B | Retrieval / RAG design: index schema, hybrid query (BM25 + vector + ACL filter, RRF), top-8 to top-4, citations, confidence formula | docs/ (design note) | One page per step with inputs, outputs and failure path |
| Day 8 (Mon 14 Dec) | 550 | 2 | A | Query rewrite + embed query + same-SQL filter for active documents and role access (RLS as backstop) | backend: app/modules/retrieval | A document deactivated in Postgres never reaches the answer |
| Day 8 (Mon 14 Dec) | 560 | 1 | B | Learn-from-closed-work-order trigger: Settle emits an event and a learn_case job picks it up (retries, dead-letter) | backend: app/modules/learning | Closing a work order enqueues exactly one learn_case job |
| Day 8 (Mon 14 Dec) | 612 | 1 | B | Design fast path: tier 1 exact + symptom match, tier 2 vector, gate, staleness, shadow comparison | docs/ (one-page note in the repo) | Decision table for hit / miss / blocked |
| Day 9 (Tue 15 Dec) | 561 | 2 | B | Resolved-case builder: structured summary (model, fault code, symptoms, root cause, fix steps, parts, hours) with personal data removed | backend: app/modules/learning | Summary passes schema validation; no names, phones or emails in the text |
| Day 9 (Tue 15 Dec) | 562 | 1 | B | Exact-duplicate check: fingerprint of model + fault code + root cause + fix; same fingerprint means the case is NOT ingested again | backend: app/modules/learning | Second identical case is skipped; fingerprint stored with the existing entry |
| Day 9 (Tue 15 Dec) | 563 | 2 | B | Semantic near-duplicate check: embed the case, search resolved cases of the same model + fault code; similarity at or above the threshold (default 0.92, admin-tunable)... | backend: app/modules/learning | A reworded copy of an existing case is detected as duplicate |
| Day 9 (Tue 15 Dec) | 564 | 1 | B | Duplicate outcome: do not ingest; link the work order to the existing entry and raise its occurrence count. Novel outcome: create a candidate entry; automatic gates... | backend: app/modules/learning | Duplicate leaves the index unchanged; novel case appears in the approvals queue |
| Day 10 (Wed 16 Dec) | 547 | 1 | B | Incremental re-ingest: only changed documents (content hash), single-document mode used by the KB admin re-ingest button | ingestion: ingest/pipeline.py | Changed document re-indexed in under 1 min; unchanged documents skipped |
| Day 10 (Wed 16 Dec) | 630 | 2 | B | Fast path tier 1: exact match (model + fault code, asset history) + symptom match + top 2 alternatives + success rate shown | backend: app/modules/retrieval/fastpath | Wrong-fault-code case is not returned as the answer |
| Day 10 (Wed 16 Dec) | 631 | 2 | B | Fast path tier 2: one vector search over active (gate-passed) resolved cases only, threshold and gate (active, good record, no failure flag) | backend: app/modules/retrieval/fastpath | Unapproved or failed cases never come back |
| Day 10 (Wed 16 Dec) | 676 | 1 | B | Acceptance criteria with the manager: measurable targets (diagnosis accuracy on the real-engineer set, auto-triage rate, safety refusals) and the demo scenarios | docs/ (one-page note in the repo) | Targets and scenarios signed off |
| Day 11 (Thu 17 Dec) | 194b | 1 | C | Settle to ingestion path: publish a gate-passed KB entry: embed + insert into pgvector (kb.chunks) and register in kb.documents (backend continuous-ingestion pipeline) | backend: app/modules/learning (publish) + app/providers | Approved entry is retrievable by hybrid search within 1 min; failure leaves the entry pending |
| Day 11 (Thu 17 Dec) | 624 | 2 | B | reflect_failure job (automated): LLM only formats the lesson from the engineer-supplied cause and fix; lesson without engineer facts is held, never published | backend: app/jobs + app/modules/feedback | Lesson matches the engineer text; invented cause is rejected by the check |
| Day 11 (Thu 17 Dec) | 625 | 2 | B | Entry scoring: success / failure counts, caution flag after 1 attributed failure, demotion only after repeated failures, confidence penalty | backend: app/modules/feedback | One failure never demotes a good fix |
| Day 11 (Thu 17 Dec) | 628 | 1 | B | Retrieval returns worked AND failed cases and exposes an "already tried" block to the graphs | backend: app/modules/retrieval | Failed entry appears with its failure note |
| Day 12 (Fri 18 Dec) | 600 | 2 | B | Ingestion repo packaging: Python package + ingest_run entry point; CI test and publish; the job runs on the app server when started from the upload page or a command | ingestion: ingest/cli.py + .github/workflows | Merge to main builds the job; a manual run starts from the portal or CLI |
| Day 12 (Fri 18 Dec) | 632 | 2 | B | Staleness: cases store source document versions; a changed document marks them stale; automatic re-validation job | backend: app/modules/retrieval/fastpath | Updated bulletin makes dependent cases stale within one run |
| Day 12 (Fri 18 Dec) | 633 | 2 | B | Shadow mode: run full RAG in the background for fast-path hits, compare and log disagreement and timings | backend: app/modules/retrieval/fastpath | Disagreement rate and latency visible per tier |
| Day 13 (Sat 19 Dec) | 548 | 2 | B | Ingestion tests: parser and chunker unit tests, idempotency (run twice, no change), Fake vs Azure parity | ingestion: tests/ | Tests run in the ingestion repo CI and pass |
| Day 13 (Sat 19 Dec) | 601 | 1 | B | Run the initial bulk ingestion on the deployed environment and smoke-test retrieval | ingestion: jobs/ + Azure (record result in SSOT) | Deployed API answers 5 sample questions with citations |
| Day 13 (Sat 19 Dec) | 672 | 1 | C | Contract tests: kb.chunks table contract and chunk id checked in both the ingestion and backend CI | backend: .github/workflows + infra/ | Schema change fails the other repo build |
| Day 13 (Sat 19 Dec) | 698 | 2 | B | Dynamic catalogue and taxonomy: fault codes, products and safety tags read from the database; ingestion registers new ones; no code deploy | ingestion: ingest/store + backend: app/modules/core (catalogue tables) | New fault code appears in retrieval and vision checks after ingestion only |
| Day 14 (Sun 20 Dec) | 163 | 1 | B | Section viewer API (ACL-checked) behind citation chips | backend: app/modules/retrieval + app/api/v1 | Forbidden section → 404 (not 403) to avoid existence leak |
| Day 14 (Sun 20 Dec) | 565 | 2 | B | Recurring-issue recommendation: Triage and Copilot use the matching resolved case (fix, parts, occurrence count) when the same issue comes again | backend: app/modules/agents + app/modules/retrieval | Second ticket with the same fault shows the earlier fix as a cited recommendation |
| Day 14 (Sun 20 Dec) | 643 | 2 | B | Index gate-passed image cases (caption + text embedding, doc_type image_case) and similar-case lookup by photo description | backend: app/modules/images + app/modules/learning | Lookup returns earlier cases with photos |

## Stretch tasks (not scheduled; do them only if you finish early)
- 231 (2 SP) Architecture diagram + decision records (ADRs): as-built update after Phase 1
- 585 (1 SP) Bug triage and fixes before Phase 1 demo (own area)
- 703 (2 SP) Outcome monitor and circuit breaker: per-lesson repeat-fault and failure rates; automatic disable and...

## P. Who to coordinate with

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 182, they need 393, they need 625, they need 632, they need 633, they need 676 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | they need 162, they need 166, they need 183, they need 184, they need 545, they need 628 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 545, they need 563, they need 564, they need 612, they need 720, they need 721 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M4 Priyanshu | they need 162, they need 564, they need 565, they need 632, they need 633, they need 727 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

## Q. First-run check (Day 1, 10 minutes)

1. Pull `main` of the backend repo and the ingestion repo.
2. Follow README steps 1 to 6. Ask M1 privately for the `.env` values.
3. Run the tests. All pass.
4. Start the API. Open `/health`. Call the dev login for your role.
5. Run your module's Fake-adapter test.
6. **Do not run any migration.** Tables already exist. Migrations follow Part 3.4.
7. Post `READY` or `BLOCKED <why>` in the channel.

## R. Your checklist for every task

1. Read the task in `GUIDE_M1_Siddharaj.md` (Why, How, Done when) and the contract it follows.
2. Send the 5-line plan (section K) and wait for the go-ahead if anything is unclear.
3. Branch `feature/FSA-<id>-short-name`. Write the code and the test together.
4. Run lint, type-check and tests. Update the README if usage changed.
5. Open one pull request, ask one reviewer (two if it is a contract or migration, plus M1).
6. After merge: add a `CHANGELOG.md` row, set the task Done in SSOT section 6, post `HANDOVER` if someone depends on it.
7. If the stack, a contract or a decision is touched at any point, go to section J first.
