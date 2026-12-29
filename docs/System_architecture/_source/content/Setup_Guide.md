# Setup Guide: A New Office Laptop (Windows 11, after cloning)

## How to read this guide
- Every command is for **Windows PowerShell** on Windows 11. Copy one block at a time.
- "**Tested on the development laptop**" means the command, or the same step, was run on the developer's machine for this project. "**Not tested**" means it was never run on a fresh office laptop and may need small changes.
- No secret is written here. A name in `<angle brackets>` or `<value>` is a placeholder you must fill from your own source. Never commit a `.env` file.
- Start after you have cloned the three repositories. If you do not have them yet, ask the project owner for the clone addresses (not covered here).

## 1. Software to install
| Tool | Version from the repositories | Check command | Install (Not tested on a new laptop) |
|---|---|---|---|
| Git | any recent | `git --version` | `winget install Git.Git` |
| Node.js | **22.x only** (frontend `engines`: `>=22 <23`) | `node -v` | `winget install OpenJS.NodeJS.22` |
| uv (Python launcher and package tool) | current | `uv --version` | `winget install astral-sh.uv` |
| Python | **3.12** for the backend (`.python-version`), 3.11 for the ingestion repo (`.python-version`) | not needed by hand | `uv` downloads them itself. Do not install Python by hand |
| Azure CLI | only for real Azure steps | `az --version` | `winget install Microsoft.AzureCLI` |
No Docker and no separate PostgreSQL are needed: the backend starts its own local PostgreSQL with pgvector (package `pgserver`, Python below 3.13). Close and reopen PowerShell after installing, then run the check commands.
Main backend packages (exact pins in `pyproject.toml`): FastAPI 0.165.0, SQLAlchemy 2.1.9, Alembic 1.20.1, LangGraph 1.2.24, mcp 2.3.0, openai 3.60.0, Pillow 13.0.0. Frontend: React 19.3.1, Vite 8.4.0, TypeScript 5.9.3, vitest 5.1.2, Playwright 1.65.1.

## 2. Office proxy and permission problems (do this first if downloads fail)
```powershell
$env:HTTPS_PROXY = "http://<proxy-host>:<port>"
$env:UV_NATIVE_TLS = "true"          # use the Windows certificate store (fixes TLS inspection errors)
npm config set proxy http://<proxy-host>:<port>
npm config set https-proxy http://<proxy-host>:<port>
```
(from `OFFICE_SETUP_GUIDE.md`; **Not tested** on your network). If `winget` is blocked, download the installers from git-scm.com, nodejs.org and docs.astral.sh/uv. If PowerShell refuses to run a script, run PowerShell as yourself (not admin) and use `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (**Not tested**). If `az login` cannot open a browser use `az login --use-device-code`.

## 3. Folder structure
Keep the three repositories and the corpus **side by side in one parent folder**, in a short path **outside OneDrive** (OneDrive can lock files and a long path breaks installs):
```
C:\work\fieldserve\
  Field_Sink_AI_Backend\                          backend (API, agents, database scripts)
  Field_Sink_AI_Frontend\                         frontend (React screens)
  2_ingestion_Feild_Sink_AI_Ingestion-pipeline\   document loader (must sit next to the backend)
  corpus\                                         the PDFs and knowledge_base_metadata.json
