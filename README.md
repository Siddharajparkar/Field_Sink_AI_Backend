# FieldServe AI

A field-service and work-order agent: a customer reports a fault in chat, a ticket and work order are created, an engineer
gets a cited answer from the knowledge base, finishes the job, and the customer submits an in-app review.
Deadline: **Sun 20 Dec 2026**.

This file gets **every person from zero to a running system on their own computer**. Read the sections for your role,
do the steps in order, and check the "you should see" line after each step. Then open your own guide (section 10).

**Contents**
1. The three repos and what you take from each
2. Install the tools (once)
3. Get the code
4. Backend: run it, log in, test it
5. Frontend: take the contracts, run it, connect it to the backend
6. Ingestion: take the index contract, run it
7. Run all three together
8. Your working day (git, pull requests, handover)
9. Where things are, and how to add things
10. Where to read next
11. When something goes wrong
12. Rules for everybody

---

## 1. The three repos and what you take from each
There are three repositories. Each one builds and runs alone. They only share **contract files** (the written agreements).

| Repo | What it is | Who works in it | You need (tools) | You take from the others |
|---|---|---|---|---|
| **`fieldserve-backend`** (this one) | The API and the worker, the contracts, the fixtures (shared test data), the team documents | M1, M2, M3, M5 (M4 runs it to test) | Git, Python 3.11 or newer, `uv` | Nothing. It is the source of the contracts |
| **`fieldserve-frontend`** | The app (React, TypeScript, Vite, installable on a phone) | M4 | Git, Node 22 LTS | **From the backend:** the contract files (section 5, step 1) |
| **`fieldserve-ingestion`** | Reads the manuals, SOPs and bulletins and loads them into the search index | M1 | Git, Python 3.11 or newer, `uv` | **From the backend:** nothing to start. It is the **source of truth** for `contracts/index_schema.json`; the backend keeps a pinned copy |

Who sets up what:

| Person | Repos on your computer | Read |
|---|---|---|
| M1 Siddharaj | all three | sections 4, 5, 6, 7 |
| M2 Gauri, M3 Fatema, M5 Deepali | backend (add the frontend later for the joined runs on Thu 3 Dec and Sat 5 Dec) | sections 4, 7 |
| M4 Priyanshu | frontend, and the backend (to test against the real API) | sections 5, 4, 7 |

**The contract files** (written by M1, copied read-only to the other repos, never edited by hand there):

| Contract | File in the backend | Goes to |
|---|---|---|
| C1 API | `contracts/openapi/fieldserve.v1.yaml` | frontend `contracts/openapi/` |
| C2 index schema | `contracts/index_schema.json` (pinned copy; the ingestion repo owns it) | ingestion `contracts/` |
| C3 tool schemas | `contracts/mcp/*.json` | stays in the backend |
| C4 ticket states | `spec/states.yaml` | frontend `contracts/states.yaml` |
| C5 config registry | `config/registry.yaml` | frontend `contracts/registry.yaml` |
| C7 fixtures | `fixtures/*.json` | frontend `contracts/fixtures/` |
| C9 jobs and webhook | `contracts/jobs.yaml` | stays in the backend |
| Version of all of them | `contracts/VERSION` | frontend and ingestion `contracts/VERSION` |

---

## 2. Install the tools (once)
Do this on your own computer. Check each tool with the command shown.

| Tool | Who | Get it from | Check |
|---|---|---|---|
| Git | everyone | https://git-scm.com | `git --version` |
| Python 3.11 or newer | M1, M2, M3, M5 (M4 only to run the backend) | https://www.python.org | `python --version` shows 3.11 or higher |
| uv (installs the Python packages) | same as Python | `pip install uv==0.12.3` | `uv --version` |
| Node 22 LTS | M4, M1 | https://nodejs.org (choose 22 LTS) | `node --version` shows v22 |
| An editor (VS Code suggested) | everyone | https://code.visualstudio.com | |

No Docker, no database and no Azure account are needed to develop. On Python 3.11/3.12, tests start their own throwaway PostgreSQL 16 with pgvector. On Python 3.13/3.14, database tests require a disposable `TEST_DATABASE_URL`; without it, those tests are skipped.

