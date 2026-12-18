> Written before 17 Dec 2026. Setup is now one command: see [../OFFICE_SETUP_GUIDE.md](../OFFICE_SETUP_GUIDE.md); current state: [STATUS.md](STATUS.md).

# SETUP: from zero to a running, tested backend (and how to move it by zip)

**Who this is for:** anyone setting up the FieldServe backend on a Windows laptop, and M1 moving this codebase to the office laptop by zip.
**Time:** about 20 minutes (most of it is downloading packages). **You do not need:** Docker, a database install, an Azure account, or admin rights.
Commands are for **Windows PowerShell**. Every step ends with **"You should see"**: if you do not see it, stop and use section 10.

**Contents**
1. What you are setting up
2. Requirements (check these first)
3. Install the tools (once per laptop)
4. Make the zip (the whole project, or only the changed files)
5. Put the code on the office laptop (full copy, or only the changed files)
6. First run: install, test, start
7. Try it: log in and call the API
8. What each part does, so it is not magic
9. Optional: the frontend, your own database, an offline install
10. When something goes wrong
11. Final checklist

---

## 1. What you are setting up
- **The backend:** one Python app (FastAPI). It serves the API, and can also serve the built frontend. A worker process runs background jobs from the same code.
- **The tests:** 417 tests. They start **their own throwaway PostgreSQL 16 with pgvector** from a Python package (`pgserver`), so the database layer, row-level security and vector search are tested on your laptop. Nothing is installed system-wide and nothing is left behind.
- **No cloud is needed to develop.** Without `DATABASE_URL` the app keeps its config and audit log in memory and answers from the shared fixtures. The shared Azure database, Foundry and Blob are used later, by M1 and M5 (section 9).

This codebase is the branch `feature/m1-backend-rag`, built on GitHub's `feature/FSA-720-pgvector` (commit `3b18a5f`) **plus M1's later work** (retrieval and the tasks after it).

## 2. Requirements (check these first)
| Need | Value | Check |
|---|---|---|
| Windows | 10 or 11 | |
| **Python** | **3.11 or 3.12 only.** Not 3.13, not 3.14 | `python --version` |
| uv (installs the packages) | 0.12.3 or newer | `uv --version` |
| Internet to PyPI | about 300 MB of packages, once | section 9 if the office blocks it |
| Disk | about 1 GB | |
| Git | only to push or pull (not to run) | `git --version` |

**Why not Python 3.13 or 3.14?** The test database package (`pgserver`) is published only for Python 3.11 and 3.12. On a newer Python the install fails with "no matching distribution". The project now refuses newer Pythons with a clear message (`requires-python = ">=3.11,<3.13"`).
If your laptop has several Pythons, the one that counts is the one `uv` picks (section 6, step 1).

## 3. Install the tools (once per laptop)
**3.1 Python 3.12** (skip if `python --version` already shows 3.11.x or 3.12.x).
Download "Windows installer (64-bit)" for 3.12 from https://www.python.org/downloads/ . On the first screen **tick "Add python.exe to PATH"**, then Install. Close PowerShell and open a new one.
You should see: `python --version` prints `Python 3.12.x`.

**3.2 uv.**
```
pip install uv==0.12.3
```
You should see: `uv --version` prints `uv 0.12.3`. If PowerShell says "uv is not recognised", close it and open a new window, or run `python -m uv --version`.

**3.3 Behind a company proxy?** Set these in PowerShell before installing (your IT team gives the address):
```
$env:HTTPS_PROXY="http://<proxy host>:<port>"
```
If you get a certificate error, add `--native-tls` to the `uv` commands in section 6.

## 4. Make the zip (on the laptop that has the latest code)
Do this on the laptop where the code is now, here `C:\Users\siddh\Field_Sink_AI_Backend`.

**What goes in the zip:** everything **except** the downloaded packages (`.venv`), caches, and any `.env` file with secrets.
**What does not go in:** `.git`. The office laptop already has its own git history; copying ours over it would break it. (Take `.git` only if the office laptop has no clone at all, section 5.1.)

