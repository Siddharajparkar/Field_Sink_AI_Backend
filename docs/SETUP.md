# Setup: install, start, re-run, update

Backend and frontend are two repositories side by side. The ingestion repository (documents into the knowledge base)
sits next to them. All commands are for PowerShell; on Linux they are the same without the `$env:` form.

## 1. What you need

| Tool | Version | Check |
|---|---|---|
| Python | 3.12 | `python --version` |
| uv | current | `uv --version` |
| Node.js | 22 (22.x only; the frontend pins `>=22 <23`) | `node --version` |
| Git | any | `git --version` |

No PostgreSQL install and no Docker: a local PostgreSQL with pgvector comes with the Python packages. Azure is optional
(see [CONNECTIVITY.md](CONNECTIVITY.md)).

## 2. First setup (one command)

```powershell
cd Field_Sink_AI_Backend
uv sync
uv run python -m app
```

What it does, in order (the same steps run on every start, so the command is also the re-run command):

1. Starts the local database (or prepares your own PostgreSQL when `ADMIN_DATABASE_URL` is set in `.env`).
2. Creates the logins and the tables (Alembic migrations 0001 to 0020).
3. Loads the sample data in `fixtures/seed` when the database is empty: catalogue, customers, sites, machines, engineers,
   300 earlier repairs (each with its engineer), tickets.
4. Writes the registry settings that were never stored, keeping every value a lead changed.
5. Fills in anything an older release did not store (see section 4).
6. Loads the documents when `CORPUS_DIR` is set (changed documents only).
7. Prints the sign-in details and starts the API on http://localhost:8000.

Frontend, in a second window:

```powershell
cd Field_Sink_AI_Frontend
npm ci
npm run dev        # http://localhost:5173
```

Sign in with the details the backend printed (an email or phone number, and the demo password). A customer, an engineer
and a lead can be open in three tabs of one browser.

## 3. Settings in `.env` (copy `.env.example`; never commit it)

| Setting | Effect |
|---|---|
| none | built-in PostgreSQL, generated passwords (the staff password is printed at each start) |
| `SEED_DEMO_PASSWORD` | the password of every demo account |
| `ADMIN_DATABASE_URL` and the password names in `.env.example` | your own PostgreSQL with pgvector |
| `CORPUS_DIR` | folder of PDFs and `knowledge_base_metadata.json` to load through the ingestion repository |
| `SEED_SAMPLE_STATES` | `true` adds tickets in every state, for demos |
| `ADAPTERS__<PORT>` | `azure` selects the real service for that port (llm, embedder, guard, vision, blobstore, ...) |
| `PORT` | the port of the API (default 8000) |

Secrets are never put in `.env`: use Key Vault ([CONNECTIVITY.md](CONNECTIVITY.md)).

## 4. Running it again, and updating a codebase that is already set up

Pull the new code, then start the same command. Nothing is duplicated and nothing is wiped.

```powershell
git pull
uv sync
uv run python -m app          # local database
uv run python -m scripts.run_local_azure   # local database with the real Azure services
uv run python scripts/run_with_vault.py    # Azure PostgreSQL, secrets from Key Vault
```

| What the new release adds | How an existing database gets it |
|---|---|
| New tables or columns | the new Alembic migrations run on start |
| New settings (for example `visit.setup_minutes`, `visit.travel_speed_kmph`, `visit.road_factor`) | added with their defaults; a value changed by a lead is kept |
| A value older rows lack (the engineer of each earlier repair, shown as "Fixed before") | `backfill_history_engineers` fills the empty ones from the seed data; it never overwrites a value |
| New seed rows | `uv run python -m app --reseed` |

To fill the earlier-repair engineers by hand: `uv run python -m scripts.seed.run --backfill` (needs `DATABASE_URL` of the
table owner). The check afterwards: no row of `svc.work_orders_history` has an empty `engineer_id`.

To start from nothing: stop the app and delete the local database folder (`~/.fieldserve/full_db`, or the folder named in
`FIELDSERVE_DB_DIR`); the next start rebuilds it.

## 5. The VM

`scripts/server.py first-setup` (once) runs `python -m app --setup-only`: the same preparation, then it stops.
`scripts/server.py deploy <tag>` updates the three repositories, builds the frontend, runs the migrations and the
backfill, restarts the service and rolls back if `/health` fails. Details: [HOSTING.md](HOSTING.md).

## 6. Check it works

```powershell
Invoke-RestMethod http://localhost:8000/health        # "database": "connected"
uv run pytest -q                                      # about 16 minutes, 1,383 tests
```

Frontend: `npm run check:api; npm run lint; npm run typecheck; npm test; npm run build; npm run test:e2e`.
More in [TESTING.md](TESTING.md).

## 7. When it does not start

| Message or sign | Fix |
|---|---|
| `Not set in .env: ...` | add the named settings (copy them from `.env.example`) |
| The database folder is locked or a port is busy | another copy is running: stop it, or set `PORT` and `FIELDSERVE_DB_DIR` to new values |
| A first start that stays on "loading the documents" | the document load embeds every PDF; use an empty `CORPUS_DIR` to skip it, or wait (about 25 minutes with Azure embeddings the first time) |
| Corporate network blocks the downloads | set the proxy for `uv` and `npm` (see the office setup guide, section 1) |
| `403` from a screen | the signed-in role may not call that route: sign in as the right role |