```
The backend finds the ingestion repository by looking in its parent folder for a folder that holds `ingest\pipeline.py` (or the environment variable `INGESTION_DIR`). It finds `corpus` the same way (a `corpus` folder beside the repositories that holds `knowledge_base_metadata.json`, or `CORPUS_DIR`).

## 4. Where the corpus files go
Put these in `corpus\` (directly inside, no sub-folders):
1. The PDFs, named exactly as the manifest says. In the repository the 24 files are named `<Maker>_<Product>_<Type>.pdf` where Type is `Service_Manual`, `SOP` or `Service_Bulletin`, for example `Philips_IntelliVue_MX750_SOP.pdf` and `Smiths_Detection_HI-SCAN_6040-2is_HR_Service_Manual.pdf`.
2. `knowledge_base_metadata.json`: a JSON file with a `documents` list. Each entry needs `doc_id` (letters, digits, `_ . -` only), `filename` (a plain file name, no folder), `document_type` (`Service Manual`, `SOP` or `Service Bulletin`), `title`, `product_id`, `access_level` (`public` or `restricted`) and `revision` or `date`. A file without an entry, an entry without a file, or a repeated `doc_id` stops the load before anything is written.
Only PDF (starting with `%PDF-`) and UTF-8 text files are accepted for uploads through the app; the limit is `kb.max_upload_mb` (25 MB).

## 5. Configuration files and where every value comes from
| File | Where | Needed for | How to fill |
|---|---|---|---|
| backend `.env` | `Field_Sink_AI_Backend\.env` (copy `.env.example`) | local run | **For a first look at the screens: no `.env` at all.** The backend generates passwords. Optional: `SEED_DEMO_PASSWORD`, `PORT`, `CORPUS_DIR`, `SEED_SAMPLE_STATES` |
| backend `.env` for Azure | same file | real AI services | names only here: `ADAPTERS__LLM`, `ADAPTERS__EMBEDDER`, `ADAPTERS__GUARD`, `ADAPTERS__BLOBSTORE`, `ADAPTERS__VISION`, `KEY_VAULT_NAME` and the non-secret `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DIMENSIONS`, `AZURE_CONTENT_SAFETY_ENDPOINT`, `AZURE_STORAGE_ACCOUNT_URL`, `AZURE_STORAGE_CONTAINER`, `AZURE_VISION_ENDPOINT`. **Get the values from the project owner or the Azure portal.** Keys (`AZURE_OPENAI_API_KEY`, `AZURE_CONTENT_SAFETY_KEY`, `AZURE_VISION_KEY`, `JWT_SECRET`, the database passwords) are **not** put in `.env`: `scripts\run_local_azure.py` reads them from Key Vault with your `az login` sign-in |
| backend `.env` for your own PostgreSQL | same | optional | `ADMIN_DATABASE_URL`, `APP_DB_PASSWORD`, `AGENT_DB_PASSWORD`, `WORKER_DB_PASSWORD`, `INGEST_DB_PASSWORD`, `MIGRATOR_DB_PASSWORD`, `JWT_SECRET`: you choose passwords; the PostgreSQL needs the pgvector extension |
| `TICKET_WEBHOOK_SECRET`, `OTP_HASH_SECRET`, `DATABASE_URL`, `DATABASE_URL_INGEST` | `.env.example` lists them | webhook, one-time codes, direct database use | generate your own random strings; with the built-in database the start-up sets the database URLs itself |
| ingestion `.env` | `2_ingestion...\.env` (copy `.env.example`) | running the loader by hand | `CORPUS_DIR`, `DATABASE_URL_INGEST`, `EMBEDDER` (`fake` or `azure`), and for azure the five `AZURE_OPENAI_*` names. The backend passes these itself when it runs the loader |
| frontend `.env.development` | `Field_Sink_AI_Frontend\` | dev server | `VITE_DEV_PROXY_TARGET=http://localhost:8000` is already set; `VITE_API_URL` stays empty; `VITE_MOCK_MODE=false` |
| frontend `.env.mock` | same | mock mode | no backend needed |
| Azure sign-in | `az login` | real Azure | your own Azure account must be allowed to read secrets in the vault |

## 6. Services and where data lives
- **Database and vector store:** PostgreSQL with pgvector, started by the backend, in `%USERPROFILE%\.fieldserve\full_db` (override with `FIELDSERVE_DB_DIR`). Its logins are saved next to it in `full_db.secrets.json`: treat it like a password file, never commit or share it. Delete the folder to start from nothing.
- **Blob (photos):** with `ADAPTERS__BLOBSTORE=local` files go to `%USERPROFILE%\.fieldserve\blobs` (or `LOCAL_BLOB_DIR`); with Azure, to the storage container.
- **Azure services** (optional): OpenAI chat and embeddings, Content Safety, Vision, Blob, Key Vault.

## 7. Ordered commands: install, start, verify
### Step 1: backend, first start (Tested on the development laptop; Not tested on a new laptop)
```powershell
$env:UV_PROJECT_ENVIRONMENT = "$HOME\fs-venvs\backend"   # keeps the Python environment out of OneDrive
cd C:\work\fieldserve\Field_Sink_AI_Backend
uv sync
uv run python -m app
```
Verify: the window prints `DATABASE IS READY`, the demo sign-in names and a staff password, and `API: http://localhost:8000/docs`. In a second window: `Invoke-RestMethod http://localhost:8000/health` must show `"database": "connected"`. The first start installs packages (a few minutes). Leave this window open. Stop with Ctrl+C (it also stops the database).