```
robocopy C:\Users\siddh\Field_Sink_AI_Backend C:\Temp\fieldserve-zip /E /XD .venv .git __pycache__ .pytest_cache .ruff_cache /XF .env
Compress-Archive -Path C:\Temp\fieldserve-zip\* -DestinationPath $HOME\Desktop\fieldserve-backend.zip
```
You should see: `robocopy` lists a summary (an exit code of 1 means "files copied", which is fine) and `fieldserve-backend.zip` appears on the Desktop, about **0.5 MB**.
Check it contains `uv.lock`, `pyproject.toml`, `README.md` and the folders `app`, `contracts`, `docs`, `tests`. **`uv.lock` is important:** it pins every package version, so the office laptop gets exactly the same versions.

Before you zip, run the tests once (section 6, step 2) so you know the zip is a good one. Never put secrets, real phone numbers or customer data in the zip (rule: nothing secret in the repo).

### 4.2 The small way: a zip of only the files that changed (recommended)
Use this when the office laptop already has a clone of this repo. Git knows exactly what differs from the **base commit** (the last commit that is also on GitHub and on the office laptop), so you copy **only those files** and nothing else.

**The base commit today:** `3b18a5f` (GitHub branch `feature/FSA-720-pgvector`). Write it down; change it in the script below if you later move to a newer base (for example after a pull request is merged).

Run on the laptop that has the latest code (PowerShell; the folder paths are examples):
```
$root = "C:\Users\siddh\Field_Sink_AI_Backend"
$base = "3b18a5f"
$out = "C:\Temp\fieldserve-changes"
Remove-Item $out -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $out | Out-Null
$changed = @(git -C $root diff --name-only --diff-filter=ACMRT $base) + @(git -C $root ls-files --others --exclude-standard)
foreach ($f in $changed) { $src = Join-Path $root $f; if (Test-Path $src -PathType Leaf) { $dest = Join-Path $out $f; New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null; Copy-Item $src $dest } }
git -C $root diff --name-only --diff-filter=D $base | Set-Content (Join-Path $out "DELETED-FILES.txt")
"files to copy: " + @(Get-ChildItem $out -Recurse -File | Where-Object { $_.Name -ne "DELETED-FILES.txt" }).Count
"files to delete: " + @(Get-Content (Join-Path $out "DELETED-FILES.txt")).Count
Compress-Archive -Path "$out\*" -DestinationPath "$HOME\Desktop\fieldserve-changes.zip" -Force
```
What the lines do: the first block lists every file that is **new or different from the base** (committed or not; git skips `.venv`, caches and `.env` by itself because they are ignored), copies them, writes the files that were **deleted** into `DELETED-FILES.txt`, prints the two counts, and zips everything.
You should see: two numbers (write them down) and `fieldserve-changes.zip` on the Desktop, well under 1 MB.
Never copy `.git`, `.venv` or `.env`. Never put Azure keys or other secrets in the zip.

**If you change more files before you move the zip, run these lines again.** The list always reflects the current state.

## 5. Put the code on the office laptop
### 5.1 The office laptop has no copy yet
1. Make a folder with a **short path and no spaces**, for example `C:\work`. Avoid OneDrive and Desktop (sync and long-path problems).
2. Extract the zip into `C:\work\fieldserve-backend`.
3. Go to section 6.
(If you also want git history: run `git clone <address of fieldserve-backend> C:\work\fieldserve-backend` first, then do 5.2 on top of it.)

### 5.2 The office laptop already has a clone and you want to replace its files
A plain "copy and replace" is **not enough**: this version **deletes** some files (the one-time-code code, an old contract file). Files that were deleted here would stay behind on the office laptop and break the tests. Use a mirror copy, and look before you leap.

1. **Close** VS Code and any running `uvicorn`.
2. In the office clone, make the same branch current, so the differences are only ours:
   ```
   cd C:\work\fieldserve-backend
   git fetch --all
   git checkout feature/FSA-720-pgvector
   git pull
   ```
3. **Back up** what is there (cheap insurance):
   ```
   Copy-Item C:\work\fieldserve-backend C:\work\fieldserve-backend-backup -Recurse
   ```
4. Extract the zip to a temporary folder: `Expand-Archive $HOME\Desktop\fieldserve-backend.zip C:\Temp\fieldserve-new`
5. **Preview** the mirror (nothing changes yet; `/L` means "list only"):
   ```
   robocopy C:\Temp\fieldserve-new C:\work\fieldserve-backend /MIR /L /XD .git .venv .pytest_cache .ruff_cache /XF .env
   ```
   Read the list. Lines marked **"*EXTRA File"** are files that exist only on the office laptop and will be **deleted**. Only deletions of files that were removed here are expected; the section 4.2 zip lists them in `DELETED-FILES.txt`. If you see something else that matters (your own work), stop and keep a copy of it.
