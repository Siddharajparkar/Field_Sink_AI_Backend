# 02 Backend Platform and Database
## 1. Purpose, in simple words
The backend is one FastAPI program (`Field_Sink_AI_Backend/app/main.py`). It answers every request from the website, runs the AI assistants, keeps the job queue and talks to PostgreSQL. This part of the code is the **platform**: the shared foundation that every feature stands on. It holds the start-up code, login tokens, error format, safety headers, repeat-request protection, the settings service, and the database with its row-level security (RLS).

A simple rule keeps it tidy: **foundation code (`app/core`, `app/db`, `app/providers`) never imports feature code (`app/modules/*`)**. Features may use the foundation, never the other way round.

## 2. Architecture diagram
```mermaid
flowchart TB
  B[Browser or MCP client] --> SH[SecurityHeaders]
  SH --> CORS[CORS, dev only]
  CORS --> IDEM[IdempotencyMiddleware]
  IDEM --> ER[Error handlers RFC 7807]
  ER --> R[Module routers /api/v1/...]
  R --> SEC[require_roles from the API contract]
  SEC --> SVC[Module service code]
  SVC --> RLS[rls_transaction sets app.role, user_id ...]
  RLS --> PG[(PostgreSQL svc, app, kb)]
  SVC --> CFG[ConfigService]
  CFG --> PG
```

## 3. Sub-modules and features
| Part | File | What it does |
|---|---|---|
| App factory | `app/main.py` | `create_app()` builds the app: logging, start-up guard, middleware, `/health`, modules, optional frontend. `lifespan` opens the DB pool and (if `RUN_WORKER=true`) the background worker |
| Module loader | `app/core/module_loader.py` | Finds every folder `app/modules/<name>/router.py` and mounts `router` under `/api/v1`; `dev_router` only outside production; optional `setup(app, settings)` hook (used by MCP) |
| Settings | `app/core/settings.py` | Environment variables (`pydantic-settings`), nested names use `__` (for example `ADAPTERS__LLM`) |
| Shared services | `app/core/deps.py` | `get_engine`, `get_audit_writer`, `get_config_service` are built once (`lru_cache`); Postgres when `DATABASE_URL` is set, memory otherwise |
| Contract roles | `app/core/contract.py` | Reads `contracts/openapi/fieldserve.v1.yaml`; each route takes its allowed roles from `x-roles` through `guard("operationId")` |
| Tokens | `app/core/security.py` | HS256 JWT access token (bearer) and refresh token (httpOnly cookie, one cookie per browser tab when `auth.session_per_tab`) |
| Passwords | `app/core/passwords.py` | scrypt hash `scrypt$n$r$p$salt$hash`; constant-time check; a missing user costs the same time |
| Errors | `app/core/errors.py` | Every error is `application/problem+json` (RFC 7807); unknown errors give a plain 500 and are logged |
| Headers | `app/core/security_headers.py` | `nosniff`, `X-Frame-Options: DENY`, `no-referrer`, `Cache-Control: no-store` on `/api/`, HSTS in production |
| Idempotency | `app/core/idempotency/__init__.py` | Same `Idempotency-Key` + same request returns the stored answer; a different request with the key gives 409 |
| Redaction | `app/core/redaction.py` | E-mails and 10+ digit phone numbers become `[email]` and `[phone]` before text goes to an outside model or a log (`RedactingLLM`, `JsonFormatter`) |
| Policy words | `app/core/policy.py` | Setting `policy.rules`: words (for example gas leak) that force a named person to look at a ticket |
| Start-up guard | `app/core/startup_guard.py` | In `production` the app refuses to start with a Fake adapter, without `JWT_SECRET` or without `DATABASE_URL` |
| Static site | `app/core/static.py` | If `FRONTEND_DIST` is set, serves the built website and falls back to `index.html` for page reloads |

## 4. Step by step: one API request
1. The request enters `SecurityHeaders`, then CORS (only the Vite dev origins unless `CORS_ORIGINS` is set), then `IdempotencyMiddleware` for writes.
2. The router checks the bearer token with `require_roles(...)` using the roles written in the contract.
3. The service code opens `rls_transaction(engine, RlsContext.from_claims(claims))` (`app/db/rls.py`). It runs `set_config('app.role', ...)` for role, user id, customer id and engineer id, **transaction-local**, so nothing leaks to the next request on a pooled connection.
4. PostgreSQL policies decide which rows the SQL can see. With no context a table shows no rows (fail closed).
5. The answer leaves through `SecurityHeaders`. Any exception becomes a problem-JSON answer.

