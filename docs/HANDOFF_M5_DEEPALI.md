# HANDOFF to Deepali (M5): what is ready for the hosted database, and what you must not repeat

Written 16 Dec 2026 by M1. Your task 101 (hosted PostgreSQL) blocks the bulk load of knowledge (546, 601) and the real run of everything.

## Ready for you
- All database tables come from the migrations `0001` to `0006` (`app/db/migrations/versions`). **No new migration was added.** Run them with the `migrator` login: `uv run alembic upgrade head`.
- One-time setup of logins and schemas: `uv run python scripts/db_init.py` (needs `ADMIN_DATABASE_URL` and the five `*_DB_PASSWORD` values). Then `uv run python scripts/setup_checkpointer.py`.
- The exact step-by-step with checks is `docs/AZURE_CONNECT.md` section 1. Server: PostgreSQL 16 Flexible Server, extension `VECTOR` allowed in `azure.extensions`.
- Ticket logic (create, triage, route, offers, review) is in `app/modules/tickets/service.py`. Your Intake graph (311 to 313) creates a ticket with `service.create_ticket(engine, customer_id, asset_id, summary, priority, fault_id)`; then the webhook or `service.triage` continues.

## What you do next
1. Create the server and run the steps above. Send the connection **names** (never the values) to M1.
2. Tell M1 the embedding deployment name. It must be the same in the backend and the ingestion command.
3. Run `uv run pytest -q tests/integration` only against a scratch database (`TEST_DATABASE_URL`).
4. After that M1 runs the bulk load (546) and the five sample questions (601).

## Do not build again
Login and roles, ticket states and moves, approvals, offers, review, the notification service and the webhook are done (see `docs/STATUS.md`).

Branch rule: start from `main`, work on `feature/FSA-<task>-short-name`, one pull request per task, nobody pushes to `main`. Contract changes CC-005, CC-006 and CC-007 are in `team/CONTRACT_LOG.md` and need the consumers named there to approve.