6. Run the real copy (same command, without `/L`):
   ```
   robocopy C:\Temp\fieldserve-new C:\work\fieldserve-backend /MIR /XD .git .venv .pytest_cache .ruff_cache /XF .env
   ```
   `.git` (your history), `.venv` (installed packages) and `.env` (your secrets) are never touched.
7. Look at what changed in git:
   ```
   git status
   ```
   You should see modified, new and deleted files, **no** errors. Messages like "LF will be replaced by CRLF" are harmless.
8. **Do not commit yet.** Run the tests first (section 6). Then commit in the order the team rules require (below).

**Commit order (plan rule: the contract merges before the code).** Make three separate pull requests, in this order:
```
# 1) contract only
git add contracts spec config/registry.yaml team/CONTRACT_LOG.md
git commit -m "FSA-720: contract 2.0.0 (login, review, kb uploads, kb_chunks.md, calculator, jobs)"
# 2) database
git add app/db scripts/db_init.py docs/RLS.md
git commit -m "FSA-720: pgvector, review columns, five roles, row-level security"
# 3) code, tests, docs
git add -A
git commit -m "FSA-720: align Phase 0 with plan 2.0"
```
Then push each as its own branch and open the pull requests (`docs/plan/dev.md` section 4). The contract pull request needs the consumers' approval first.

### 5.3 Apply the changed-files zip (the small way, step 4.2)
**Condition:** the office clone must start from the same base commit (`3b18a5f`). Do this first, or the copied files will mix with different code:
```
cd C:\work\fieldserve-backend
git status --short
git fetch --all
git checkout -b feature/m1-backend-rag origin/feature/FSA-720-pgvector
git log --oneline -1
git status --short
```
You should see: the first `git status` prints **nothing** (a clean tree; if not, stop and ask), and after the checkout the last commit starts with `3b18a5f`. Use your own branch name if you prefer. If the commit is different, do not use this method: use the full mirror copy in 5.2.

Then apply the zip:
```
Expand-Archive $HOME\Desktop\fieldserve-changes.zip C:\Temp\fieldserve-changes -Force
Copy-Item C:\Temp\fieldserve-changes\* C:\work\fieldserve-backend -Recurse -Force -Exclude DELETED-FILES.txt
foreach ($f in (Get-Content C:\Temp\fieldserve-changes\DELETED-FILES.txt)) { if ($f) { Remove-Item (Join-Path C:\work\fieldserve-backend $f) -Force -ErrorAction SilentlyContinue } }
git status --short | Measure-Object
```
What it does: unpack, copy the changed files over the clone (`.git`, `.venv` and `.env` are not in the zip, so they are untouched), delete the files that were deleted on the first laptop, and count the changes.
You should see: the count equals **files to copy + files to delete** from step 4.2 (a few can differ if a file is identical to the base after line-ending changes; if the gap is large, stop and check). Then go to section 6 (`uv sync --frozen`, then the tests: the number must match what the first laptop printed).

Then put it on GitHub:
```
git add -A
git commit -m "M1: backend retrieval work (copied from home laptop)"
git push -u origin feature/m1-backend-rag
```
You should see: the branch on GitHub. Open a pull request from it into `main` (it needs one review). If `git push` says the branch exists already, stop and ask.

## 6. First run: install, test, start
Open PowerShell in the project folder: `cd C:\work\fieldserve-backend`.

**Step 1. Install the packages** (about 2 minutes the first time).
```
uv sync --frozen
```
`--frozen` means "exactly the versions in `uv.lock`, change nothing".
You should see: a list of installed packages and no red error. A folder `.venv` appears.
If `uv` picks the wrong Python, tell it: `uv sync --frozen --python 3.12` (or `3.11`).

**Step 2. Run the tests** (about 1 to 2 minutes; the first run starts the throwaway database).
```
uv run pytest -q
```
You should see: **`417 passed`**. A few log lines about `pgserver` at the end are normal.

**Step 3. Style check** (CI runs this too).
```
uv run ruff check .
```
You should see: `All checks passed!`

**Step 4. Start the API** and leave this window open.
```
uv run uvicorn app.main:app --reload
```
You should see: `Uvicorn running on http://127.0.0.1:8000`.

