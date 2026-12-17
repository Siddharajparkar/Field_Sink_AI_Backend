> Written before 17 Dec 2026. Setup is now one command: see [../OFFICE_SETUP_GUIDE.md](../OFFICE_SETUP_GUIDE.md); current state: [STATUS.md](STATUS.md).

# FieldServe AI: set up the backend and ingestion on a new Windows laptop

Checked on 15 Dec 2026 against backend `main` (4d69f95) and ingestion `main` (e5c7753). All commands are PowerShell.
No Docker, database install or Azure account is needed for local work. This guide replaces the zip method in
`docs/SETUP.md`, whose branch name and test count are out of date.

## 1. Before you start

- Check that your company allows this code, Git and Python on the laptop.
- You need about 1 GB of disk and internet access to GitHub and PyPI.
- **The documents and dataset are not in Git.** Copy these two folders from your current laptop, by a method your
  company allows. They are inside the ingestion project folder today:
  - `Synthetic_Field_Service_Documents` (the manuals, SOPs and bulletins)
  - `fieldserve_synthetic_data_final` (the dataset, used by two extra tests)
- Do not copy `.venv` or `.env` files.

## 2. Install the tools (once)

```powershell
winget install --id Git.Git -e
winget install --id astral-sh.uv -e
```

Close and reopen PowerShell, then:

```powershell
uv python install 3.12
git --version
uv --version
```

Use **Python 3.12**. The local test database package (`pgserver`) does not support 3.13 or newer.
If `winget` is blocked, ask IT to install Git and uv.

## 3. Get the code

Use a short path outside OneDrive.

```powershell
mkdir C:\work; cd C:\work
git clone https://github.com/Siddharajparkar/Field_Sink_AI_Backend.git
git clone https://github.com/Siddharajparkar/Feild_Sink_AI_Ingestion-pipeline.git
git config --global user.name "Your Name"
git config --global user.email "your-work-or-github-email"
```

Sign in to GitHub in the window that opens. Then put the two data folders in
`C:\work\data\Synthetic_Field_Service_Documents` and `C:\work\data\fieldserve_synthetic_data_final`.

## 4. Backend

```powershell
cd C:\work\Field_Sink_AI_Backend
uv sync --frozen --python 3.12
uv run pytest -q
uv run ruff check .
```

Expected: **698 passed, 4 skipped** (8 to 10 minutes; some `pgserver` log lines at the end are normal) and
`All checks passed!`.

Start the API and leave the window open:

```powershell
uv run uvicorn app.main:app --reload
```

In a second window:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
$body = '{"email":"lead1@example.invalid","password":"fieldserve-dev"}'
(Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/login -ContentType application/json -Body $body).role
```

Expected: `status ok`, then `lead`. That login is made-up test data. The API pages are at
<http://127.0.0.1:8000/docs>.

### Backend settings

**Local development needs no `.env` file.** With no `DATABASE_URL`, data is kept in memory and read from the test
fixtures. To change that, copy the template: `Copy-Item .env.example .env`. Never commit `.env`.

| Variable | Needed for |
|---|---|
| `APP_PROFILE` | `dev` (default), `test` or `production` |
| `LOG_LEVEL` | Log detail, for example `INFO` |
| `DATABASE_URL` | A real PostgreSQL database |
| `DATABASE_URL_INGEST` | Publishing a resolved case to the knowledge tables |
| `JWT_SECRET`, `TICKET_WEBHOOK_SECRET` | Signing logins and the ticket webhook (required in production) |
| `CORS_ORIGINS` | Browser addresses allowed to call the API |
| `ADAPTERS__LLM`, `__EMBEDDER`, `__VECTORSTORE`, `__GUARD`, `__BLOBSTORE` and others | Switching from fake to real services |
| `AZURE_OPENAI_*` | Chat and embedding models. `AZURE_OPENAI_EMBED_DIMENSIONS` must be 1536 |
| `AZURE_CONTENT_SAFETY_*` | The safety filter |
| `AZURE_STORAGE_*` | File storage |
| `AZURE_SMOKE=1` | Runs the paid Azure tests. Leave empty |

### Shared database (lead only, once it exists)

No hosted database is recorded yet. When there is one:

1. Set `ADMIN_DATABASE_URL` and `APP_DB_PASSWORD`, `AGENT_DB_PASSWORD`, `WORKER_DB_PASSWORD`,
   `INGEST_DB_PASSWORD`, `MIGRATOR_DB_PASSWORD`. (`.env.example` still shows two old names; use these.)
2. `uv run python scripts/db_init.py`
3. With `DATABASE_URL` set to the `migrator` login: `uv run alembic upgrade head`
4. With `DATABASE_URL` set to the admin login: `uv run python scripts/setup_checkpointer.py`
5. To load demo data, follow `scripts/seed/README.md`.
6. To run background jobs: `uv run python -m app.jobs.runner`

These scripts read real environment variables (`$env:NAME = "value"`).

## 5. Ingestion

```powershell
cd C:\work\Feild_Sink_AI_Ingestion-pipeline
uv sync --frozen --python 3.12
uv run pytest -q
uv run ruff check .
```

Expected: **86 passed, 4 skipped**, and `All checks passed!`.

To include the tests that use the real documents:

```powershell
$env:CORPUS_DIR = "C:\work\data\Synthetic_Field_Service_Documents"
$env:DATASET_DIR = "C:\work\data\fieldserve_synthetic_data_final"
uv run pytest -q
```

Expected: **103 passed, 1 skipped** (the skipped one costs money).

Create the settings file and check it:

```powershell
Copy-Item .env.example .env
notepad .env          # set CORPUS_DIR=C:\work\data\Synthetic_Field_Service_Documents and EMBEDDER=fake
uv run fieldserve-ingest validate
uv run fieldserve-ingest run --dry-run
```

Expected last line: `total: 2404 chunks, about 415793 tokens; 0 documents failed`.

| Variable | Value |
|---|---|
| `CORPUS_DIR` | Folder with the documents, outside the repo |
| `EMBEDDER` | `fake` (free) or `azure` (paid) |
| `DATABASE_URL_INGEST` | The `ingest` database login. Leave empty for dry runs |
| `AZURE_OPENAI_ENDPOINT`, `_API_KEY`, `_API_VERSION` | From the team's Azure resource |
| `AZURE_OPENAI_EMBED_DEPLOYMENT` | Must be the same model as the backend's |
| `AZURE_OPENAI_EMBED_DIMENSIONS` | `1536` |
| `AZURE_OPENAI_EMBED_SEND_DIMENSIONS` | `1` only for a larger text-embedding-3 model |

**Loading into a database is not built yet** (task 545), so only `validate` and `run --dry-run` work.

## 6. If something goes wrong

| Problem | Fix |
|---|---|
| `uv` or `git` not recognised | Open a new PowerShell window |
| `no matching distribution` for `pgserver` | Run `uv sync --frozen --python 3.12` |
| Download or certificate errors | Set `$env:HTTPS_PROXY` to your company proxy; add `--native-tls` to the `uv` command |
| Tests fail on `postgres.exe` | Antivirus is blocking the test database; ask IT, or set `TEST_DATABASE_URL` to your own scratch database |
| Port 8000 is busy | Add `--port 8001` |
| `the corpus folder does not exist` | Correct `CORPUS_DIR` |

## 7. Done when

- [ ] Backend: 698 passed, 4 skipped; ruff clean; `/health` answers; lead login works
- [ ] Ingestion: 86 passed (103 with the documents); ruff clean; dry run shows 2,404 chunks
- [ ] No `.env`, document or dataset file is in `git status`
