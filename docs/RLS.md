# Row-level security design note (task 721)

**Owner:** M1. **Reviewers:** M2 (builds task 722), M3, M5 (tests, task 723). **Built in:** migration `0004`, `app/db/rls.py`, `scripts/db_init.py`.
RLS is the safety net: if application code forgets a filter, the database still hides the rows the caller may not see.

## 1. Database logins (roles)
| Login | Used by | Can do |
|---|---|---|
| `app` | the API | read and write `svc` and `app`; read `kb` |
| `agent` | the graphs, least privilege | read `svc` and `kb`; write only `app.agent_runs` and `app.agent_steps` |
| `worker` | the job worker | same as `app` |
| `ingest` | ingestion | read and write `kb` only; nothing else |
| `migrator` | Alembic | owns the schemas and tables. Nobody uses the admin login for daily work |

`db_init.py` creates them (one password per role from an environment variable, never stored) and enables the `vector` extension.
Tables made later get the same grants through default privileges.

## 2. The caller, per transaction
Every request that touches protected tables runs inside a transaction that first sets four **transaction-local** settings
(`app.role`, `app.user_id`, `app.customer_id`, `app.engineer_id`) with `set_config(..., true)`:
```
with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
    conn.execute(text("SELECT * FROM svc.tickets"))     # only this person's rows
```
Transaction-local means the values vanish at commit, so they cannot leak to the next request on a pooled connection.
Backend jobs and agents acting for the system use `RlsContext.system()`. **No context means no rows (fail closed).**
The roles inside the policies are `customer`, `engineer`, `lead`, `admin`, `system`.

## 3. Which tables, and who sees what
FORCE is on, so the table owner is held to the policies as well (superusers still bypass).
| Table | customer | engineer | lead, admin, system |
|---|---|---|---|
| `kb.documents` | active documents marked `public` or `customer` | active, `public` or `engineer` | all |
| `kb.chunks` | chunks of those documents | chunks of those documents | all |
| `svc.tickets` | their own account's tickets | tickets of work orders assigned to them | all |
| `app.chat_threads`, `app.chat_messages` | their own threads and messages | none | all |
| `app.uploads` | their own photos | photos of tickets they can see | all |
| `app.location_access_log` | none | none | all |

`ingest` has its own policy on `kb.documents` and `kb.chunks`: it reads and writes everything there and needs no caller.
The `app`, `agent` and `worker` logins have no write grant on `kb`, so a policy mistake still cannot let them write it.
A pending document is visible to staff (the upload page) but never to customers or engineers, and neither are its chunks.

## 4. Open points
- The lead-only `location` column in `app.uploads` is a column, not a row: it needs a view or a column rule (task 646). Access is logged in `app.location_access_log`.
- Tables not listed (for example `app.approvals`, `app.notifications`) have no policy yet. Add them in a new migration when their owner needs it.
- `agent` tables for traces are granted in migration `0004` because they do not exist when `db_init.py` runs.

## 5. How to test it
`uv run pytest -q tests/integration/test_rls_and_adapters.py` (starts a throwaway PostgreSQL 16 with pgvector; no Azure needed).
