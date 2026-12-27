# FieldServe AI: office laptop setup guide

> The short, current setup is [docs/SETUP.md](docs/SETUP.md) and Azure is [docs/CONNECTIVITY.md](docs/CONNECTIVITY.md). This guide adds the longer walk-through: tools behind a company network, pgAdmin, your own PostgreSQL, a phone, and the presentation tests.

From an empty Windows laptop to the running application, then to the presentation. All commands are for **PowerShell**.
Azure is **not** needed for this guide: the backend starts its own PostgreSQL. Azure comes later, in
`docs/CONNECTIVITY.md`.

**Checked on 18 Dec 2026:** a clean clone of the backend and frontend repositories, with nothing copied from the
development laptop, installed, started, answered `/health` with `"database": "connected"`, and all three logins
below signed in. The frontend built from a clean `npm ci`. If your laptop fails where that test passed, the cause is
the laptop (section 9 lists the usual ones), not the code.

Contents: 1 Tools · 2 What is pushed · 3 Push from the development laptop · 4 Get the code onto the office laptop ·
5 Install and start · 6 Check it works · 7 Presentation: test each workflow · 8 Data, pgAdmin, your own PostgreSQL ·
9 What breaks and how to fix it · 10 How the agents connect · 11 What is not finished

---

## 1. Tools (office laptop)

| Tool | Version | Install |
|---|---|---|
| Git | any recent | `winget install Git.Git` |
| Node.js | **22** | `winget install OpenJS.NodeJS.22` |
| uv (starts Python for you) | any recent | `winget install astral-sh.uv` |

Python is not installed by hand: uv downloads Python 3.12. **Close and reopen PowerShell** after installing, then:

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
npm config set https-proxy http://<proxy-host>:<port>
```

If winget is blocked, download the installers from the vendors' sites (git-scm.com, nodejs.org, docs.astral.sh/uv).

## 2. What is pushed, and what is not

The target repository is `https://github.com/SiddharajShirke/ticket`. It gets **one** copy of the three code folders
plus the files needed for setup:

```
ticket\
  OFFICE_SETUP_GUIDE.md            this file
  PHASE_BUILD_PLAN.md              what was built, what is left
  PHASE_PLAN.md                    the task list
  1_backend_Field_Sink_AI_Backend\       backend (API, agents, database scripts, tests)
  Field_Sink_AI_Frontend\                frontend (React)
  2_ingestion_Feild_Sink_AI_Ingestion-pipeline\   document loader
  corpus\                          the 24 PDFs and the metadata file (about 9 MB)
```

**Leave out** (they are rebuilt or private): every `.git` folder, `node_modules`, `.venv`, `dist`, `test-results`,
`__pycache__`, `.pytest_cache`, `.ruff_cache`, `.local_demo_db`, and any `.env` file. Also leave out `Field_Sink_AI_Frontend 3`
and its zip (an old copy), `3_guides_and_handoffs` (older copies of the docs), and the old root files `RUN_LOCALLY.md`, `SETUP.md`
and `BUILD_PLAN.md` (replaced by this guide).

The repositories on the development laptop keep their full commit history. The new repository starts with one commit,
so history is not carried over. If you want history on GitHub, push each of the three local repositories to its own
GitHub repository instead.

## 3. Push from the development laptop (second account)

The assistant cannot push for you. Run these yourself.

**Step 1: make a clean staging folder** (outside OneDrive):

```powershell
$src = "C:\Users\siddh\OneDrive\Pictures\Screenshots\Desktop\finalized_fieldsink"
$dst = "C:\Users\siddh\ticket-push"
Remove-Item $dst -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory $dst | Out-Null
$skipDirs = @(".git","node_modules",".venv","dist","test-results","__pycache__",".pytest_cache",".ruff_cache",".local_demo_db","build","shots")
foreach ($f in "1_backend_Field_Sink_AI_Backend","Field_Sink_AI_Frontend","2_ingestion_Feild_Sink_AI_Ingestion-pipeline","corpus") {
  robocopy "$src\$f" "$dst\$f" /E /XD $skipDirs /XF ".env" "*.pyc" /NFL /NDL /NJH /NJS | Out-Null
}
foreach ($f in "OFFICE_SETUP_GUIDE.md","PHASE_BUILD_PLAN.md","PHASE_PLAN.md") { Copy-Item "$src\$f" $dst }
```

