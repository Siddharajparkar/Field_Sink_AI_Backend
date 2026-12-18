# Phase 0 explained: what was built, why, and every question you may have

**For:** the whole team (M1 presents; M2, M3, M4, M5 listen and ask). **Written:** Mon 30 Nov 2026.
**How to use this file:** read it top to bottom once. Every part has the same shape: **What it is**, **Why we built it**, **How you use it**, **What it does NOT do**.
Part 5 is a list of the questions people usually ask, each with a straight answer. Part 6 is a 30-minute running order for the presentation.

Numbers used below (checked on 10 Dec, after the rebase on decisions D-019 to D-023): 3 repos, 3 data stores, 3 database schemas, **57 tables** (4 migrations), **59 API operations** (54 paths),
**7 ports**, **13 backend modules**, **36 config keys**, **12 fixture files**, **274 tests**, **5 change drills**. The 29 Nov build had 58 tables and 8 ports; see Part 7 for what changed.

---

## Part 1. The story in one minute

We have 5 people and 7 working days (Mon 30 Nov to Sun 6 Dec). If we all started from an empty folder, three things would go wrong:
we would build parts that do not fit together, we would wait for each other, and we would each invent our own way of doing the same thing.

**Phase 0 is one day (Sun 29 Nov) where M1 builds the common base so that on Monday nobody waits and nothing has to be invented.**
After Phase 0 every person can: pull the code, run the whole backend on their laptop with no cloud, call every endpoint, log in as any role, run tests,
and start their own tasks by replacing a *stub* (a simple working placeholder) with the real thing, without asking anyone.

The base has three parts:
1. **Agreements in files** (the *contracts*): what the API looks like, what the data looks like, what the tools look like. Everyone builds against the file, not against someone's code.
2. **A running skeleton** (the *foundation*): the app, the database tables, the login, the config, the in-app notices, the safety checks, the test setup. It runs on fakes, so it needs no Azure.
3. **Rules that are enforced by tests**, not by good intentions (who may edit what, what may never reach production).

---

## Part 2. The big picture

```
                     fieldserve-frontend (M4)             fieldserve-ingestion (M1)
                     React app, runs in a browser          batch tool: documents -> search index
                              |                                      |
                 reads only the API contract                 owns the index contract (C2)
                              |                                      |
   +--------------------------v--------------------------------------v------------------+
   |                         fieldserve-backend (this repo)                              |
   |   contracts/  spec/  config/  fixtures/   <- the agreements and shared test data     |
   |   app/core  app/providers  app/db  app/main.py  app/jobs/runner   <- FOUNDATION (M1) |
   |   app/modules/<13 modules>                                        <- DOMAIN (owners) |
   +-------+------------------------+----------------------------+------------------------+
           |                        |                            |
   PostgreSQL: rows + kb.chunks (pgvector)          Azure Blob (files)
   schemas: svc, app, kb     index: fieldserve-kb          photos, source documents
```

**Why three repos?** Different people, different tools (Node versus Python), different release times. The frontend can ship without the backend and the ingestion job can run at night without the API.
**Why one backend repo for everything on the server side (a "modular monolith")?** With five people and one week, many small services would mean many deployments, many networks and many failures. One app with clear folders gives separation without the cost. A folder can become a service later.
**Why three data stores that never mix?** Each is good at one thing. Postgres is the source of truth for status and access. The search index is fast at similarity. Blob stores big files cheaply. They link only by ids (`chunk_id`, `doc_id`, `case_id`, `blob_path`). After every search the backend re-checks the hit in Postgres, so a deleted or forbidden document can never reach an answer.
**Why are vectors in Postgres now?** Decision D-019 (changed on 6 Dec; it replaces D-009, which kept vectors only in Azure AI Search). One database means one backup, one access check and no second copy that can drift. Knowledge chunks live in `kb.chunks`: text, a `vector(1536)` column with an HNSW index, and a generated full-text column with a GIN index, so a search can combine meaning and keywords. A test checks that `kb.chunks.embedding` is the only vector column.

---

## Part 3. What was built, piece by piece

Each piece: what, why, how to use it, what it does not do.

### 3.1 The folder structure and the two layers (foundation and domain)
**What.** The folder tree in `docs/plan/FIELDSERVE_FOLDER_STRUCTURE_FINAL.md`. Two layers:
- **Foundation** (`app/core`, `app/providers`, `app/db`, `app/main.py`, `app/jobs/runner.py`, `app/jobs/registry.py`, `scripts/db_init.py`, `.github/`): plumbing with no business logic. Only M1 edits it. The list is in `docs/FOUNDATION.md`.
- **Domain** (`app/modules/<name>/`, plus `contracts/`, `spec/`, `config/`, `fixtures/`, `prompts/`): the business. Each folder has one owner.

