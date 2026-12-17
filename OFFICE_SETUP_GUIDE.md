# FieldServe: office laptop setup guide

End to end, from an empty Windows laptop to the running application. No Azure account, Docker or database server is
needed: the backend starts its own PostgreSQL. All commands are for **PowerShell**.

## 1. What you need

| Tool | Version | Install |
|---|---|---|
| Git | any recent | `winget install Git.Git` |
| Node.js | **22** (the frontend asks for 22) | `winget install OpenJS.NodeJS.22` |
| uv (Python manager) | any recent | `winget install astral-sh.uv` |

Python is not installed by hand: uv downloads Python 3.12 itself. Close and reopen PowerShell after installing,
then check:

```powershell
git --version
node -v        # v22.x
uv --version
```

Internet access to the npm and Python package registries is needed for the first install. Behind a company proxy:

```powershell
$env:HTTPS_PROXY = "http://<proxy-host>:<port>"
$env:UV_NATIVE_TLS = "true"                      # use the Windows certificate store
npm config set proxy http://<proxy-host>:<port>
```

## 2. Copy the code

The local work has **not been pushed**, so copy it from the development laptop (USB stick or company file share).
Copy these folders side by side into one folder, for example `C:\work\fieldserve`:

```
fieldserve\
  1_backend_Field_Sink_AI_Backend\
  Field_Sink_AI_Frontend\
  2_ingestion_Feild_Sink_AI_Ingestion-pipeline\     (only needed for document ingestion work)
```

Keep the hidden `.git` folders: they hold the commits. Do **not** copy `node_modules`, `.venv`, `test-results` or
`.local_demo_db`. Do not put the folder inside OneDrive.

## 3. One-time install

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
uv sync --python 3.12

cd ..\Field_Sink_AI_Frontend
npm ci
```

## 4. Start (two terminals)

**Terminal 1, backend:**

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
$env:SEED_DEMO_PASSWORD = "choose-a-password"    # staff password; printed at start if you skip this
uv run python -m app
```

Wait for `DATABASE IS READY` and the sign-in details. The first start loads the dataset and takes about a minute.

**Terminal 2, frontend:**

```powershell
cd C:\work\fieldserve\Field_Sink_AI_Frontend
npm run dev
```

Open <http://localhost:5173>. API documentation: <http://localhost:8000/docs>. Stop each with `Ctrl+C`; the backend
then closes its connection pool and stops the database.

The one backend command does all of this: starts PostgreSQL (kept in `%USERPROFILE%\.fieldserve`), creates the
database logins, applies migrations, loads the dataset on the first start, opens the connection pool, and starts the
background job worker that runs Triage, settlement, ingestion and timers.

### Using your own PostgreSQL instead of the built-in one

Needs a running PostgreSQL 16 or later **with the pgvector extension** (the program cannot install either). Create
`1_backend_Field_Sink_AI_Backend\.env` (never commit it) with these names and your own values:

```
ADMIN_DATABASE_URL=postgresql://<admin user>:<password>@localhost:5432/fieldserve
APP_DB_PASSWORD=
AGENT_DB_PASSWORD=
WORKER_DB_PASSWORD=
INGEST_DB_PASSWORD=
MIGRATOR_DB_PASSWORD=
JWT_SECRET=               # a long random text
SEED_DEMO_PASSWORD=       # the staff password
```

Then `uv run python -m app`. It creates the database and the five logins if missing, applies migrations, loads the
data on the first run, adds the fault records to the knowledge base and starts. Running it again duplicates and wipes
nothing. The application itself connects as the limited `app` login, so row-level security stays in force. If
something is missing it stops and says what. A password with `@`, `:` or `/` in the address must be percent-encoded.

`http://localhost:8000/health` answers `"database": "connected"` when the link works.

### Opening it from a phone on the same network

In the frontend folder create `.env.development.local` (ignored by git) with the single line `VITE_API_URL=`, then:

```powershell
$env:VITE_DEV_PROXY_TARGET = "http://localhost:8000"
npm run dev -- --host
```

**Warning:** while `APP_PROFILE` is not `production`, anyone who can open that address can call `dev-login` and get
a lead session without a password. Use it only on your own private network and stop it afterwards.

Open the "Network" address it prints on the phone, and allow Node.js in the Windows firewall prompt. This is plain
HTTP: use it only on a trusted network. Delete the file to go back.

### Seeing the data in pgAdmin

Keep the application running. In pgAdmin: right-click **Servers** → **Register** → **Server**.

| Field | Your own PostgreSQL (`.env` set) | Built-in database (no `.env`) |
|---|---|---|
| Host | `localhost` | `127.0.0.1` |
| Port | your server's port, usually `5432` | line 4 of `%USERPROFILE%\.fieldserve\full_db\postmaster.pid`; it changes at every start |
| Maintenance database | `fieldserve` | `postgres` |
| Username | the admin user in `ADMIN_DATABASE_URL` | `postgres` |
| Password | that user's password | leave empty |

Tables are under **Schemas** → `svc` (customers, equipment, tickets, work orders, engineers), `app` (logins, chats,
agent runs, learning) and `kb` (documents, passages). Sign in as the admin user: the `app` login sees only the rows
that row-level security allows it.

### Loading your own documents

Keep the ingestion folder next to the backend folder and add `CORPUS_DIR=<folder with the PDFs and
knowledge_base_metadata.json>` to the backend's `.env`. At each start new and changed documents are loaded. A
`product_id` in the list must equal a product model id, or Triage will not use that document for the machine.

## 5. Sign in

One form; the account decides which dashboard opens.

| Role | Email | Password or phone number |
|---|---|---|
| Customer | sunil.naidu.westerngateway@example.invalid | 91-90000-74989 |
| Lead | rohan.deshpande.fieldserve-demo@example.invalid | the staff password |
| Engineer | sneha.kulkarni.fieldserve-demo@example.invalid | the staff password |

To have two roles open at once, use a normal window and a private window.

## 6. How the three agents are connected

They do not call each other. Each writes to the database, and the next one reads it.

```
Customer chat
   │  Intake graph: asks the questions, shows a summary, waits for "yes"
   │  writes  svc.tickets (summary, description, priority)   through the Tool Gateway
   │  queues  job triage_ticket
   ▼
Triage graph (background worker)
   │  reads the ticket and the machine's fault codes
   │  writes  fault, priority, estimate, work order           through the Tool Gateway
   │     ├─ under the cost limit  → offer to the best engineer
   │     ├─ at or over the limit  → Lead: Approvals          → offer after approval
   │     └─ cannot decide         → Lead: ticket page → "Send to an engineer" → offer
   │  also searches past repairs and the knowledge base and records a recommendation
   ▼
Engineer accepts the offer
   ▼
Copilot graph
   │  reads the same job: customer's description, fault, causes, parts, stock, past repairs
   │  plus knowledge-base passages the engineer is allowed to read
   │  proposes "Start the visit" / "Finish the job"; the engineer confirms
   ▼
Engineer: visit, notes, visit log (Finish-and-Settle graph), finish
   ▼
Customer: rate and close  → job settle_work_order: stock, parts, repair history, learning
                              → candidate case → automatic gates → searchable for the next job
         "Fix didn't work" → job reflect_failure, ticket goes back
```

Open dashboards refresh every 15 seconds, on a new notification and when the window gets focus.

## 7. Check the whole chain by hand

1. **Customer:** type `64DV-0825 is not working, it shows error E202`. Answer until the summary, reply `yes`.
2. **Lead:** Ticket board → the new ticket. Fault code, priority and history appear without reloading.
3. **Engineer** (the one offered; try the engineer accounts if it is not the one above): **Accept job** → open it →
   **Ask Copilot**: `Which parts do I need and are they in stock?` The answer names fault E202.