Commands in this file are for **Windows PowerShell**. On Mac or Linux the same commands work in a terminal, except where a
PowerShell-only command is marked (for example `Invoke-RestMethod`, which has a `curl` line next to it).

---

## 3. Get the code
1. Accept the GitHub invitation for the repos you need (ask M1 if you did not get one). Your GitHub handle must be in `.github/CODEOWNERS`.
2. Tell git who you are (once): `git config --global user.name "Your Name"` and `git config --global user.email "you@example.com"`.
3. Make one folder for the project and clone the repos you need into it. M1 gives you the three GitHub addresses; they are not written here.
```
mkdir fieldserve
cd fieldserve
git clone <address of fieldserve-backend>
git clone <address of fieldserve-frontend>     # M4 and M1 only
git clone <address of fieldserve-ingestion>    # M1 only
```
Keep the three folders **next to each other**. Later steps use the paths `..\fieldserve-backend` and `..\fieldserve-frontend`.

---

## 4. Backend: run it, log in, test it
Everything below runs inside the backend folder: `cd fieldserve-backend`.

**Step 1. Install the packages.**
```
uv sync --frozen
```
You should see a list of installed packages and no red error. (`--frozen` means: exactly the versions in `uv.lock`.)

**Step 2. Run the tests.**
```
uv run pytest -q
```
On Python 3.11/3.12, the first run starts the throwaway database and runs database integration tests. On Python 3.13/3.14, those tests are skipped unless `TEST_DATABASE_URL` points to a disposable PostgreSQL 16 database with pgvector. Test counts change as tests are added; check the pytest summary. If anything fails on a fresh pull, post `BLOCKED` in the channel.

**Step 3. Start the API.**
```
uv run uvicorn app.main:app --reload
```
You should see `Uvicorn running on http://127.0.0.1:8000`. Leave this window open.

**Step 4. Check it is alive.** Open http://127.0.0.1:8000/health in a browser: `{"status":"ok"}`.
Open http://127.0.0.1:8000/docs for the interactive list of every endpoint.

**Step 5. Log in as any role** (customer, engineer, lead, admin). Open a **second** PowerShell window:
```
$login = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/dev-login -ContentType application/json -Body '{"role":"engineer"}'
$token = $login.access_token
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/engineer/jobs -Headers @{Authorization="Bearer $token"}
```
You should see a list with one work order. (Mac, Linux or Git Bash: `curl -X POST http://127.0.0.1:8000/api/v1/auth/dev-login -H "Content-Type: application/json" -d '{"role":"engineer"}'`.)
Dev login exists only in dev and test. The production profile does not even mount it.

**Step 6. Log in with the current customer or staff flow.** Customers use their registered phone and email together:
```
$customer = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType application/json -Body '{"email":"placeholder1@example.invalid","phone":"PLACEHOLDER-PHONE-1"}'
```
Staff use their registered email and password (the development fixture password for the lead is `fieldserve-dev`):
```
$lead = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType application/json -Body '{"email":"lead1@example.invalid","password":"fieldserve-dev"}'
```
Both return an `access_token`; the refresh token is sent only in an httpOnly cookie. These fixture accounts are for dev/test and cannot log in in production.

The dev users (all placeholders, from `fixtures/users.json`):

| Role | Phone | Email |
|---|---|---|
| customer | `PLACEHOLDER-PHONE-1` | `placeholder1@example.invalid` |
| engineer | `PLACEHOLDER-PHONE-E1` | `engineer1@example.invalid` |
| lead | `PLACEHOLDER-PHONE-L1` | `lead1@example.invalid` |
| admin | `PLACEHOLDER-PHONE-A1` | `admin1@example.invalid` |

Real phone numbers and emails are **never committed**. Login uses no one-time code, SMS or email delivery (decision D-023).

**What the backend does today (Phase 0):** all 59 operations in the API contract answer from the fixtures, with the roles the contract lists.
The config endpoints, customer phone-and-email login, staff password login, and customer review endpoints are implemented. The graphs, MCP servers and the worker are working shells.
Your module's `README.md` (in `app/modules/<name>/`) says what is real and what is still a stub.

**Do you need a database?** Not for development. Without `DATABASE_URL` the config and audit log are kept in memory.
The shared database is set up once by M1 (`docs/plan/dev.md`, section 1). **Never run a migration against the shared database unless M1 has said so.**

