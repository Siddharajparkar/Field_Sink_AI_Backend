# How to test Batch A end to end (beginner guide)

Batch A = the tickets, approvals, offers, engineer job steps, review, notices, timers and the ingestion loading.
You need **no Azure** for any of this. Everything runs on your laptop.
Commands are for **Windows PowerShell**. Open it in the backend folder (the one with `pyproject.toml`).

If a step fails, stop and read "If it fails" at the end. Do not go to Batch B until Parts 1 to 3 pass.

## Part 0. One-time setup (5 minutes)

1. Check Python: `python --version`. It must be 3.12 (3.11 also works). Python 3.13 cannot run the database tests.
2. Install packages: `uv sync --frozen --python 3.12`
3. Make sure you are on your new branch: `git branch` (the star shows it) and `git status` (files show as modified).

## Part 1. Automated tests (no database)

1. `uv run ruff check .`  
   Expected: `All checks passed!`
2. `uv run pytest -q`  
   Expected: `596 passed, 153 skipped` (about 30 seconds). Skipped is normal: those are the database tests, they run in Part 2.

## Part 2. Automated tests with a real throwaway database

These start their own small PostgreSQL (pgserver), so nothing is installed on your machine.

1. `uv run pytest -q tests/integration/test_ticket_lifecycle.py tests/integration/test_ticket_api.py tests/integration/test_kb_chunks_contract.py tests/unit/test_notifications.py`  
   Expected: `48 passed`.
2. Optional, the whole suite with the database tests on (slow, 3 to 6 minutes): `uv run pytest -q`  
   Run it on Python 3.12 only. On Windows a few drill tests may fail because of the database socket path. Those are not Batch A tests. Write down which ones and tell Siddharaj.

What these prove: states can only move the allowed way; approval and routing by cost; engineer choice rule (valid certificate, fewest open jobs, nearest depot); offers (accept, reject, expire, three tries then escalate); start, notes, draft log, review request, review, deadline close; notices written to the database; the ingestion chunk contract.

## Part 3. Click through it yourself (live demo)

You need **two PowerShell windows**, both in the backend folder.

**Window 1: make the demo database**
1. `uv run python scripts/local_demo.py`
2. Wait about 40 seconds until you see `DEMO DATABASE IS READY`. It prints a ticket id, an offer id and a line that starts with `$env:DATABASE_URL=`.
3. Leave this window open. Ctrl+C later stops the database.

**Window 2: start the API**
1. Copy the `$env:DATABASE_URL="..."` line from window 1 and run it here.
2. `uv run uvicorn app.main:app --port 8000`
3. Open http://127.0.0.1:8000/docs in a browser. You should see all the endpoints. (This page is off in production on purpose.)

**Window 3 (new): run the whole walkthrough by program**
1. `uv run python scripts/walkthrough.py`
2. Expected: 12 lines starting `PASS` and then `ALL STEPS PASSED`.

What the program does, in order: logs in as customer, engineer, lead, admin (dev-login) > engineer sees the offered job and its offer id > customer is refused when trying to accept (403) > engineer accepts > starts > saves notes > gets a draft log > asks for review > customer gets a "review requested" notice > lead is refused when trying to review (403) > customer reviews "fixed" and the ticket closes > timeline shows all events > lead board answers.

It changes the demo data. To run it again, press Ctrl+C in window 1 and start from "Window 1" again.

**Doing it by hand in the browser (optional)**
1. On http://127.0.0.1:8000/docs open `POST /api/v1/auth/dev-login`, Try it out, body `{"role":"engineer"}`, Execute. Copy `access_token`.
2. Click the green Authorize button, paste the token, Authorize.
3. Run `GET /api/v1/engineer/jobs`. You see one job with `offer_id` and `offer_expires_at`.
4. Run `POST /api/v1/engineer/offers/{offer_id}/accept`. Then `POST /api/v1/engineer/jobs/{wo_id}/start`. The id in job routes is the `wo_id`, not the ticket id.
5. Get a token for `customer` and run `GET /api/v1/notifications`. You see "An engineer has accepted your job."

## Part 4. Timers (optional)

Timers close unreviewed jobs, expire old offers and escalate late approvals. In the demo database:
1. `uv run python scripts/queue_timers.py` puts one timer job in the queue.
2. `uv run python -m app.jobs.runner` runs it once. Expected: it ends without an error.
In production a schedule runs `queue_timers.py` every few minutes. Not set up yet (needs the hosting step in `docs/HOSTING.md`).

## Part 5. Ingestion (separate folder)

In the ingestion folder:
1. `uv sync --frozen --python 3.12`
2. `uv run pytest -q`  Expected: `137 passed, 5 skipped`.
3. `uv run fieldserve-ingest run --dry-run --corpus <your corpus folder>` shows what would be loaded. The corpus is never put in git.

## What is NOT tested here (do not worry)

- Anything on Azure, the real AI model, real email or SMS, the real database login roles.
- Intake chat, Triage graph, Copilot, estimate checker: Batch B.
- `Idempotency-Key` is accepted but not enforced yet.

## If it fails

| What you see | What to do |
|---|---|
| `pgserver` missing | Use Python 3.11 or 3.12 and run `uv sync --frozen --python 3.12` |
| `503 Configuration value not set` | The three admin values are not set. The demo sets them; in your own database see `docs/AZURE_CONNECT.md` step 7 |
| `401` in the walkthrough | The API is not in dev mode. Do not set `APP_ENV=production` for this test |
| Walkthrough says "Nothing offered" | The demo ticket was already used. Restart window 1 |
| Port 8000 is busy | Start uvicorn with `--port 8001` and run `walkthrough.py --base http://127.0.0.1:8001` |

When Parts 1 to 3 pass, tell me and we start Batch B. Items stay **In Review** until Siddharaj has merged them and checked them in the real environment.
