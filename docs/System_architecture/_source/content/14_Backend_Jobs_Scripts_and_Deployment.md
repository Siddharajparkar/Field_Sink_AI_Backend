# Backend: Background Jobs, Scripts and Deployment

## 1. What this part is, in simple words
Slow or timed work does not run inside a web request. It becomes a **job** in a queue table (`app.jobs`) and a **worker** runs it. **Scripts** prepare databases, check Azure, load data and run demos. **Deployment** is how the three repositories run together on one Azure Linux VM behind nginx.

## 2. Architecture diagram: jobs
```mermaid
flowchart TD
  API["API or service: enqueue(type, payload)"] --> V["validate against contracts/jobs.yaml"] --> T[("app.jobs queued")]
  BG["background.py: daily retention + learning_refresh, every 60 s ticket_timers"] --> T
  T --> C["_claim: FOR UPDATE SKIP LOCKED"] --> H["handler_for(type)"]
  H -->|ok| D["done"]
  H -->|error and retries left| Q["queued again, run_after = backoff"]
  H -->|error, attempts used| X["dead (or failed if retry not configured)"]
```

## 3. The job queue (`app/jobs`)
- `runner.enqueue(engine, type, payload, run_after=None)`: checks type and payload against `contracts/jobs.yaml`, inserts a row.
- `run_once`: claims **one** due job (`status=queued and run_after<=now`), or one stuck as `running` for more than `jobs.stale_minutes` (default 30, a worker that died). `FOR UPDATE SKIP LOCKED` means two workers never take the same job.
- A failing handler never stops the worker. With `retry.max_attempts` and `retry.backoff_base_seconds` set, the job is requeued with exponential delay (capped by `retry.backoff_max_seconds`); after the last attempt it is `dead` and never picked again. Without those settings it is marked `failed` at once.
- `python -m app.jobs.runner` loops (poll 2 s); `--once` handles what is due then stops.
- `background.py` runs the same worker plus timers **inside the API process** when `RUN_WORKER=true` (one-command local run and the production VM). Every 24 h it enqueues `retention` and `learning_refresh`; every 60 s `ticket_timers`.

| Job type | Handler | What it does |
|---|---|---|
| `triage_ticket` | `triage_ticket.py` | runs the Triage graph for a new ticket |
| `assign_engineer` | `assign_engineer.py` | picks the next engineer after decline, expiry or hand-back |
| `rework_ticket` | `rework_ticket.py` | brief for a reopened ticket, triage again, offer the next round |
| `analyse_upload` | `analyse_upload.py` | reads a stored photo once |
| `settle_work_order` | `settle_work_order.py` | finish-and-settle after customer sign-off |
| `review_deadline` | `review_deadline.py` | closes and flags a job when the review deadline passes |
| `ticket_timers` | `ticket_timers.py` | escalates late approvals, expires unanswered offers, closes unreviewed jobs |
| `learn_case` | `learn_case.py` | closed work order to candidate fix |
| `reflect_failure` | `reflect_failure.py` | lesson from a failed fix |
| `learning_refresh` | `learning_refresh.py` | the 120-day refresh |
| `retention` | `retention.py` | deletes finished data older than `retention.months` |
| `ingest_run` | `ingest_run.py` | loads an uploaded document into the knowledge base |
Handlers are found by file name (`app/jobs/registry.py`). Missing handler: the job fails with "no handler file for job type X".

## 4. Scripts (`scripts/`, Python only, no shell scripts)
| Script | Purpose |
|---|---|
| `python -m app` (`app/__main__.py`) | one-command start: prepares the database, loads the corpus, starts the API |
| `localdb.py` | the local PostgreSQL (with pgvector, from the `pgserver` package) in the user folder; `start`, `start_external` (your own PostgreSQL with `ADMIN_DATABASE_URL`), `load_corpus`, `load_env_file` |
| `db_init.py` | creates schemas svc, app, kb, the vector extension and 5 roles (app, agent, worker, ingest, migrator) with grants; idempotent |
| `seed/` (`python -m scripts.seed`) | idempotent seed from `fixtures/seed/*.json`: steps catalogue, installed_base, engineers_users, work_orders_history, labelled_tickets; `--dry-run`, `--list`, `--backfill`; `sample_states.py` spreads sample tickets over the life cycle (`SEED_SAMPLE_STATES`) |
| `run_local_azure.py` | local database with REAL Azure services; secrets read from Key Vault into the process only (needs `az login` and `KEY_VAULT_NAME`) |
| `run_with_vault.py` | start the backend or any command with secrets from Key Vault; nothing written to disk |
| `server.py` | production tasks: `fetch-secrets`, `first-setup`, `deploy <tag> [<frontend-tag>] [<ingestion-tag>]` |
| `azure_check.py` | one tiny real call per Azure service, PASS or FAIL |
| `setup_checkpointer.py` | creates LangGraph checkpoint tables in schema app (admin login) |
| `search_index.py` | creates the Azure AI Search index for `ADAPTERS__VECTORSTORE=azure` |
| `queue_timers.py` | queues one `ticket_timers` job (run it every few minutes from Task Scheduler if no worker runs the timers) |
| `walkthrough.py` | walks one ticket through the whole job against a running API |
| `e2e_real_azure.py` | end-to-end check of every backend feature with real Azure |
| `eval_answers.py`, `retrieval_check.py`, `vision_check.py` | answer, retrieval and photo quality checks (change nothing) |
| `calibrate_duplicates.py` | suggests the duplicate threshold |
| `erase_person.py` | erase one person's data (preview first) |
| `audit_mcp_learning.py` | lists MCP tools against the contract and reads the learning loop |
| `check_contract_versions.py`, `detect_contract_scope.py` | contract version consistency |