## 5. Code walkthrough: database
**Three schemas** (`scripts/db_init.py`, migration `0001_initial.py`):
- `svc`: system of record (customers, sites, assets, product models, fault codes, root causes, parts, stock, depots, engineers and skills, tickets, work orders, ticket events, work order history, contracts).
- `app`: the application (users, roles, refresh tokens, chat threads and messages, agent runs and steps, approvals, offers, action proposals, visits and logs, notifications, uploads, jobs, idempotency keys, audit log, config values and history, resolved cases, lessons, recommendations and outcomes, retrieval logs, consents), plus later additions: copilot sessions and messages, certifications, passkeys, rework rounds, upload analysis, shadow runs.
- `kb`: knowledge (`documents`, `chunks` with a 1536-dimension `pgvector` embedding, `ingestion_runs`, `ingestion_errors`), migration `0002`.

**Five database logins** (`scripts/db_init.py`): `app` and `worker` read and write `svc` and `app`, read `kb`; `agent` reads `svc` and `kb` and writes only its trace tables; `ingest` reads and writes `kb` only; `migrator` owns the tables and runs Alembic. Nobody uses the admin login daily.

**Row-level security** (`0004_row_level_security.py`, `0011_restricted_documents.py`): function `app.ctx(key)`; policies with `FORCE` on `kb.documents`, `kb.chunks`, `svc.tickets`, `app.chat_threads`, `app.chat_messages`, `app.uploads`, `app.location_access_log`. A customer sees only their own account; an engineer sees tickets of work orders assigned to them; lead, admin and system see everything. Knowledge is filtered by `acl_role`.

**Automatic change log** (`0012_change_log.py`): trigger `app.log_change()` writes `app.audit_log` for every insert, update or delete on `svc.tickets`, `svc.work_orders`, `svc.engineer_availability`, `svc.customer_contacts` and `app.approvals`, with the old row, the new row and an `inverse_op`, whichever code made the change.

**Migrations**: 21 files `0001` to `0021` in `app/db/migrations/versions/`, one linear chain; the URL comes from `DATABASE_URL` (`env.py`). Key later steps: 0005 learning loop, 0008 copilot, 0009 qualifications, 0011 restricted documents, 0012 change log, 0014 reassignment, 0015 job hold, 0017 passkeys, 0018 rework, 0019 upload analysis, 0020 first-come offers, 0021 learning refresh.

## 6. Configuration and settings
| Setting (env name) | Purpose | Default | Where set | If wrong |
|---|---|---|---|---|
| `APP_PROFILE` | dev, test or production | `dev` | environment | production refuses Fake adapters, needs a secret and a database |
| `DATABASE_URL` | database login of the API | none | environment | no database: only `/health` answers (503 elsewhere) unless `ALLOW_FIXTURES` |
| `DATABASE_URL_INGEST` | the only login that may write `kb` | none | environment | publishing a learned fix fails ("needs the knowledge database login") |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE` | connection pool | 5, 5, 30, 1800 | environment | too many connections for the server or slow requests |
| `JWT_SECRET` | signs login tokens | random per process in dev | environment | missing in production: start refused; changed: everyone is signed out |
| `CORS_ORIGINS` | browser origins allowed | dev origins in dev, none in production | environment | the website is blocked by the browser |
| `ADAPTERS__<PORT>` | adapter per port | `fake` | environment | Fake in production: start refused |
| `RUN_WORKER` | run the worker inside the API | false | environment | jobs wait forever if no worker runs elsewhere |
| `FRONTEND_DIST` | folder of the built website | none | environment | no website served by the backend |
| `CONFIG_REGISTRY_PATH` | settings registry file | `config/registry.yaml` | environment | unknown settings, start failure |
| `INGESTION_DIR` | ingestion repository | next to the backend | environment | uploads cannot be ingested |
| `TICKET_WEBHOOK_SECRET` | signs the `ticket.created` webhook | none | environment | webhook refused |

## 7. Edge cases
| Problem | How the code solves it | Where |
|---|---|---|
| Same request sent twice (retry, double click) | Stored answer replayed for the same key; 409 when the key is reused with another body or still running; reservations older than 120 s are dropped | `core/idempotency` |
| Pooled connection keeps another person's identity | Context is transaction-local (`set_config(..., true)`) | `db/rls.py` |
| No identity given | Policies show no rows | `0004` `app.ctx` |
| Wrong database address | Pool is opened at start (`warm_pool`) so the failure shows at start | `db/session.py` |
| Database goes away | `pool_pre_ping` replaces dead connections; `/health` reports `degraded` | `db/session.py`, `main.py` |
| Production started with fake parts | `StartupError` lists every problem | `startup_guard.py` |
| Page reload on a website route | Unknown non-API path returns `index.html` | `static.py` |
| Two browser tabs, two users | Refresh cookie named per tab (`X-Session-Tab`, 8 to 64 letters or digits) | `security.py` |
| Personal data in logs or model calls | Contact details redacted | `redaction.py` |
