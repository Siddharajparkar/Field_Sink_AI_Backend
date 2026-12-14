# Seed programs and seed fixtures (M5, tasks 151, 152, 153, 154, 156)

Loads the shared demo data into the database. Owner: M5. Python only, no shell scripts, no new package
(uses `psycopg`, already in `pyproject.toml`, and `tomllib` from the standard library).

```
fixtures/seed/                     C7 seed data (master plan Part 3.2 table names), version = contracts/VERSION
  catalogue.json                   151  8 models, 115 fault codes, 215 root causes (fix + hours), 168 parts, BOM
  installed_base.json              152  28 customers, 30 sites, 120 assets, 120 contracts, 3 depots, 504 stock rows
  work_orders_history.json         154  300 closed work orders (parts, document refs, visit log per WO)
  tickets_labelled.json            156  60 NEW tickets, their NEW event, 10 photo uploads (no labels)
  attachments/<ticket>/ATT-*.png   156  the 10 error-screen photos
  engineers.json                   153  17 engineers, skills + cert expiry, availability, 4 roles, 61 demo users
eval/ticket_ground_truth.json      156  held-out labels for the 60 tickets (never loaded into the database)
scripts/seed/
  seed.toml          every count, path, env var name and step (no business values in code)
  run.py, loader.py  fixtures -> PostgreSQL (idempotent upsert)
  build_fixtures.py  dataset -> fixtures (deterministic; rerun only when the dataset changes)
  passwords.py       hashes the staff demo password at seed time
  api_fixtures.py    grows the shared API fixtures (fixtures/*.json) from fixtures/seed/
tests/seed/          counts, keys, links, each task's "done when", placeholders, idempotency on the real migration
```

The full seed data lives in `fixtures/seed/` (master plan table names, every column). The shared API fixtures
directly in `fixtures/` (C1 shapes; they drive the endpoint answers, the frontend mock mode and the contract test)
are grown from it, as master plan Part 6.3 asks: `product_models`, `fault_codes` (with root causes) for 151;
`customers` (with sites), `assets`, `contacts` for 152; `engineers` (skills = model ids) for 153. The Phase 0
starter records stay first and unchanged, because endpoints and other fixtures refer to their ids.
`users.json` and `roles.json` are not changed (dev login; the 61 demo users go to the database).
After a fixture rebuild run `uv run python -m scripts.seed.api_fixtures`; a test fails if they drift apart.

## Run (PowerShell, from the repo root)

```
uv run python -m scripts.seed --list                 # the steps and their tables
$env:DATABASE_URL = "postgresql://migrator:...@host:5432/fieldserve"   # ask M1; never commit it
$env:SEED_DEMO_PASSWORD = "..."                      # staff demo password; never commit it
uv run python -m scripts.seed --dry-run              # report what would change, then roll back
uv run python -m scripts.seed                        # every step
uv run python -m scripts.seed catalogue              # one step
uv run pytest -q tests/seed                          # no setup: uses the throwaway Postgres of tests/conftest.py
```

Rebuild the fixtures only if the dataset changes:
`uv run python -m scripts.seed.build_fixtures --source <unpacked fieldserve_synthetic_data_v3 folder>`.
Take the dataset from its zip: copies saved through some shared folders re-encode the PNGs, and the build
refuses a photo whose sha256 does not match.

## Safe to run twice

Each table loads with `INSERT ... SELECT FROM jsonb_populate_recordset(...) ON CONFLICT (pk) DO UPDATE ...
WHERE row IS DISTINCT FROM excluded`. A second run reports `0 inserted, 0 updated` (tested). A row changed by
hand is put back on the next run. Rows are never deleted. Passwords are written on insert only. Each step is one
transaction behind an advisory lock.

## Fit with migration 0001

The loader reads the live columns. Fixture columns that 0001 does not have yet are skipped with a warning; the
detail tables 0001 does not have (`service_bulletins`, `part_model_compat`, `root_cause_parts`,
`root_cause_procedures`, `site_contacts`, `site_depot_distances`, `asset_bulletin_status`, `certifications`,
`engineer_certifications`) are skipped as optional. Every required table exists in 0001 (tested).
So that every NOT NULL column of 0001 is filled, the fixtures also carry: `svc.engineer_availability`
`availability_id`, `starts_at`, `ends_at` (IST shift; a day off is a zero-length slot), `app.users.name`,
`svc.tickets.summary`, and `svc.work_orders_history` `history_id` (= wo_id), `fix`, `hours`. `app.roles` is
filled from `fixtures/roles.json` because `app.users.role` points to it.

`tests/seed/reference_schema.sql` is the full shape the data supports. Adding those columns or tables is a
migration (C6: table owner M5 + M1), not part of these tasks. Set `strict_columns = true` once it lands.

## Rules kept

- Contacts are placeholders only: emails end in `@example.invalid`, phones start with `PLACEHOLDER-` (tested).
- Fault codes: the manuals list 1,097; the catalogue keeps only the 115 that the seed uses (106 from the 300
  historical work orders, 9 more from the 60 new tickets), each with its root causes, procedures and part links
  (`build_fixtures.used_fault_ids`, tested). The parts list stays whole (168), because 152's stock holds every
  part at every depot. Counts are in `seed.toml`: 8 models (4 families x 2 versions), 17 engineers.
- 154: the 262 corrective WOs each have fault code, cause and hours; 30 PM and 8 bulletin WOs have none by nature.
- M2: set `password_hasher` in `seed.toml` to the auth module's hash function so seeded staff can log in.