### Step 2: ingestion (documents into the knowledge base)
The backend runs the loader for you at start when `CORPUS_DIR` is set or a `corpus` folder sits beside the repositories. To check the loader by hand (**Not tested** in this documentation task; the commands and the printed lines come from reading `ingest/cli.py`):
```powershell
$env:UV_PROJECT_ENVIRONMENT = "$HOME\fs-venvs\ingestion"
cd C:\work\fieldserve\2_ingestion_Feild_Sink_AI_Ingestion-pipeline
uv sync
uv run fieldserve-ingest validate --corpus C:\work\fieldserve\corpus
uv run fieldserve-ingest run --dry-run --corpus C:\work\fieldserve\corpus
```
Verify: `validate` prints `settings ok` and `corpus: 24 documents`; the dry run lists sections and chunks per document and ends with `total: N chunks ... 0 documents failed`.
**Important (Not handled):** in the ingestion folder as it was found, `fieldserve-ingest run` **without** `--dry-run` stops with "loading is not built yet", and the backend's upload calls `fieldserve-ingest add`, which does not exist. So the corpus load on a **fresh database does not complete** until the pipeline is restored. Search keeps working on a database that already holds the vectors. Ask the project owner for the ingestion version that matches the backend, or a copy of an existing `full_db` folder together with its `full_db.secrets.json` (copy only with the backend stopped; keep both in `%USERPROFILE%\.fieldserve\`). One database must hold vectors from one embedder only: never mix `fake` and Azure vectors.

### Step 3: backend with the real Azure services (optional; Not tested on a new laptop)
```powershell
az login
cd C:\work\fieldserve\Field_Sink_AI_Backend
uv run python -m scripts.run_local_azure
```
Needs `KEY_VAULT_NAME` in `.env`. It runs a small self-check of every Azure service first and stops with a clear line if a key or address is wrong. Verify: `/health` as above.

### Step 4: frontend (Tested on the development laptop)
```powershell
cd C:\work\fieldserve\Field_Sink_AI_Frontend
npm ci
npm run dev
```
Verify: open **http://localhost:5173** (use `localhost`, not `127.0.0.1`: passkeys are tied to the name). Sign in with the details the backend printed (an email or phone number and the demo password). A customer, an engineer and a lead can be open in three tabs of one browser. No backend? `npm run dev:mock` starts mock mode with built-in demo accounts.

### Step 5: check everything
```powershell
cd C:\work\fieldserve\Field_Sink_AI_Frontend
npm run lint; npm run typecheck; npm run check:api; npm test; npm run build
cd ..\Field_Sink_AI_Backend
uv run ruff check .
uv run pytest -q
```
Expect: backend about 16 to 19 minutes. At the last full run on the development laptop: 1386 passed, 5 skipped, **7 failed** (all in `tests\integration\test_settle_and_ingest.py`, caused by the ingestion mismatch above). Frontend: 352 unit tests passed; Playwright end-to-end needs `CI=1 npm run test:e2e` style settings and browsers (`npx playwright install`, **Not tested** on a new laptop).

## 8. Common errors and fixes
| Message or sign | Cause | Fix |
|---|---|---|
| `uv sync` stops with a certificate or timeout error | company proxy or TLS inspection | set `HTTPS_PROXY` and `UV_NATIVE_TLS=true` (section 2) |
| `npm ci` fails with `EBADENGINE` or odd errors | Node is not 22.x | install Node 22 and reopen PowerShell |
| Errors about locked files or long paths | code inside OneDrive or a deep folder | move to `C:\work\fieldserve` |
| "Not set in .env: ..." | a needed setting is missing | add the named setting (copy from `.env.example`) |
| Port 8000 busy or database folder locked | another copy is running | stop it, or set `PORT` and `FIELDSERVE_DB_DIR` to new values |
| The first start sits on "loading the documents" | embedding all PDFs (about 25 minutes with Azure the first time) | wait, or point `CORPUS_DIR` to an empty folder to skip |
| "The ingestion repository ... was not found next to the backend" | wrong folder layout | put it beside the backend or set `INGESTION_DIR` |
| "The program 'uv' ... was not found" | uv not on PATH | reopen PowerShell after installing uv |
| Blank screens, network errors in the browser | backend not running or wrong `VITE_DEV_PROXY_TARGET` | start the backend; keep the default `http://localhost:8000` |
| `403` on a screen | the signed-in role may not call that route | sign in as the right role |
| Search gives poor answers on a database made with real Azure vectors | started with the plain launcher (stand-in embedder) | start with `scripts.run_local_azure` |
| Passkey prompt that cannot be completed | passkeys are tied to the host name | use `localhost`; the passkey step is off by default (`auth.passkey_mode`) |
| `az login` cannot open a browser | locked-down laptop | `az login --use-device-code` |

## 9. Running again and updating
`git pull`, `uv sync`, then the same start command. New database changes (Alembic migrations up to 0021) and new settings are applied on start; values a lead changed are kept. To refill missing demo data: `uv run python -m app --reseed`.