**The other commands you will use:**
| Command | What it does |
|---|---|
| `uv run ruff check .` | Style and bug check. CI runs it |
| `uv run pytest -q -k <word>` | Run only the tests whose name contains the word (each module README names its word) |
| `uv run python scripts/check_contract_versions.py` | Checks that all contract versions agree |
| `uv run python -m app.jobs.runner` | Starts the job worker (needs `DATABASE_URL`) |
| `uv run alembic upgrade head` | Creates the tables (needs `DATABASE_URL`; M1 only on the shared database) |

---

## 5. Frontend: take the contracts, run it, connect it to the backend
Who: **M4** (and M1). The frontend never touches the database and never calls Azure. It only talks to the API in the contract.

**Step 1. Take the contract files from the backend.** The frontend repo has a `contracts/` folder that is a **read-only copy**. From any PowerShell window
(replace the two paths if your folders are elsewhere):
```
$b = "$HOME\fieldserve\fieldserve-backend"; $f = "$HOME\fieldserve\fieldserve-frontend\contracts"
New-Item -ItemType Directory -Force "$f\openapi","$f\fixtures" | Out-Null
Copy-Item "$b\contracts\VERSION" $f
Copy-Item "$b\contracts\openapi\fieldserve.v1.yaml" "$f\openapi"
Copy-Item "$b\spec\states.yaml" $f
Copy-Item "$b\config\registry.yaml" $f
Copy-Item "$b\fixtures\*.json" "$f\fixtures"
```
You should see `VERSION`, `states.yaml`, `registry.yaml`, `openapi\fieldserve.v1.yaml` and the fixture files inside `fieldserve-frontend\contracts`.
Never edit those files in the frontend. To change a contract, post `CONTRACT CHANGE C1: what, why` in the channel (rule in section 12).

**Step 2. Install and run in mock mode** (no backend needed). Open the frontend folder and follow its `README.md` (steps 1 to 5). Typically:
```
cd ..\fieldserve-frontend
npm ci
npm run dev
```
Create a `.env` file from `.env.example` with `VITE_MOCK_MODE=true`. You should see the app at http://localhost:5173 with the four role shells.
In mock mode, the frontend uses its mock data and does not call backend authentication. When connected to the backend, use the customer or staff login flow in section 4.

**Step 3. Connect to the real backend.** Start the backend (section 4, step 3). In the frontend `.env` set:
```
VITE_API_URL=http://127.0.0.1:8000
VITE_MOCK_MODE=false
```
Restart `npm run dev`. The API base is `/api/v1` on that host. The backend already allows the browser address `http://localhost:5173` (CORS, with cookies).
Log in with the dev-login buttons, or with a phone number and a code: the code is printed in the backend window (section 4, step 6).
If the browser says `CORS` or `blocked`, see section 11.

**Step 4. Keep your copy up to date.** When the backend contract version changes you will be told in the channel. Copy the files again (step 1), then check from the **backend** folder:
```
uv run python scripts/check_contract_versions.py ..\fieldserve-frontend ..\fieldserve-backend
```
You should see `OK: contract versions agree`. CI runs the same check.

Facts the frontend relies on:
- Errors are `application/problem+json` (RFC 7807). Every write sends an `Idempotency-Key` header. Lists take `limit` and `cursor` and return `{items, next_cursor}`. Ids are strings, times are ISO 8601 UTC.
- The access token lives in memory only. No token in local storage. The refresh token is an httpOnly cookie named `refresh_token`; call `POST /api/v1/auth/refresh` with credentials included.
- Streams (chat, Copilot, notifications) are server-sent events with the events `token`, `message`, `citation`, `status`, `notification`, `ping`, `error`, `done`.
- Languages, flags and limits come from `GET /api/v1/config/runtime`. Do not hard-code them.

---

## 6. Ingestion: take the index contract, run it
Who: **M1**. The ingestion repo is a batch tool: it reads documents, cuts them into sections and chunks, embeds them and writes them to the search index. It never touches the frontend.