4. **Engineer:** **Start visit** → **Finish job** → notes → check the log → finish.
5. **Customer:** My tickets → rate and close.
6. **Lead:** overview shows the job under "Quality".

Also try: a problem with **no** error code (Lead sends it to an engineer), and Lead → Knowledge base → upload a
`.md`, `.txt` or `.html` file.

An offer expires after 30 minutes.

## 8. Automated checks

```powershell
# backend (about 7 minutes)
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
uv run pytest -q
uv run ruff check .

# frontend
cd ..\Field_Sink_AI_Frontend
npm run check

# browser journey: stop "npm run dev" first, keep the backend running on a NEW database (section 9)
npx playwright install chromium
$env:SMOKE_PROXY_TARGET = "http://localhost:8000"
$env:REAL_API_PASSWORD = "<staff password>"
npx playwright test journey --workers=1
```

The journey creates tickets, so run it on a database you can throw away.

## 9. Data

| You want to | Do this |
|---|---|
| Keep your data | nothing: it is kept between starts |
| Add new dataset rows | `uv run python -m app --reseed` |
| Use a second, empty database | `$env:FIELDSERVE_DB_DIR = "$HOME\.fieldserve\test_db"` before starting |
| Start from nothing | stop the backend, then delete `%USERPROFILE%\.fieldserve` (**all data is lost**) |

## 10. Problems

| What you see | What to do |
|---|---|
| `The local database needs Python 3.11 or 3.12` | `uv sync --python 3.12` |
| Port 8000 in use | `$env:PORT = "8001"`, and in the frontend folder `$env:VITE_API_URL = "http://localhost:8001"` |
| Frontend on 5174 instead of 5173, sign-in fails | close the other Vite window; the backend allows port 5173 |
| Database does not start after a power cut | start again; it repairs itself first and can take a few minutes |
| Sign-in locked | wait 15 minutes |
| A new ticket never gets an engineer | the lead opens it and uses **Send to an engineer** |
| Errors about files in use | move the folder out of OneDrive |

## 11. Commit and push from the office laptop

Both repositories are on the branch `feature/local-e2e` and have no remote. In each repository folder:

```powershell
git status
git log --oneline -5
git remote add origin <repository URL>
git fetch origin
git push -u origin feature/local-e2e
```

Then open a pull request into `main`, so that any difference from `main` is seen before merging.

## 12. Connecting Azure later

Set these before starting the backend (or in a `.env` file that is never committed). Names are in `.env.example`.

| What | Setting |
|---|---|
| AI model | `ADAPTERS__LLM=azure` and `AZURE_OPENAI_*` |
| Embeddings | `ADAPTERS__EMBEDDER=azure` (documents uploaded before this must be uploaded again) |
| Content safety | `ADAPTERS__GUARD=azure`, `AZURE_CONTENT_SAFETY_*` |
| Photo and file storage | `ADAPTERS__BLOBSTORE=azure`, `AZURE_STORAGE_*` |
| Database | `DATABASE_URL`, `DATABASE_URL_INGEST`, `JWT_SECRET`, `RUN_WORKER=true` |

With your own `DATABASE_URL` the backend starts no database: run `scripts/db_init.py`, `alembic upgrade head` and
`scripts/seed` first.

## 13. What is not finished

- Without a real model, answers are assembled from database records, and content safety is a short local word list.
- The manuals are not in these folders. The Copilot cites only what has been uploaded or ingested.
- PDF upload in the app is refused; PDFs go through the ingestion repository.
- The model does not look at photos. Replies are in English only.
- The data-retention job only writes a log line.
- The nightly regression test for new knowledge cases is not built.
- The full list of what remains is in `docs/STATUS.md`.
- After switching to Azure embeddings the knowledge base must be embedded again.
- One port for both (backend serving the built frontend) and Azure deployment are later steps.