**Why.** The manager will change requirements during the week. If the plumbing is mixed with business code, every change reopens the plumbing and everyone's work breaks. With two layers, a major change is built *on top* of the foundation and the foundation never moves (decision D-018). Two import rules keep this true: domain may use foundation; **foundation never imports domain**. A test (`tests/unit/test_skeleton.py`) reads `docs/FOUNDATION.md` and fails if any foundation file imports `app.modules`.

**How you use it.** Put your code only in your own folders (`.github/CODEOWNERS` lists them). Need a foundation change? Post `FOUNDATION CHANGE: what, why`; M1 answers within 2 hours. Never wait: use a stub or a fake meanwhile.

**Does NOT do.** It does not stop you reading foundation code. It only stops you changing it.

### 3.2 Adding things without editing foundation (the extension points)
**What.** Eleven places where something new plugs in by *registering*, not by editing core files (full table: `docs/plan/dev.md` section 5): a module router (folder name), a config key (one line in the registry), an adapter (one file), a graph (folder plus one line), an MCP server (folder plus one line), a job type (handler file plus one line), a table (new migration), a role (a data row), a ticket state (edit `states.yaml`), an endpoint (contract first), a field on an API (additive contract change).
**Why.** "A new endpoint, table, adapter, graph, role or config value must not need a change to `app/main.py` or `app/core`." If it does, Phase 0 failed.
**Proof.** Five **change drills** (`tests/drills`) add a throwaway endpoint, table, config key, adapter and graph, and fail if any existing foundation file changed. Drill (e), a new role with a screen, is a frontend drill (M4 runs it).
**Why hashes and not `git diff`?** The repo had no commit yet, so the drills compare file hashes before and after. They keep running as permanent tests.

### 3.3 The app, settings, logs and errors
**What.**
- `app/main.py` builds the FastAPI app, checks the startup guard, adds CORS for the dev server, mounts every module router **by folder name**, and (if `FRONTEND_DIST` is set) serves the built frontend so the whole app is one server.  You never add a route here.
- `app/core/settings.py`: three profiles, **dev**, **test**, **production** (`APP_PROFILE`). Values come from environment variables. Nested values use two underscores (`ADAPTERS__LLM=azure`).
- `app/core/logging.py`: one JSON object per log line (easy to search later).
- `app/core/errors.py`: every error is **RFC 7807** (`application/problem+json`): `type`, `title`, `status`, `detail`, `instance`.

**Why a folder-name convention for routers?** If `main.py` listed every module, every new module would be a change to a shared file and a merge conflict between five people. With the convention you create `app/modules/<name>/router.py` and it is mounted.
**Why one error format?** The frontend writes one error handler, not fifty. It is also what the contract promises.
**Why profiles?** Production must behave differently (no fakes, no dev login). One switch controls it and the startup guard enforces it.
**Why all routes under `/api/v1`?** Room for a `/v2` later without breaking the app that is already installed on phones.

**How you use it.** `uv run uvicorn app.main:app --reload`, then http://127.0.0.1:8000/docs.
**Does NOT do.** Log shipping to Azure (task 106, M5).

### 3.4 The contracts (C1 to C9) and why they come first
**What.** Files that are the agreement between people and between repos:

| ID | File | What it fixes | Owner |
|---|---|---|---|
| C1 | `contracts/openapi/fieldserve.v1.yaml` | every endpoint (59), its request, response, errors, roles, paging, idempotency, SSE events | M1 then M2; M4 approves changes |
| C2 | `contracts/kb_chunks.md` | the `kb.chunks` table: chunk id `doc:section:chunk`, text, `vector(1536)`, full-text column, ACL fields, the six `doc_type` values | M1 (the ingestion repo keeps a pinned copy) |
| C3 | `contracts/mcp/sms-mcp.json`, `knowledge-mcp.json` | tool names and input/output schemas | M2 (sms), M1 (knowledge) |
| C4 | `spec/states.yaml` | the 12 ticket states and allowed moves | M3 (a **DRAFT**) |
| C5 | `config/registry.yaml` | every business value: type, bounds, default, owner | M2 |
| C6 | `app/db/migrations/` | the tables | table owners |
| C7 | `fixtures/*.json` | shared starter data | M5 |
| C8 | `app/providers/*/interface.py` | the ports | M1 |
| C9 | `contracts/jobs.yaml` | job types and the `ticket.created` webhook with HMAC | M3 |