1. Same tools as the backend (Python 3.11 or newer, `uv`). Open `fieldserve-ingestion` and follow its `README.md`.
2. **What you take from the backend:** nothing to start. The ingestion repo **owns** `contracts/index_schema.json` (index `fieldserve-kb`, chunk id `doc:section:chunk`, the `doc_type` list).
   The backend keeps a pinned copy. If you change it, copy it to the backend in a contract pull request and check with
   `uv run python scripts/check_contract_versions.py ..\fieldserve-ingestion ..\fieldserve-backend` (run from the backend folder).
3. Locally it runs with **Fake** providers (no Azure). The ingestion code itself is M1's Day 1 to Day 3 work (tasks 540 to 546), so until then there is nothing to run except the contract.
4. Rules: Postgres gets rows only (`kb.documents`, chunk metadata, no text, no vectors). Vectors go to Azure AI Search. A re-run changes nothing.

---

## 7. Run all three together
Open **two** windows (three for M1 if ingestion is running).

| Window | Folder | Command | You see |
|---|---|---|---|
| 1 Backend | `fieldserve-backend` | `uv run uvicorn app.main:app --reload` | http://127.0.0.1:8000/health is ok |
| 2 Frontend | `fieldserve-frontend` | `npm run dev` | the app at http://localhost:5173 |

Check the whole path once: open the app, log in as customer (dev login or phone and code), and confirm the engineer's job list shows work order `wo-1` after logging in as engineer.
This is the smoke path in the plan (section 4.3).

---

## 8. Your working day
Times: stand-up **09:30**, pull `main` **09:40** and **13:30**, merge window closes **18:00**, end-of-day update **18:30**, M1 posts `MAIN GREEN` or `MAIN RED` at **18:45**.

**One task from start to finish** (task numbers and "done when" checks are in your guide):
```
git checkout main
git pull
git checkout -b feature/FSA-123-short-name        # one branch per task
# ... write the code in YOUR folder, with a test ...
uv run ruff check .
uv run pytest -q
git add <your files>
git commit -m "FSA-123: what changed"
git push -u origin feature/FSA-123-short-name
```
Open a pull request with the template. **One teammate who is not you must approve it** (answer within 2 hours). Merge it, then:
1. Add your own row to `team/CHANGELOG.md` (only your row, at the end).
2. Set the task to Done in `team/SSOT.md` section 6.
3. If someone is waiting for it, post: `HANDOVER FSA-123 merged. Use: <one line>. Contract change: none.` They answer `GOT IT` or `PROBLEM <what>`.

**Stuck?** Within 30 minutes post `BLOCKED FSA-<n> by <who>. I need <what> by <time>.` Meanwhile use fixtures or mock mode, or take the next task. Never wait idle.

---

## 9. Where things are, and how to add things
| Folder | What | Who may change it |
|---|---|---|
| `app/core`, `app/providers`, `app/db`, `app/main.py`, `app/jobs/runner.py`, `app/jobs/registry.py` | **Foundation** (plumbing). List: `docs/FOUNDATION.md` | M1 only |
| `app/modules/<name>/` | **Domain**: one folder per module, each with a README and its owner | the owner (`.github/CODEOWNERS`) |
| `contracts/`, `spec/`, `config/`, `fixtures/`, `prompts/` | The agreements (C1 to C9) and shared data | owners; contract rule in section 12 |
| `team/` | `SSOT.md` (status board), `CHANGELOG.md`, `CONTRACT_LOG.md`, `DECISIONS.md` | everyone edits only their own rows |
| `tests/` | `unit`, `integration`, `contract`, `graphs`, `drills` | everyone |
| `docs/plan/` | The plan, the five personal guides, `dev.md`, the folder structure | M1 |

Add things **without editing foundation files**:
| To add | Do |
|---|---|
| Endpoint or module | Add the endpoint to `contracts/openapi/fieldserve.v1.yaml` first (contract pull request), then a route in `app/modules/<name>/router.py` with `dependencies=guard("<operationId>")` |
| Config value | One entry in `config/registry.yaml` |
| Outside service | One file `app/providers/<port>/<name>.py` and `ADAPTERS__<PORT>=<name>` |
| Graph | A folder under `app/modules/agents/graphs/` and one line in `app/modules/agents/registry.py` |
| MCP server | A folder under `app/modules/mcp/servers/` and one line in `app/modules/mcp/registry.py` |
| Job type | A handler file in `app/jobs/handlers/` and one entry in `contracts/jobs.yaml` |
| Table | A new migration file at the end of the chain. Never edit an earlier one |
The full table with the test for each is in `docs/plan/dev.md`, section 5.