(`robocopy` prints exit codes 0 to 7 for success; that is normal.) Check there is no secret in the staging folder:

```powershell
Get-ChildItem $dst -Recurse -Force -Include ".env",".env.local","*.pem" | Select-Object FullName    # expect nothing
```

`.env.example`, `.env.development` and `.env.mock` in the frontend hold only names and local addresses; they are meant to be pushed.

**Step 2: commit and push** (use the identity of the second account; do not use any assistant identity):

```powershell
cd $dst
git init -b main
git config user.name  "<name of the second account>"
git config user.email "<email of the second account>"
git add -A
git status --short | Select-Object -First 20      # glance at the list
git commit -m "FieldServe AI: backend, frontend, ingestion, corpus and setup guides"
git remote add origin https://github.com/SiddharajShirke/ticket.git
git push -u origin main
```

A browser window opens for the GitHub sign-in (Git Credential Manager). Sign in as the second account. If the push is
refused as too large or for a rejected file, read the message: usually one file is over 100 MB (none should be here).

## 4. Get the code onto the office laptop

### Way A (recommended): clone, or download the zip

```powershell
cd C:\work
git clone https://github.com/SiddharajShirke/ticket.git fieldserve
```

If git cannot reach GitHub, open the repository in a browser, choose **Code → Download ZIP**, and unzip it into
`C:\work\fieldserve`. Work in a folder **outside OneDrive** and without spaces in the path.

### Way B: paste file by file

Use this only if the office laptop cannot reach GitHub at all. The repository has about 760 files (backend 470, frontend
222, ingestion 69), so it is slow and easy to get wrong. Rules:

1. Create the same folder tree first (section 2), then fill it in this order, so that a failure shows early:
   backend `pyproject.toml`, `uv.lock`, `alembic.ini`, `config\`, `spec\`, `contracts\`, `app\`, `scripts\`, `prompts\`,
   `fixtures\`, `tests\`, `docs\`; then frontend `package.json`, `package-lock.json`, `vite.config.ts`, `tsconfig*.json`, `index.html`,
   `scripts\`, `contracts\`, `public\`, `src\`, `tests\`; then ingestion.
2. **Copy every file in full**, including empty `__init__.py` files (the folders do not work without them) and the lock files.
3. **Do not paste these as text**; copy them as files (USB or file share): everything in `corpus\` (PDFs), and any
   `*.png`, `*.pdf` or `*.zip`. `fixtures\seed\engineers.json` is over 5,000 lines: copy the file, do not paste it.
4. After pasting, compare: in both places run
   `(Get-ChildItem -Recurse -File | Where-Object { $_.FullName -notmatch "node_modules|\.venv|dist|__pycache__" }).Count`
   inside each repo folder. The numbers must match the counts above (plus nothing extra).

### Where each thing goes

| Item | Goes to | Notes |
|---|---|---|
| Backend code | `C:\work\fieldserve\1_backend_Field_Sink_AI_Backend` | |
| Frontend code | `C:\work\fieldserve\Field_Sink_AI_Frontend` | |
| Ingestion code | `C:\work\fieldserve\2_ingestion_Feild_Sink_AI_Ingestion-pipeline` | must sit next to the backend folder |
| Corpus (PDFs + `knowledge_base_metadata.json`) | `C:\work\fieldserve\corpus` | any folder works; section 8 says how to point at it |
| Backend secrets | `1_backend_...\.env` | you create it; never committed |
| Ingestion secrets | `2_ingestion_...\.env` | you create it; never committed |
| Frontend settings | none needed | the proxy and API address are set per command |

## 5. Install and start

**One-time install:**

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
uv sync --python 3.12

cd ..\Field_Sink_AI_Frontend
npm ci
```