**Why contract first.** "If the file says it, it is true. If it does not say it, ask before you assume." The frontend builds screens from C1 and the fixtures with no backend. The backend builds against the same file. They meet on Thursday and it fits, because both were checked against one file. If code and contract disagree, the contract wins and the code is the bug.
**How they are enforced (not just written).**
- `tests/contract/test_contract_files.py` lints every file (versions agree, states have no dead ends, registry values are within bounds and every missing value is marked `TODO-M1`, fixtures validate against the C1 schemas).
- `tests/contract/test_api_contract.py` calls **every** operation with the right role and checks the status and body against the schema, **fails if a route is not in the file, and fails if a file entry is not built**. So a new endpoint needs a contract pull request first.
- `scripts/check_contract_versions.py` compares a read-only copy (frontend, ingestion) with its source; CI runs it.
**Why version numbers and copies?** Each repo keeps a read-only copy. A version check catches "my copy is old" before it becomes a bug at the integration day.
**Contract change rule (Part 6.4).** Own pull request, announce first (`CONTRACT CHANGE C1: what, why, who is affected`), merge the contract before the code, both sides update within one working day. Additive change (new optional field or endpoint): owner + M1 + one consumer. Breaking change: owner + every consumer + M1.
**Does NOT do.** Contracts do not make the logic work. They fix the shape. Two items are **drafts** M1 must confirm: the 12 states (the plan says "12 states" but never lists them) and the sms-mcp tool names (the plan names only groups).

### 3.5 The fixtures (shared starter data)
**What.** 12 files in `fixtures/`: 2 product models, 10 fault codes with root causes, 3 customers with sites, 6 assets, 3 contacts, 3 engineers, 3 tickets (new, in progress, closed), 1 work order, 3 knowledge chunks with citations, 2 resolved cases, plus the 4 dev `users` and 4 `roles`.
**Why.** The same data drives the frontend's mock mode, the backend's answers and the tests. Everyone sees the same ticket `t-1` and the same work order `wo-1`.
**Rules.** M5 owns and grows them (the test counts are minimums). Every record must match the C1 schema. **Phone numbers and emails are placeholders** (`PLACEHOLDER-PHONE-1`, `...@example.invalid`): real contacts are personal data and never go into git.

### 3.6 The database: three schemas, 57 tables, five roles, row-level security
**What.**
- Schemas: **`svc`** (the mock service system: tickets, work orders, assets, engineers, parts, stock), **`app`** (the application: users, chat, agents, approvals, uploads, jobs, audit, config, learning), **`kb`** (knowledge: documents and chunks with text, a vector and a full-text column).
- **One migration** (`0001_initial.py`) creates the 58 first tables, empty. Alembic, one linear chain of four: `0002` adds pgvector to `kb.chunks`, `0003` removes the one-time-code table and gives `app.signoffs` the customer review (stars, text, fixed yes or no), `0004` turns on row-level security with FORCE. 57 tables in all. Foreign keys only **inside** a schema; links across schemas are plain ids.
- `scripts/db_init.py` (Python, you run it once with the admin login) creates the schemas, enables the `vector` extension and creates five database logins: **`app`** (the API: read and write `svc` and `app`, read `kb`), **`agent`** (the graphs, least privilege: read `svc` and `kb`, write only the agent trace tables), **`worker`** (like `app`), **`ingest`** (ingestion: `kb` only) and **`migrator`** (owns the tables, runs Alembic). One password per login from an environment variable, never stored. The design is in `docs/RLS.md`.
- Fixed status values: `resolved_cases.status` and `lessons.status` accept only `candidate`, `probation`, `active`, `demoted`, `quarantined`. A candidate is never returned by search.

**Why every table now.** "Nobody waits for a table." Gauri can build auth, Fatema can build jobs, Deepali can seed data on Monday morning without waiting for a migration review. Columns you need beyond the first set go in a **new migration at the end of the chain** (never edit an old one).
**Why no foreign key across schemas?** The three schemas belong to different owners and may move to different databases. Ids plus a check in code keep them independent.
**Why five roles and row-level security?** One shared database for five people is risky. The logins make accidents harder: ingestion cannot touch `app`, the API cannot write `kb`, an agent cannot write the system of record, and nobody uses the admin login for daily work. Row-level security (FORCE) is the second guard: if code forgets a filter, the database hides the rows the caller may not see, and with no caller set it shows nothing.
**Why ids are text?** The API contract says ids are strings and the fixtures use readable ids (`t-1`, `wo-1`).
**Shared-database rules (Part 3.4).** Apply a migration only from an up-to-date `main`, then post `MIGRATED <revision>`. Never drop or delete what you did not create. Test rows start with `[T-<initials>]`. Seeds are idempotent (run twice, nothing changes).
**Proof.** `tests/integration/test_database.py`: upgrade then downgrade then upgrade again works; every table in Part 3.2 exists; every table has a primary key; no cross-schema foreign key; no vector column or extension; the two roles have exactly the grants above.
**Does NOT do.** It has **not been run on the shared database**: that database does not exist yet. It was tested on a throwaway PostgreSQL 16. Two tables the plan needs later are missing and need a new migration: `stock_reservations` (task 396) and `svc.site_contacts` (task 304).