**Step 5. Check it is alive.** In a browser open http://127.0.0.1:8000/health: `{"status":"ok"}`. Open http://127.0.0.1:8000/docs for the list of all 59 endpoints.

## 7. Try it: log in and call the API
Open a **second** PowerShell window (the first keeps the server running).

**A customer logs in** with the registered phone number **and** email together (no password, no code):
```
$c = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType application/json -Body '{"email":"placeholder1@example.invalid","phone":"PLACEHOLDER-PHONE-1"}'
$c.role
```
You should see: `customer`.

**Staff log in** with email and password (the dev password `fieldserve-dev` exists only in the test data):
```
$s = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType application/json -Body '{"email":"lead1@example.invalid","password":"fieldserve-dev"}'
$s.role
```
You should see: `lead`.

**Call an endpoint with the token:**
```
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/v1/customer/tickets -Headers @{Authorization="Bearer $($c.access_token)"}
```
You should see: the tickets of customer account `c-1`.

**The customer review** (stars, text, "is it fixed?"; "no" reopens the work order):
```
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/jobs/wo-1/review -Headers @{Authorization="Bearer $($c.access_token)"} -ContentType application/json -Body '{"stars":4,"text":"Works","fixed":true}'
```
You should see: the work order with `status: closed`.

**Things that must fail** (this proves the rules work): email alone gives `401`; the customer's details with `"role":"lead"` give `401`; calling `/lead/board` with the customer's token gives `403`.

**Quick shortcut for developers:** `POST /api/v1/auth/dev-login` with `{"role":"engineer"}` returns a token for any role. It exists only in dev and test; production does not mount it.

Stop the server with Ctrl+C.

## 8. What each part does, so it is not magic
| Folder or file | What it is |
|---|---|
| `app/main.py`, `app/core/` | The app and its plumbing: settings, logs, errors, tokens, passwords, config service, serving the frontend. **Foundation: only M1 edits** |
| `app/providers/` | The 7 ports (LLM, Embedder, VectorStore, Guard, BlobStore, Notifier, ServiceSystem). Each has a Fake for dev and a real adapter where built |
| `app/db/` | Database helpers and the migrations (`0001` to `0006`), including row-level security (`rls.py`) |
| `app/modules/<name>/` | One folder per feature, each with its own README. This is where each person works |
| `contracts/`, `spec/`, `config/`, `fixtures/` | The written agreements (API, tables, tools, states, config values) and the shared test data |
| `scripts/db_init.py` | Creates the schemas and five database logins on the **shared** database (M1, once) |
| `tests/` | `unit`, `integration`, `contract`, `graphs`, `drills` |
| `docs/` | `SETUP.md` (this file), `RLS.md`, `FOUNDATION.md`, and `docs/plan/` (the plan, the five guides, `dev.md`, `PHASE0_EXPLAINED.md`) |
| `team/` | `SSOT.md`, `CHANGELOG.md`, `CONTRACT_LOG.md`, `DECISIONS.md` |

**The throwaway database:** the tests call `pgserver`, which starts a real PostgreSQL 16 (with the `vector` extension) from the Python package, in a temporary folder under your user profile, and stops it when the tests end. That is why no installer and no admin rights are needed.

**Read next:** `README.md` (the short version), `docs/plan/dev.md` (which phase you are in, what to do), your own guide `docs/plan/GUIDE_Mx_<name>.md`, and `docs/plan/PHASE0_EXPLAINED.md` (why it is built this way).