**Terminal 1, backend:**

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
$env:SEED_DEMO_PASSWORD = "choose-a-password"     # the staff password; if you skip this a random one is printed
uv run python -m app
```

Wait for `DATABASE IS READY` and the list of logins. The first start loads the data set and takes about a minute. It then
starts the job worker (Triage, timers, settlement, ingestion) in the same program.

**Terminal 2, frontend:**

```powershell
cd C:\work\fieldserve\Field_Sink_AI_Frontend
npm run dev
```

Open <http://localhost:5173>. API documentation: <http://localhost:8000/docs>. Stop each with `Ctrl+C`.

What the one backend command does: starts PostgreSQL (kept in `%USERPROFILE%\.fieldserve`), creates the database logins,
applies the migrations, loads the data set on the first start, adds the fault records to the knowledge base, opens the
connection pool and starts the worker. Running it again duplicates and wipes nothing.

How the three parts connect: the browser opens the frontend (port 5173). The frontend sends every call to the backend
on port 8000 (`VITE_API_URL=http://localhost:8000` in `.env.development`). The backend talks to PostgreSQL. Nothing
else is needed.

## 6. Check it works (5 minutes)

1. In a browser open `http://localhost:8000/health`. Expect `{"status":"ok","database":"connected"}`.
2. Open `http://localhost:5173`. You see the home page. Press **Login**.
3. Sign in with each account (use a normal and a private window to have two at once):

| Role | Email | Password or phone number |
|---|---|---|
| Customer | `sunil.naidu.westerngateway@example.invalid` | `91-90000-74989` (no password; the registered phone) |
| Lead | `rohan.deshpande.fieldserve-demo@example.invalid` | the staff password |
| Engineer | `sneha.kulkarni.fieldserve-demo@example.invalid` | the staff password |

Each account opens its own dashboard. A wrong role can never open another role's screens. Other engineers use the
same staff password: `imran.shaikh.`, `aditya.patil.`, `kavya.nair.` + `fieldserve-demo@example.invalid`.

**All admin work is done by the lead** (decision D-111): Team & users, Certifications, Customer contacts, Settings,
Tool gateway, Knowledge base and Analytics are in the lead's menu. There is no separate admin login.

4. Automated checks (optional, they take time):

```powershell
cd C:\work\fieldserve\1_backend_Field_Sink_AI_Backend
uv run pytest -q                    # about 8 minutes, expect everything to pass
cd ..\Field_Sink_AI_Frontend
npm run check                       # lint, types, tests, build
```

## 7. Presentation: test each workflow

Keep the backend and frontend running. Use two windows: one for the customer, one for the lead (and a third for the
engineer when needed). **Tell the story in this order.** After each step it says what you should see. If something
differs, section 9.

Before you start, say in one sentence: *"Customer reports a fault in chat, the agents triage it and offer it to an
engineer, the engineer is guided by Copilot, the customer signs off, and the system learns from the job."*