### 3.7 Ports and adapters (why nothing is tied to Azure)
**What.** A **port** is an interface for something outside our code. We have 7: **LLM, Embedder, VectorStore, Guard (content safety), BlobStore, Notifier, ServiceSystem (the mock service system)**. Each folder under `app/providers/<port>/` has:
- `interface.py`: the contract (M1 owns).
- `fake.py`: an in-memory version for dev and tests.
- `azure.py`: the real one. Built for **Blob, OpenAI chat and embeddings** (tested with stub clients only, **not against real Azure**). The others are stubs that raise "not built".

**Why.** "Every part can be built and tested without Azure." The LLM fake returns a fixed text; the vector store fake does cosine search in memory; the notifier fake remembers what was sent. A graph, a service or a test works with no internet and no cost.
**How you pick an adapter.** `ADAPTERS__<PORT>=<name>`, default `fake`. **Add an adapter = one file `app/providers/<port>/<name>.py` with `IS_FAKE` and `create()`, plus that one setting.** No registry edit.
**Why `IS_FAKE`?** The startup guard needs to know which adapters are fake (next section).

### 3.8 The startup guard (mocks can never reach production)
**What.** `app/core/startup_guard.py`, called when the app builds. In **production** it refuses to start if: any port uses a Fake or mock adapter, `JWT_SECRET` is missing. Also in production: dev-login is not mounted and the MCP stub servers are not mounted.
**Why.** The worst failure is a demo or a customer environment quietly running with a fake login or a mock service system. A guard that refuses to start turns a silent mistake into a loud one at deploy time. Tests prove it, including the case "everything real except one fake".

### 3.9 The config service ("no business number in code")
**What.** `app/core/config_service`. Every business value (cost threshold, timers, retry, retention, budgets, thresholds, the review deadline, token lifetimes, languages, flags) is a key in `config/registry.yaml` with type, bounds, default and owner. Values are stored **versioned** (`app.config_values`, `app.config_history`), **audited** (who, before, after, how to undo), validated against the type and bounds, and **reload within 60 seconds** without a restart. `GET` and `PUT /api/v1/admin/config/{key}` work (admin only).
**Why.** The manager will change the threshold or a timer. If it is in code, that is a deploy and a risk. As config it is one admin screen change that is audited and reversible. `bool` is not accepted as a number; unknown keys are refused.
**What is still empty.** 20 of 36 keys have no value (`TODO-M1`) because **the plan gives no number** and we do not invent business numbers. Code that needs one calls `require()` and gets a clear error until M1 sets it. Known values: OTP length 6, expiry 600 s, 5 attempts, token 15 min / 7 days, lockout 5, retention 12 months, duplicate threshold 0.92, chunk 400 tokens and 15 % overlap, embed batch 16, reload 60 s.
**Does NOT do.** Scopes (global / product / model) are not built (task 690, M2). Without `DATABASE_URL` the values live in memory.