## 9. Optional
### 9.1 The frontend (M4, or M1 for a joined run)
1. Install Node 22 LTS (https://nodejs.org), check `node --version`.
2. Copy the contract files from the backend into the frontend's `contracts\` folder (the exact commands are in `README.md` section 5).
3. In the frontend folder: `npm ci`, then `npm run dev`. It opens at http://localhost:5173 and can call the backend at http://127.0.0.1:8000 (cookies and CORS are already set for that address).
4. To let the backend serve the built app (one server, how it will run for real): `npm run build`, then
   `$env:FRONTEND_DIST="C:\work\fieldserve-frontend\dist"; uv run uvicorn app.main:app` and open http://127.0.0.1:8000/.

### 9.2 Use your own PostgreSQL for the tests instead of `pgserver`
Use this only if antivirus or policy blocks `pgserver` (section 10). You need a server where your login can `CREATE DATABASE` and `CREATE EXTENSION vector`. Then:
```
$env:TEST_DATABASE_URL="postgresql://<user>:<password>@<host>:5432/postgres"
uv run pytest -q
```
Each test creates and drops its own scratch database; it never touches other databases. **Never point this at the shared Azure database.** Do not save the password in any file.

### 9.3 The office network blocks PyPI (offline install)
On a laptop that **has** internet, with the **same Python version and Windows**:
```
uv export --frozen --all-groups --no-hashes --no-emit-project -o requirements.txt
pip download -r requirements.txt -d wheelhouse
```
Copy `requirements.txt` and the `wheelhouse` folder (about 300 MB) to the office laptop next to the project. There:
```
python -m venv .venv
.venv\Scripts\python -m pip install --no-index --find-links wheelhouse -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m uvicorn app.main:app --reload
```
(Use `.venv\Scripts\python -m ...` instead of `uv run ...`.) Or ask IT for a PyPI mirror and set `$env:UV_INDEX_URL="<mirror address>"`.

### 9.4 Later, with the shared Azure PostgreSQL (M1, once it exists)
Never run these against a shared database unless M1 says so. All values come from environment variables; none is stored in a file. Names are in `.env.example`.
1. `uv run python scripts/db_init.py` creates the schemas, the `vector` extension and five logins (`app`, `agent`, `worker`, `ingest`, `migrator`). Needs `ADMIN_DATABASE_URL` and one `<ROLE>_DB_PASSWORD` for each login.
2. `uv run alembic upgrade head` (as the `migrator` login, `DATABASE_URL`) creates the tables, pgvector and row-level security.
3. `uv run python scripts/setup_checkpointer.py` creates the LangGraph tables.
4. `uv run python -m app.jobs.runner` starts the worker.
5. For production: `APP_PROFILE=production`, a real adapter for every port, and `JWT_SECRET`. The app refuses to start otherwise.

## 10. When something goes wrong
| Problem | Fix |
|---|---|
| `uv` is not recognised | Open a new PowerShell. Still no: `python -m uv --version` and use `python -m uv` in place of `uv` |
| `uv sync` says the Python version is wrong, or "no matching distribution found for pgserver" | You are on Python 3.13 or 3.14. Install 3.12 (section 3.1) and run `uv sync --frozen --python 3.12` |
| `pip` or `uv` cannot download (timeout, SSL, 407) | Proxy: section 3.3. Blocked: section 9.3 |
| Tests hang or fail at the start with `pgserver` or `postgres.exe` errors | Antivirus is blocking the throwaway database. Ask IT to allow `postgres.exe` under your user profile's Temp folder, or use section 9.2 |
| `Multiple heads are present` | A stray migration file is left over. Redo the mirror copy in 5.2 (it deletes extra files) |
| A test fails mentioning `otp` or `index_schema` | Old files remain from before the mirror copy. Redo 5.2 step 5 and 6 |
| Port 8000 is busy | `uv run uvicorn app.main:app --reload --port 8001` and use that port in the URLs |
| `curl` does not work in PowerShell | Use `Invoke-RestMethod` as in section 7 |
| Login says `401` | Customers need phone **and** email together; staff need email and password; the `role` must match the account. Use the users in section 7 |
| `403` on a call | Your role is not allowed for that endpoint (the contract file lists the roles) |
| `ruff` says something | Run `uv run ruff check . --fix`, then run the tests again |
| "LF will be replaced by CRLF" | Harmless line-ending notice from git on Windows |
| Path too long, or odd errors | Move the project to a short path like `C:\work\fieldserve-backend` |
| Anything else | Post `BLOCKED` in the channel with the command and the last lines of red text |

## 11. Final checklist
- [ ] `python --version` is 3.11 or 3.12, `uv --version` works
- [ ] The zip has `uv.lock` and no `.venv`, `.git`, `.env`
- [ ] On the office laptop, the mirror copy preview (5.2 step 5) showed only expected deletions
- [ ] `uv sync --frozen` finished without errors
- [ ] `uv run pytest -q` shows **417 passed**
- [ ] `uv run ruff check .` shows `All checks passed!`
- [ ] http://127.0.0.1:8000/health shows `{"status":"ok"}`
- [ ] Customer login (phone and email) and staff login (email and password) work; email alone gives `401`
- [ ] You did not commit secrets, a `.env` file, or real phone numbers or emails
