# AZURE_CONNECT: connect the real services, one by one, and test each
> The newer, longer guide is `PHASE4_AZURE_GUIDE.md` (mini phases 4A to 4I, with the vision service). This page stays as the short list.

For a beginner. Do the steps **in order**. After each service, run its test. If a test fails, stop and fix it before the next service.
**State on 17 Dec 2026:** the Azure adapters for the chat model, embeddings, content safety, blob storage and vector
search are written and have **never run against Azure**. The notifier and service-system Azure adapters are not written
(not needed for the demo: notices are in-app and the service system is our own tables).

Rules that never change:
- **Never** paste a key, password or connection string into a file in the repo, a chat, a ticket or a commit. Put it in your own `.env` file (it is ignored by git) or in the environment of the machine.
- Names of the settings are in `.env.example`. Copy it to `.env` and fill the values yourself.
- Azure costs money. Set a budget alert first (step 0). The plan's cap is about 10 to 15 USD.
- Run Azure steps only on the office laptop or the VM, as the person who owns the Azure account (M1).

## 0. Before you start
1. In the Azure portal create one **resource group** for the project (for example one named after the project). Everything below goes into it.
2. Open **Cost Management > Budgets** and add a budget with an e-mail alert at 50, 80 and 100 percent of your cap.
3. Pick **one region** for all services (data and model in the same region is faster and cheaper). Write it down.
4. Check: you can sign in to the portal and see the empty resource group.