### 3.10 Login without codes, and the customer review
**What.** There is no one-time-code service any more (decision D-023, built as D-043). Two flows replace it:
- **Login:** `POST /api/v1/auth/login`. A **customer** sends the registered **phone number and email together**. **Staff** (engineer, lead, admin) send **email and password** (scrypt hashes from the standard library, no new package). No code. The optional `role` is the login entry the person used (one entry per role, no role cards); it must match the account, or the answer is `401`. Every refusal gives the same `401` and takes the same time, so nobody can find out which contacts exist.
- **Customer review:** when the engineer finishes, `POST /jobs/{id}/request-review` sends the customer an **in-app notification** and starts a deadline (48 hours, config key `review.deadline_hours`). The customer answers with `POST /jobs/{id}/review`: **stars, a written review and "Is the problem fixed?"**. Fixed = yes closes the work order. Fixed = no reopens it (back to `in_progress`). No review before the deadline closes it, flagged "no review" (job type `review_deadline`). Only the owning customer can review.
**Why this change.** The manager's direction removed external delivery (no SMS, email or Azure Communication Services) to keep cost and moving parts down. Notifications are rows in `app.notifications` that the app shows (the `inapp` notifier adapter).
**What we gave up, honestly.** A code proves the person holds the phone. A customer login with phone and email only proves the person knows two registered details: anyone who knows both can sign in as that customer (the plan's open question Q1: an admin-set password may be added before the demo). Two things limit the damage: row-level security means a customer can only read their own rows, and staff accounts need a password.
**What was deleted:** `app/core/otp`, the OTP-delivery port, `/auth/otp/*`, the code-based sign-off, the OTP config keys and the table `app.otp_challenges`.

### 3.11 Login, tokens, roles and permissions
**What.**
- **Access token**: short-lived bearer token (15 min), kept in memory by the app. **Refresh token**: 7 days, in an **httpOnly cookie** the page's JavaScript cannot read. `POST /auth/refresh` gives a new access token.
- **Roles are data**, not a fixed list in code: `fixtures/roles.json` now, `app.roles` later. A new role is a data row plus an entry in the endpoint's `x-roles`; no code change.
- **Every route takes its allowed roles from the contract file** (`guard("<operationId>")`). There is no second list to keep in sync. Wrong or missing token: `401`; wrong role: `403`.
- **Dev login** (`POST /auth/dev-login`, `{"role": "..."}`) gives a token for any role. **Only in dev and test**; the production profile does not mount it (a test proves this).

**Why httpOnly cookie and memory token?** A token in local storage can be stolen by any script on the page. This way the long-lived secret is never readable by page code.
**Why dev login?** So every person can test every role screen in seconds, without a user table or a real phone number.
**Does NOT do.** Users come from `fixtures/users.json` (the customers and the engineer carry `customer_id` and `engineer_id`, which the row-level security uses). Staff passwords are scrypt hashes. In production the fixture users cannot log in at all until the users table lookup is built (task 113), so no dev password can ever work there. The dev staff password is `fieldserve-dev`.

### 3.12 All 59 endpoints answer from fixtures
**What.** Every operation in C1 exists, in its owner's module (`app/modules/<name>/router.py`), returns the right shape and status, and enforces the contract's roles. Most return fixture data. **Real, not stubbed:** health, all auth routes (login by registered contact, refresh, logout, `/me`, dev-login), the config endpoints, customer sign-off (stars, review, yes or no), and the request-sign-off notice.
**Why answer from fixtures.** The frontend needs a working API on Monday. Every endpoint exists, so M4 builds against it, and each owner replaces a fixture answer with real logic *without changing the shape*, and the contract test keeps proving it.
**Details worth knowing.**
- Errors are RFC 7807. Lists take `limit` and `cursor` and return `{items, next_cursor}`. Ids are strings, times are ISO 8601 UTC.
- Every write accepts an `Idempotency-Key` header, but **nothing enforces it yet** (task 123).
- Streams (chat, Copilot, notifications) are short finite **server-sent events** with the events `token`, `message`, `citation`, `status`, `notification`, `ping`, `error`, `done`.
- **CORS** is set so the app at `http://localhost:5173` can call `http://127.0.0.1:8000` with cookies. In production the backend serves the app itself, so no CORS is needed; it allows nothing unless `CORS_ORIGINS` is set.

### 3.13 Agents: graph shells, the checkpointer, and the MCP stubs
**What.**
- Four **graph shells** (`intake`, `triage`, `copilot`, `finish_settle`) built with LangGraph. Each is a straight line of nodes that asks the LLM port once per node. Every graph has the same `build(llm, checkpointer=None)`. A **graph registry** (`app/modules/agents/registry.py`) holds one line per graph. They run in tests with `FakeLLM`.
- A **Postgres checkpointer** (saves progress so a graph can pause and resume) in schema `app`; `scripts/setup_checkpointer.py` creates its tables once.
- Three **MCP servers as stubs** (`sms`, `knowledge`, `toolbox`) mounted in the same app at `/mcp/<name>/mcp` in dev and test. Tool names and inputs match `contracts/mcp/*.json` and a test checks it. The sms stub already refuses a work order at or above the cost threshold without an approval reference.

**Why shells.** "M3 and M2 start inside a working frame." The wiring (LangGraph, checkpointer, LLM port, registry) is proven, so Fatema and Deepali write nodes and prompts, not plumbing. **Why MCP?** Agents may change data only through MCP tools and the Tool Gateway; they never write SQL.
**Does NOT do.** No real classification, retrieval or tools yet; the Copilot answer is fixed text.

### 3.14 The worker and the job queue
**What.** `python -m app.jobs.runner` (or `--once`). Jobs live in `app.jobs`. `enqueue()` checks the job type and payload against `contracts/jobs.yaml`. A worker claims a job with `FOR UPDATE SKIP LOCKED` (two workers never take the same job), runs `app/jobs/handlers/<type>.py`, marks it done or failed, and retries with backoff **when the retry config values are set**. A failing job never stops the worker. Five job types exist with stub handlers: `triage_ticket`, `settle_work_order`, `learn_case`, `reflect_failure`, `retention`.
**Why Postgres as the queue.** No extra system to install, and the job row and the data change share one database. **Why a contract for jobs.** The producer and the handler author agree on the payload before either writes code.

### 3.15 Tests, CI and review rules
**What.**
- **255 tests** in five layers: `unit`, `integration` (a real PostgreSQL started by the test itself), `contract`, `graphs`, `drills`.
- `pgserver` (a dev-only package) starts a throwaway PostgreSQL 16 from the user folder: no install, no Docker, no Azure, no admin rights (decisions D-017, D-028).
- `.github/workflows/ci.yml`: install pinned packages, `ruff`, `pytest`, contract-version check. One tool call per `run` line, no scripts.
- `.github/CODEOWNERS` (each folder to its owner, foundation to M1) and a pull-request template with the **Definition of Done**.
- Tests also enforce: no `.sh`, `.bat`, `.ps1` or Makefile in the repo; foundation paths are owned by M1; CI lines are single commands.

**Why.** The rules are only real if something fails when they are broken. "CI green on a clean clone" means the next person can trust `main`.
**Why Python 3.11, not 3.12 (decisions D-025, D-047)?** 3.11 is what was installed on M1's laptop and nothing we use needs 3.12.
**Why no shell scripts (D-006)?** Anything repeatable is a Python or Node program, so it works the same on Windows, Mac and Linux and can be tested.

### 3.16 The documents
- **`README.md`** (repo root): step-by-step set-up for every person, from installing tools to running backend and frontend together.
- **`docs/plan/dev.md`**: which phase each person is in and end-to-end instructions. Its task tables are copied from the guides.
- **`docs/plan/GUIDE_M1` to `GUIDE_M5`**: each person's tasks with folder and "done when" check. Each task carries a **"Phase 0 built"** note: what already exists and what is left.
- **`docs/plan/FieldServe_Master_Plan.md`** and the folder structure file.
- **`team/`**: `SSOT.md` (status board), `CHANGELOG.md`, `CONTRACT_LOG.md`, `DECISIONS.md` (35 decisions so far).
- Every backend module has a `README.md` (what it does, its routes, how to run and test it).

---

## Part 4. What is NOT built (so nobody is surprised)

| Not built | Why not now | Who builds it |
|---|---|---|
| The frontend base (F1 to F9) and the ingestion repo base | Separate repos (the frontend session and M1) | M1, M4 |
| Real business logic behind most endpoints | Phase 0 is the frame; logic is Monday to Sunday | module owners |
| The shared Azure Postgres and every Azure resource | Not created yet; the Azure test domain will be used | M1 now, M5 Day 1 |
| Migration on the shared database | Database does not exist; tested on a scratch one | M1 |
| Azure adapters for Guard (Prompt Shields, Content Safety) and the Foundry LLM and embeddings | No resources; need SDKs | M1, M5 |
| Real text or email delivery of codes | No provider chosen | M2 (task 361), M5 (task 003) |
| Users from `app.users`, lockout, login rate limit, refresh rotation | The user table lookup is task 113 | M2 |
| `Idempotency-Key` enforcement | Header accepted only | M2 (task 123) |
| Business values (20 keys) | The plan gives no number; we do not invent | M1 |
| Final 12 ticket states, final sms-mcp tool names | The plan never lists them; drafts written | M1 with M2, M3, M4 |
| `ticket.created` webhook receiver route | Not in the API contract; needs a contract change first | M3 (task 124) |
| Tables `stock_reservations`, `svc.site_contacts` | Needed by later tasks | M2, M5 |
| First commit, push, branch protection, tag `phase0-v1`, hand-off message | Only M1 can do these | M1 |

---

## Part 5. Questions people ask, and the answers (with the reason)

### About the approach
**Q. Why did we spend a day on a base instead of starting features?**
A. Without it we would each build a different login, a different config style and a different error format, then lose Thursday merging them. One day now saves more than a day later, and nobody waits on anyone on Monday.

**Q. Why are there so many files that "do nothing" (stubs)?**
A. A stub is a working placeholder with the **right shape**. The frontend can call it today; the owner replaces the inside later. The contract test keeps checking the shape, so replacing the inside cannot silently break a caller.

**Q. Why fakes instead of the real Azure?**
A. Azure does not exist yet, costs money per call, needs internet and is shared. Fakes are free, instant and deterministic, so tests do not fail for random reasons. The real adapter is swapped in with one setting.

**Q. Is anything here "just for the demo" and thrown away?**
A. The stubs and fixtures answers are throw-away by design. The foundation (config, guard, adapters, row-level security, tests, CI) is meant to stay.

### About rules
**Q. Why can't I edit `app/core` or `app/providers`?**
A. Because everything depends on it. One careless change breaks five people. Post `FOUNDATION CHANGE: what, why`; M1 answers within 2 hours and tags a new version. You are never blocked: use a fake, a stub or the registry in the meantime.

**Q. Why can't I add an endpoint straight in my router?**
A. The contract test fails on any route not in `fieldserve.v1.yaml`, because the frontend and the generated client are built from that file. Add it to the contract first (a small pull request), then the route. Additive changes are quick to approve.

**Q. Why does every pull request need someone else's approval?**
A. A second pair of eyes finds mistakes before they reach `main`. The reviewer answers within 2 hours so nobody waits long.

**Q. Why do I need approval for a new package?**
A. Each package is a security, size and version-conflict cost for five people. M1 logs it in `team/DECISIONS.md`. Already approved: uv, SQLAlchemy, psycopg 3, pydantic-settings, PyYAML, jsonschema, openapi-spec-validator, httpx, langgraph-checkpoint-postgres, the MCP SDK, pgserver (dev), azure-storage-blob, openai, PyJWT.

**Q. Why can't I commit a real phone number or email, even for my own testing?**
A. Git keeps history forever and the repo is shared. Personal data cannot be removed later. Real contacts go in a private note.

**Q. Why no shell scripts?**
A. They break between Windows and Mac, cannot be unit-tested, and hide logic. A Python or Node program is readable and testable.

### About running it
**Q. Do I need a database, Docker or an Azure account to start?**
A. No. Without `DATABASE_URL` the config, codes and audit log are kept in memory, and the tests start their own throwaway PostgreSQL.

**Q. Why is the first `pytest` slow?**
A. It starts a PostgreSQL 16 once from your user folder. After that it is about 45 seconds.

**Q. I log in with a phone number, why is there no code?**
A. By decision D-023 there are no codes, texts or emails. Login is by a registered phone number or email; use one of the placeholder contacts in `README.md` section 4. If you get `401`, the contact is not registered for that login entry.

**Q. Why is the dev phone number `PLACEHOLDER-PHONE-1`?**
A. Real numbers must not be in git (see above). Placeholders behave exactly like numbers inside the system.

**Q. The browser says CORS or "blocked".**
A. Open the app at exactly `http://localhost:5173` or `http://127.0.0.1:5173`. For another address start the backend with `CORS_ORIGINS=["http://your-address"]`.

**Q. Why `401` or `403`?**
A. `401`: no or expired token. `403`: your role is not in that endpoint's `x-roles`. The contract file is the list.

### About the data
**Q. Why are all 57 tables there already, many empty?**
A. So nobody waits for a table. Add columns by a new migration at the end of the chain.

**Q. Why not one table per module owned in code, or an ORM model for each table?**
A. The migration is the single source for the tables. Each module owns its tables and exposes Python functions in `service.py`; other modules call those functions, never another module's tables. Agents never write SQL.

**Q. Why must I never run a migration on the shared database myself?**
A. One database, five people. Two migrations clashing can corrupt everyone's data. Apply only from an up-to-date `main`, then post `MIGRATED <revision>`.

**Q. Why does `kb.chunks` not hold the text?**
A. The text and vector live only in the search index (one copy). Postgres keeps ids and status so access can be re-checked.

**Q. A candidate case is in the table, why will search never show it?**
A. By design: a candidate is not retrievable until the automatic gates pass. The status check in the database allows only the five fixed values.

### About security and quality
**Q. Anyone who knows a registered phone number can log in as that person. Is that safe?**
A. It is weaker than a code and M1 accepted it (D-043). What limits it: the row-level security in the database means a customer account can read only its own tickets, chats and photos; staff entries are separate and only accept staff contacts; and a rate limit can be added. If the risk becomes unacceptable, a code step can be added back as a new adapter-based flow.

**Q. Why row-level security as well as role checks in the code?**
A. The code checks are written by five people in many places; one forgotten check leaks data. Row-level security is enforced by the database itself on the customer-owned tables, so a forgotten check shows nothing instead of everything. It fails closed: no caller set, no rows.

**Q. Can production start with the dev settings?**
A. No. The guard refuses without secrets and with any fake. Dev-login and MCP stubs are not mounted there.

**Q. How do we know the rules are not just words?**
A. Tests: foundation never imports domain; foundation is owned by M1; no scripts; `kb.chunks.embedding` is the only vector column; no cross-schema foreign key; row-level security fails closed; roles follow the contract; every contract route exists.

### Role-specific questions
**M2 Gauri**
- *Where is auth?* `app/modules/auth` (routes, `authenticate`) and `app/core/security.py` and `app/core/passwords.py` (tokens and scrypt, foundation). Replace the fixture user lookup with `app.users`.
- *Who owns the config service?* The **code** is foundation (M1). You own the **values** (`config/registry.yaml`) and the admin endpoints (`app/modules/core`).
- *Customer review (331, 332)?* Built as a stub with the real rules: `/jobs/{id}/request-review` sends an in-app notice and returns the deadline; `/review` takes `stars`, `text`, `fixed`. You add the database writes, and the `review_deadline` job that closes it after 48 hours.
- *sms-mcp tool names?* A draft. Confirm or change them in a contract pull request on Day 1.

**M3 Fatema**
- *Where do I put the state machine?* `app/modules/tickets`, reading `spec/states.yaml`. Review the draft states first with M2, M4, M1.
- *How do I run my graph in a test?* `registry.get_graph("triage", llm=FakeLLM(), checkpointer=memory_checkpointer())` (see `tests/graphs`).
- *How do I add a job?* A handler `app/jobs/handlers/<type>.py` with `handle(payload)` and one entry in `contracts/jobs.yaml`.
- *Webhook route?* Add it to the API contract first (contract pull request), then build it.

**M4 Priyanshu**
- *What do I take from the backend?* The contract files (copy command in `README.md` section 5). You never edit them.
- *What is the API base?* `/api/v1` on the backend host.
- *How do I log in during development?* Dev-login buttons (`POST /auth/dev-login`), or a registered phone or email (`POST /auth/login`, with the `role` of the entry). No code.
- *Login screens?* One entry per role, no role cards: customer asks for phone and email, staff ask for email and password. The review screen asks for stars, a written review and the yes/no. Notifications come from `GET /notifications` and the stream.
- *Languages list?* Still `TODO-M1`; read it from `GET /config/runtime`, never hard-code.

**M5 Deepali**
- *Can I grow the fixtures?* Yes. The counts are minimums. Every record must match the C1 schema; add new fixture files to the mapping in `tests/contract/test_contract_files.py`.
- *Where do the seeds go?* `scripts/seed/` as Python programs, idempotent.
- *Where is the Intake graph?* `app/modules/agents/graphs/intake/graph.py`, a shell with the standard `build()`.
- *Workflow files?* `.github/` is foundation. New workflow files are allowed but need M1's approval.

**M1 (to yourself)** Before the tag: frontend base, ingestion base, first commit and push, branch protection with "Require review from Code Owners", tag `phase0-v1`, hand-off message, run `db_init.py` then `alembic upgrade head` then `setup_checkpointer.py` on the shared database, answer the open decisions (D-031 PyJWT, D-032 states and tool names, D-041 approvals split).

---

## Part 6. A 30-minute running order for the presentation

| Minutes | What to show | Say this |
|---|---|---|
| 0 to 3 | Part 1 and the picture in Part 2 | "One day of base so nobody waits and nothing is invented." |
| 3 to 8 | Open `README.md` sections 1 to 4. Run `uv sync --frozen`, `uv run pytest -q`, start the API, open `/docs` | "From a fresh laptop to a running API in six steps, no cloud." |
| 8 to 13 | `contracts/openapi/fieldserve.v1.yaml` and `tests/contract/test_api_contract.py`; show the test failing when a route is missing | "The file is the truth. The test fails if code and file disagree." |
| 13 to 18 | Log in as engineer with dev-login; then `POST /auth/login` with a registered phone, then the same phone on the lead entry (401) | "Roles come from the contract. There are no codes: login is by a registered contact and each role has its own entry." |
| 18 to 22 | Foundation versus domain: `docs/FOUNDATION.md`, `.github/CODEOWNERS`; show a drill (`tests/drills`) | "You never edit foundation. You add by registering. Drills prove it." |
| 22 to 26 | Startup guard test; ports, `fake.py` and `azure.py`; config service and registry | "Production refuses mocks. Every business number is a config key." |
| 26 to 30 | Part 4 (what is not built), then each person opens their guide and reads their own "Phase 0 built" notes and first-run check | "Start tomorrow 09:30. Post READY or BLOCKED." |

**One sentence to close:** "Phase 0 gives you a working, tested frame and fixed agreements; your job from Monday is to replace stubs with real logic inside your own folder, keep the contract and the tests green, and tell the channel when something you built is ready."


---

## Part 7. What changed on 10 Dec (the rebase on decisions D-019 to D-023)

On 6 to 8 Dec the plan changed. Everything above describes the system **after** that change. Here is what moved and why, so nobody is confused by older notes.

| Before (29 Nov build) | Now | Decision |
|---|---|---|
| Vectors only in Azure AI Search, no pgvector | Vectors in Postgres `kb.chunks` (pgvector, full-text), contract C2 version 2.0.0 | D-019, D-042 |
| One-time codes by text or email, an OTP service and an OTP-delivery port (8 ports) | No codes. Login by registered contact (customer phone and email, staff email and password). In-app notices. 7 ports | D-023 |
| Sign-off by code (`request-signoff`, `signoff`) | Customer review: `request-review` and `review` (stars, text, fixed yes or no). Yes closes, no reopens, 48 hours of silence closes (flagged) | D-023 |
| Role checks in code only | Plus row-level security on customer-owned tables | D-019, D-044 |
| Frontend on its own server, CORS | Backend serves the built frontend in production. CORS only for the dev server | D-021, D-045 |
| Ingestion only as a batch repo | Admin and lead upload page, `POST /kb/documents`, `ingest_document` job. The repo stays as the pipeline | D-022, D-046 |
| No estimate tool | A calculator tool in the toolbox, `estimate.max_retries` 2 | D-020, D-048 |
| Deadline 6 Dec | Deadline 20 Dec, integration days Sat 12 and Wed 16 Dec | D-001, D-016 |

**Still to do after this rebase:** the Foundry adapters for the LLM and embeddings, the Prompt Shields and Content Safety Guard adapter, the lead-only location column rule, the login rate limit, the target host for the single server, and the new per-day task schedule (D-050). The decision log is `team/DECISIONS.md` (D-001 to D-050).