## 5. Deployment on one Azure Linux VM (`deploy/`, `docs/HOSTING.md`)
```mermaid
flowchart TD
  U["Browser"] -->|"HTTPS 443"| NG["nginx: certificate by certbot, SSE not buffered, 25 MB body"]
  NG -->|"127.0.0.1:8000"| UV["uvicorn app.main:app (systemd fieldserve-api, RUN_WORKER=true, one process)"]
  UV --> FE["built frontend dist served by the backend"]
  UV --> PG[("Azure PostgreSQL + pgvector")]
  UV --> AZ["Azure OpenAI, Content Safety, Vision, Blob"]
  KV["Key Vault"] -->|"managed identity at each start"| SEC["/run/fieldserve/secrets.env in memory"] --> UV
  ENVF["/etc/fieldserve/fieldserve.env settings, no secrets"] --> UV
  UV -.-> ING["ingestion repo run as subprocess"]
```
**Layout** (Ubuntu 24.04, no containers, decision D-021): `/opt/fieldserve/backend`, `/opt/fieldserve/ingestion` (must sit next to the backend), `/opt/fieldserve/frontend` (its `dist` is served by the backend), `/opt/fieldserve/corpus`, `/etc/fieldserve/fieldserve.env` (settings, mode 640), `/run/fieldserve/secrets.env` (secrets written from Key Vault at every start, in memory).
**Order:** (1) `first-setup` once as the `fieldserve` user: creates logins, tables, data, loads the corpus; (2) `systemctl enable --now fieldserve-api`; (3) nginx and certbot. Later releases: `deploy <tag>` (root): updates all three repos to a tag, builds the frontend, migrates, restarts, checks health, **rolls back if `/health` fails**.
**systemd unit** `fieldserve-api.service`: user `fieldserve`; `ExecStartPre` runs `fetch-secrets`; two `EnvironmentFile`s; uvicorn on `127.0.0.1:8000` with `--proxy-headers`; `Restart=always`; hardening `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`. **Do not add `--workers`** (the worker and timers live in this one process).
**nginx:** redirects 80 to 443; `client_max_body_size 25m`; the three stream routes (`chat/threads/*/stream`, `copilot/sessions/*/stream`, `notifications/stream`) have buffering off and a 1 hour read timeout; others 120 s.
**Key Vault secrets (names):** read at each start: `database-url`, `database-url-ingest`, `jwt-secret`, `ticket-webhook-secret`, `azure-openai-api-key`, `azure-content-safety-key`, `azure-vision-key` (only if `ADAPTERS__VISION=azure`). Read by `first-setup` only: `admin-database-url`, `app-db-password`, `agent-db-password`, `worker-db-password`, `ingest-db-password`, `migrator-db-password`, `seed-demo-password`. `deploy` reads `admin-database-url` for migrations.
**After a deploy (5-minute check):** `/health` ok; each role sees only its screens; a customer token gets 403 on lead routes; walk a test ticket; "Fixed before" names an engineer; logs show no stack trace or secret.
**Known limits (from `docs/HOSTING.md`):** one VM is one point of failure; passkeys on real devices and three optional Azure adapters are untested; take a database backup before a deploy that includes a table-changing migration.

## 6. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| `RUN_WORKER` | run worker and timers inside the API | false by default; true in the unit | jobs never run if false and no separate worker |
| `jobs.stale_minutes` | when a `running` job counts as abandoned | 30 | too small runs a job twice |
| `retry.max_attempts`, `retry.backoff_base_seconds`, `retry.backoff_max_seconds` | retries | unset (fail at once) | |
| `APP_PROFILE` | `production` enables the startup guard and hides `/mcp` | | |
| `FRONTEND_DIST`, `CORPUS_DIR`, `INGESTION_DIR` | folders | | missing: no screens or no documents |
| `KEY_VAULT_NAME` | which vault to read | | secrets not found |
| `PORT` | API port | 8000 | clash with another copy |
| `FIELDSERVE_DB_DIR` | local database folder | `~/.fieldserve/full_db` | |
| `SEED_DEMO_PASSWORD`, `SEED_SAMPLE_STATES` | demo logins and sample states | generated, false | |

## 7. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Worker dies in the middle of a job | job reclaimed after `jobs.stale_minutes` | `runner._claim` |
| Two workers | never the same job | `SKIP LOCKED` |
| Job type not in the contract | refused at enqueue | `validate_payload` |
| Deploy breaks the app | rolled back when `/health` fails | `server.py deploy` |
| Secrets in files | none: Key Vault to memory file | `server.py fetch-secrets` |
| Database not reachable at start | production stops: "Production needs DATABASE_URL" | `app/__main__.py` |
| Docs say migrations 0001 to 0020 | the code has 0021; the doc is out of date | `docs/SETUP.md` |
| Only one VM | **Not handled** (accepted limit) | `docs/HOSTING.md` |