---

## 10. Where to read next
All documents are in `docs/plan/`:

| File | Read it for |
|---|---|
| **`dev.md`** | Which phase each person is in and the end-to-end instructions per person. **Start here after this README** |
| `GUIDE_M1_Siddharaj.md`, `GUIDE_M2_Gauri.md`, `GUIDE_M3_Fatema.md`, `GUIDE_M4_Priyanshu.md`, `GUIDE_M5_Deepali.md` | Your personal guide: every task with its folder and "done when" check |
| **`PHASE0_EXPLAINED.md`** | What Phase 0 built, why, and the answers to the usual questions. Read it if something looks strange |
| `FieldServe_Master_Plan.md` | The whole plan: decisions, data model, contracts (Part 6), daily rhythm (Part 7) |
| `FIELDSERVE_FOLDER_STRUCTURE_FINAL.md` | The folder structure of the three repos |

Each backend module also has a `README.md` in its folder: what it does, its routes, how to run and test it.

---

## 11. When something goes wrong
| Problem | Fix |
|---|---|
| `uv` is not recognised | Close and reopen PowerShell after `pip install uv==0.12.3`. Still no: `python -m uv --version` |
| `uv sync` says the Python version is wrong | You need Python 3.11 or newer. Run `python --version` |
| `uv sync --frozen` fails after a pull | Someone changed `pyproject.toml`. Run `git pull` again, then `uv sync --frozen` |
| First `pytest` run is slow or hangs | It downloads and starts a throwaway PostgreSQL 16 once. Wait a minute. Antivirus can block it: allow your user folder |
| `curl` does not work in PowerShell | In PowerShell `curl` is another command. Use `Invoke-RestMethod` as shown |
| Port 8000 is busy | `uv run uvicorn app.main:app --reload --port 8001` and use that port everywhere |
| Login returns 401 | Customers need their registered phone and email; staff need their registered email and password. Fixture accounts work only in dev/test |
| Browser says CORS or "blocked" | Open the app at exactly `http://localhost:5173` (or `http://127.0.0.1:5173`). For another address start the backend with `CORS_ORIGINS=["http://your-address"]` |
| `401` on a call | No or old token. Log in again. Tokens last 15 minutes; use `POST /api/v1/auth/refresh` |
| `403` on a call | Your role is not allowed for that endpoint. The contract file lists the roles in `x-roles` |
| The contract test fails with "not implemented" or "not in the contract file" | The route and `contracts/openapi/fieldserve.v1.yaml` must match. Add the endpoint to the file first |
| A foundation test fails after my change | You edited a foundation file. Post `FOUNDATION CHANGE: what, why`; M1 decides within 2 hours |
| `check_contract_versions` says MISMATCH | Copy the contract files again (section 5, step 1) |
| Anything else | Post `BLOCKED` in the channel with the command and the last lines of red text |

---

## 12. Rules for everybody
- **One owner per folder.** Need a change in someone else's folder: open a pull request and ask the owner.
- **Foundation paths** are M1 only. **Contracts** change only by their own pull request: announce `CONTRACT CHANGE <ID>: what, why, who is affected` first, merge the contract before the code, and update both sides within one working day.
- **Shared database:** a new migration goes at the end of the chain; apply it only from an up-to-date `main`, then post `MIGRATED <revision>`. Never delete what you did not create. Test rows start with `[T-<your initials>]`.
- **A new package** (`pyproject.toml`, `package.json`) needs M1's approval and a row in `team/DECISIONS.md`.
- **No shell scripts** (`.sh`, `.bat`, `.ps1`, Makefile). Python or Node programs only. In workflow files: one tool call per `run` line.
- **Vectors and full-text search use PostgreSQL with pgvector. No OTP, SMS or email-delivery login; staff use email and password.** No hard-coded business numbers or messages: use `config/registry.yaml`. Mocks only in dev: the production profile refuses them.
- **Never commit** secrets, `.env`, keys, or real customer, phone or email data. Ask M1 privately for any real value.
- Never force-push `main`. Every pull request needs one approval from someone who is not the author.