| # | Show | Do this | You should see |
|---|---|---|---|
| 1 | **Customer chat → ticket** | Customer: type `64DV-0825 is not working, it shows error E202`. Answer the follow-up questions (type `skip` to skip one). When the summary appears, reply `yes`. | "Done. Your ticket is …". The ticket appears under **My tickets**. |
| 2 | **A vague message** | Customer, new chat: `hi`, then `having issue`. | The bot asks "What is the problem …?" and moves on once you describe a fault. |
| 3 | **Triage (agent 2)** | Lead: **Ticket board** → the new ticket. Wait a few seconds. | Fault code, priority, estimate and history appear without reloading. The ticket moves to Offered. |
| 4 | **Costly ticket is held** | Lead: **Approvals** (the sample data has some). Open one. | Estimated cost, reason and a timer. Approve, Hold or Reject. |
| 5 | **Safety words go to the lead** | Customer: report a fault with the words `smoke` and `burning smell`. | A safety note in the chat. The ticket goes to the lead (**Escalations & audit**), not to an engineer. |
| 6 | **Engineer and Copilot (agent 3)** | Engineer: open **My jobs** → **Accept job** → open it → **Ask Copilot**: `Which parts do I need and are they in stock?` | An answer that names fault E202, with sources (numbered). |
| 7 | **Restricted document is withheld** | Ask Copilot the same question as a certified and a non-certified engineer (Lead: Team & users → Certifications shows who is certified). | The restricted service-bulletin text appears only for the certified engineer. |
| 8 | **Visit, proof and finish** | Engineer: **Start visit** → **Finish job** → write notes → check the log → **Check code** (type the machine's serial) → add an **after photo** → finish. Try finishing without the photo first. | Without the photo or the code check, finishing is refused. After both, the job goes to review. |
| 9 | **Bad photo is flagged** | Add a blurry or a reused photo. | The lead's **Escalations & audit** shows a "Proof" line; the customer does not see it. |
| 10 | **Customer signs off** | Customer: **My tickets** → the ticket → rate 5 stars → **Submit review and close ticket**. | A drawn checkmark, "Ticket closed". The lead's overview updates by itself. |
| 11 | **Fix did not work** | On another ticket: **Fix didn't work**. | The ticket reopens; the lead sees it in Escalations. |
| 12 | **The system learns (agent 4)** | Lead: **Knowledge** → **Learned fixes** and the approval list. | The closed job appears as a learned case; the lead approves it before it reaches the knowledge base. |
| 13 | **Numbers** | Lead: **Analytics** and the weekly report on the overview. | Counted in the database: chats, drop-offs, ratings, fast-path hits, repeat faults, flagged photos. |
| 14 | **Lead does all admin** | Lead: **Team & users** (add a user, change a certification), **Customer contacts**, **Settings**. | Each change is saved and shows in the audit list; **Escalations & audit** can undo some of them. |
| 15 | **Looks** | Press the moon icon (dark mode). Narrow the browser to phone width. | Dark theme everywhere; the pages stay within the screen; tables become cards. |

Also try: a problem with **no** error code (the lead opens the ticket and uses **Send to an engineer**), and
**Knowledge** → upload a `.md`, `.txt` or `.html` file (it appears in the list after processing).

An offer expires after 30 minutes. Dashboards refresh every 15 seconds, on a new notification and when the window gets focus.

**What the fake AI can and cannot do (say this before questions):** without a real model, answers are assembled from
database records and rules. It cannot understand loose wording or read photos. Phase 4 connects the real services.

## 8. Data, pgAdmin, your own PostgreSQL, your own documents

| You want to | Do this |
|---|---|
| Keep your data | nothing: it is kept between starts |
| Add new data-set rows | `uv run python -m app --reseed` |
| Use a second, empty database | `$env:FIELDSERVE_DB_DIR = "$HOME\.fieldserve\test_db"` before starting |
| Start from nothing | stop the backend, then delete `%USERPROFILE%\.fieldserve` (**all data is lost**) |

### Seeing the data in pgAdmin

Keep the backend running. In pgAdmin: right-click **Servers → Register → Server**.

| Field | Built-in database (no `.env`) | Your own PostgreSQL |
|---|---|---|
| Host | `127.0.0.1` | `localhost` |
| Port | line 4 of `%USERPROFILE%\.fieldserve\full_db\postmaster.pid` (it changes at every start) | usually `5432` |
| Maintenance database | `postgres` | `fieldserve` |
| Username | `postgres` | the admin user |
| Password | leave empty | that user's password |

Tables: `svc` (customers, equipment, tickets, work orders, engineers), `app` (logins, chats, agent runs, learning), `kb`
(documents, passages). Sign in as the admin user: the `app` login sees only the rows that row-level security allows.

### Using your own PostgreSQL instead of the built-in one

Needs PostgreSQL 16 or later **with pgvector**. Create `1_backend_...\.env` (never commit it):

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

Run `uv run python -m app`. It creates the database and the five logins if missing, applies the migrations and loads the
data. A password containing `@`, `:` or `/` must be percent-encoded in the address. **Use this when the built-in
database cannot start on the laptop** (section 9).

### Loading your own documents (the corpus)

Put the PDFs and `knowledge_base_metadata.json` in a folder, for example `C:\work\fieldserve\corpus`, then add to the
backend `.env`:

```
CORPUS_DIR=C:\work\fieldserve\corpus
```

Keep the ingestion folder next to the backend folder. At each start new and changed documents are loaded. A
`product_id` in the metadata must equal a product model id, or Triage will not use that document for the machine.

### Opening it from a phone on the same network

In the frontend folder create `.env.development.local` with the single line `VITE_API_URL=`, then:

```powershell
$env:VITE_DEV_PROXY_TARGET = "http://localhost:8000"
npm run dev -- --host
```

While `APP_PROFILE` is not `production`, anyone who can open that address can call `dev-login` and get a lead session
without a password. Use it only on a private network and stop it afterwards. Delete the file to go back.

## 9. What breaks and how to fix it

First, try the same steps on the development laptop's clean clone result above: it passed, so a failure on another
laptop is almost always one of these.

| What you see | Cause | Fix |
|---|---|---|
| `winget` or `uv` not recognised | PowerShell opened before the install | close and reopen PowerShell |
| `The local database needs Python 3.11 or 3.12` | wrong Python | `uv sync --python 3.12` |
| `uv sync` stops with a certificate or timeout error | company proxy or TLS inspection | set `HTTPS_PROXY` and `UV_NATIVE_TLS=true` (section 1) |
| `npm ci` fails with `EBADENGINE` or errors | Node is not 22 | `node -v`; install Node 22 |
| The built-in database does not start, or antivirus quarantines a file (`pgserver`, `postgres.exe`) | security software blocks the bundled PostgreSQL | ask IT to allow `%USERPROFILE%\.fieldserve` and the uv cache, **or** use your own PostgreSQL (section 8) |
| Errors about files in use, long paths or locked files | the folder is inside OneDrive or has a very long path | move the code to `C:\work\fieldserve` |
| The database does not start after a power cut | unfinished shutdown | start again; it repairs itself first and can take minutes |
| Port 8000 in use | another program | `$env:PORT = "8001"` and in the frontend folder `$env:VITE_API_URL = "http://localhost:8001"` |
| Frontend opens on 5174, sign-in fails | an old Vite window holds 5173 | close it; the backend allows port 5173 |
| Sign-in says wrong password | the staff password is not the one you think | the backend prints it at start. Set `$env:SEED_DEMO_PASSWORD = "new-one"` and restart: the built-in database applies it to every staff account at each start. With your own PostgreSQL an already-set password is left alone |
| Sign-in locked | too many wrong tries | wait 15 minutes |
| `/health` says `"database": "unreachable"` | the backend cannot reach PostgreSQL | stop it and start again with `uv run python -m app` from the backend folder; with your own PostgreSQL check `ADMIN_DATABASE_URL` and that the server runs |
| A new ticket never gets an engineer | Triage could not decide | Lead opens it → **Send to an engineer** |
| Chat repeats the same question | nothing in the message names a fault (fake AI) | describe the fault: `not cooling`, an error code, a noise |
| Browser shows a blank page | an old build or cache | `Ctrl+F5`; check `http://localhost:8000/health` |

If it still fails, copy the **last 30 lines** of the backend window and the exact command you ran; that is enough to
find the cause.

## 10. How the agents connect

They do not call each other. Each writes to the database and the next one reads it.

```
Customer chat
   │  Intake graph: asks the questions, shows a summary, waits for "yes"
   │  writes  svc.tickets   through the Tool Gateway;  queues  job triage_ticket
   ▼
Triage graph (background worker)
   │  reads the ticket, the machine's fault codes, past repairs and the knowledge base
   │  writes  fault, priority, estimate, work order
   │     ├─ safety or legal words                → Lead: Escalations
   │     ├─ under the cost limit                 → offer to the best engineer
   │     ├─ at or over the limit                 → Lead: Approvals → offer after approval
   │     └─ cannot decide                        → Lead: "Send to an engineer"
   ▼
Engineer accepts the offer
   ▼
Copilot graph: the same job, the customer's words, fault, parts, stock, past repairs and the passages the engineer may read
   ▼
Engineer: visit, notes, visit log (Finish-and-Settle graph), proof (after photo, machine code), finish
   ▼
Customer: rate and close → job settle_work_order: stock, parts, repair history, learning
                           → candidate case → automatic checks → the lead approves → searchable next time
          "Fix didn't work" → job reflect_failure, the ticket goes back
```

## 11. What is not finished

- Without a real model, answers come from database records and rules. Safety checks are word lists.
- The model does not read photos until Phase 4 (Azure AI Vision). Replies are in English only.
- PDF upload in the app is refused; PDFs go through the ingestion folder (`CORPUS_DIR`).
- The real Azure services were run from a laptop on 28 Dec 2026 (see `docs/TESTING.md`); a real phone and passkeys on real devices were not.
- The 20 test tickets and 20 questions written by real engineers (task 667) are not here yet; people must write them.
- The current list is in `docs/STATUS.md`.