## 1. PostgreSQL (task 101, owner Deepali with M1)
What you need: Azure Database for PostgreSQL **Flexible Server**, version 16.
1. Create the server. Choose the smallest burstable size for the demo. Keep public access limited: add only your own IP (and later the VM's IP) to the firewall. Do not allow "all IPs".
2. In the server's **Server parameters** set `azure.extensions` to include `VECTOR` (pgvector). Save.
3. Create the admin account when asked. Keep its password in your password manager.
4. In your `.env` set `ADMIN_DATABASE_URL` (admin login) and the five passwords: `APP_DB_PASSWORD`, `AGENT_DB_PASSWORD`, `WORKER_DB_PASSWORD`, `INGEST_DB_PASSWORD`, `MIGRATOR_DB_PASSWORD` (make each one long and different).
5. Create the logins and schemas (once):
   ```
   uv run python scripts/db_init.py
   ```
6. Build the tables (needs `DATABASE_URL` set to the **migrator** login):
   ```
   uv run alembic upgrade head
   ```
7. Create the LangGraph tables: `uv run python scripts/setup_checkpointer.py`
8. Shortcut for steps 5 to 8: with `ADMIN_DATABASE_URL`, the five passwords, `JWT_SECRET` and `SEED_DEMO_PASSWORD` in
   `.env`, `uv run python -m app` does them, loads the data and connects as the **app** login. Do not do this against a
   database that holds real data: it loads the sample data set when the customer table is empty.
9. **Test:** open `/health` (expect `"database": "connected"`), then run `uv run pytest -q tests/integration` pointed at a *scratch* database (`TEST_DATABASE_URL`), never at the real one.

## 2. Microsoft Foundry / Azure OpenAI (the model and the embeddings)
1. Create an Azure OpenAI (Foundry) resource in your region.
2. Deploy **two** models: a chat model and an embedding model. For the embedding model use one that gives **1,536 numbers** (for example a `text-embedding-3-small` deployment, or a `text-embedding-3` model with the size set to 1536). Write down the two **deployment names**.
3. Fill `.env` (names only here): `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`, `AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DIMENSIONS=1536`. Set `AZURE_OPENAI_EMBED_SEND_DIMENSIONS=1` if the model is a text-embedding-3 model. Set `AZURE_OPENAI_MAX_OUTPUT_TOKENS` to a small cap to protect the budget.
4. **Rule:** the backend and the ingestion command must use the **same embedding deployment**. If they differ, search returns nonsense.
5. In `.env` also set `ADAPTERS__LLM=azure` and `ADAPTERS__EMBEDDER=azure`.
6. **Test (a few cents):**
   ```
   $env:AZURE_SMOKE="1"
   uv run pytest -q tests/smoke -k llm
   uv run pytest -q tests/smoke -k embedder
   ```
   Expect `1 passed` each. A `401` means the key or endpoint is wrong; a `404` means the deployment name is wrong.

## 3. Content Safety (the guard)
1. Create an **Azure AI Content Safety** resource.
2. Fill `AZURE_CONTENT_SAFETY_ENDPOINT` and `AZURE_CONTENT_SAFETY_KEY`. Leave `AZURE_CONTENT_SAFETY_BLOCK_SEVERITY` at 4 unless the team decides otherwise.
3. Set `ADAPTERS__GUARD=azure`.
4. **Test:** `uv run pytest -q tests/smoke -k guard` (a harmless sentence passes, an attack is blocked).

## 3b. AI Vision (reading photos; optional, the chat model reads them otherwise)
1. Create a **Computer Vision** resource, tier S1, in **Southeast Asia** (Image Analysis 4.0 is not offered in India regions).
2. Fill `AZURE_VISION_ENDPOINT` and `AZURE_VISION_KEY`. Set `ADAPTERS__VISION=azure`.
3. **Test:** `uv run pytest -q tests/smoke -k vision`. Details: `PHASE4_AZURE_GUIDE.md` 4E.

## 4. Blob Storage (uploaded documents and photos)
1. Create a **Storage account** and one **private** container (no public access).
2. Fill `AZURE_STORAGE_CONNECTION_STRING` and `AZURE_STORAGE_CONTAINER`. (Later, on the VM, a managed identity is safer; the Entra adapter `azure_entra.py` exists for that.)
3. Set `ADAPTERS__BLOBSTORE=azure`.
4. **Test:** log in as a lead (dev-login in dev) and upload a small document with `POST /api/v1/kb/uploads`; the answer must show `status: pending`, and the file must appear in the container. Photos: `POST /api/v1/uploads`.

After switching the embedder, embed the knowledge base again: the fault records
(`DELETE FROM kb.chunks WHERE doc_id LIKE 'fault-%'; DELETE FROM kb.documents WHERE doc_id LIKE 'fault-%';` then restart),
the documents (`fieldserve-ingest run --force`) and learned cases.

## 5. In-app notices, service system, OTP
- `ADAPTERS__NOTIFIER=inapp` (notices are saved in the database and shown in the app; no e-mail or SMS, decision D-023).
- `ADAPTERS__SERVICE_SYSTEM`: use the mock service system until Gauri's task 122 is merged. Do not set production to a mock: the app refuses to start.
- `ADAPTERS__OTP_DELIVERY`: not used (customer login has no code). Leave empty.

## 6. The ticket webhook secret
1. Make a long random value yourself (for example with a password manager) and set `TICKET_WEBHOOK_SECRET` in the environment of **both** the backend and the service system that sends the webhook. Never write it in a file.
2. The service system sends `POST /api/v1/webhooks/ticket-created` with the headers `X-FieldServe-Signature` (`sha256=` plus the HMAC-SHA256 of the raw body) and `X-FieldServe-Timestamp` (seconds since 1970).
3. **Test:** the unit tests prove a good signature queues a job and a bad one gets `401`.

## 7. Admin config values (no defaults on purpose)
Sign in as admin and set these three, or the approval and offer routes answer `503 Configuration value not set`:
| Key | Meaning | Example shape |
|---|---|---|
| `approval.cost_threshold` | jobs at or over this need the lead | a number |
| `approval.timer_minutes_by_priority` | minutes the lead has | `{"critical": 15, "high": 60, "medium": 240, "low": 480}` (the team decides the numbers) |
| `offer.expiry_minutes_by_priority` | minutes an engineer has to accept, per priority | default critical 60, others 1440 |
Use `PUT /api/v1/admin/config/{key}`.

## 8. Run the background worker (timers and ingestion jobs)
```
uv run python -m app.jobs.runner
```
Keep it running next to the API. Every few minutes run `uv run python scripts/queue_timers.py` (a Windows Task Scheduler entry on the laptop, or a systemd timer on the VM). It queues one `ticket_timers` job; the worker runs it, so late approvals escalate, unanswered offers pass to the next engineer and unreviewed jobs close.

## 9. Load the knowledge (ingestion)
See `ingestion_plan/16_BEGINNER_RUNBOOK.md` in the ingestion repo. In short: set `EMBEDDER=azure` and the same embedding values, run `uv run fieldserve-ingest validate`, then `uv run fieldserve-ingest run --dry-run --corpus <folder>`, then the real run.

## 10. Switch to production mode
Only when every step above passes. Set `APP_PROFILE=production`, `JWT_SECRET` (long and random), `CORS_ORIGINS` to your site address only, and a **real** adapter for every port. The app refuses to start otherwise, which is the safety net. Then follow `docs/HOSTING.md`.

## If a step fails
| Symptom | Likely cause |
|---|---|
| `could not connect` to PostgreSQL | your IP is not in the server firewall |
| `extension "vector" is not allowed` | `azure.extensions` does not include `VECTOR`, or the server was not restarted |
| Smoke test `401` | wrong key or endpoint |
| Smoke test `404` | wrong deployment name |
| Search finds nothing after ingestion | ingestion and backend use different embedding deployments |
| App refuses to start in production | a port still uses `fake` or `mock`, or `JWT_SECRET` is missing |
