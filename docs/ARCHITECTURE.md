# Architecture

FieldServe AI is a field-service system: a customer reports a fault in chat, agents create and triage the ticket, an
engineer is offered the job, the engineer gets cited help, the customer signs off, and the closed job is learned from.

```
Browser (React) ──/api/v1──► FastAPI app ──► PostgreSQL (+pgvector, row-level security)
  customer │ engineer │ lead     │  routers → services      ▲
                                 │  agents (LangGraph)      │ jobs queue (app.jobs): timers, triage, learning
                                 └► provider ports ──► Azure OpenAI · Content Safety · Vision · Blob · (Search, Email)
```

## Parts

| Part | Where | What it does |
|---|---|---|
| API | `app/main.py`, `app/modules/*/router.py` | one router per module; every route lists the roles allowed |
| Modules | `app/modules/` | `auth`, `tickets`, `agents`, `retrieval`, `kb_admin`, `learning`, `mcp`, `tool_gateway`, `notifications`, `images`, `privacy`, `sync`, `jobs`, `feedback`, `mock_sms` |
| Foundation | `app/core`, `app/db`, `app/providers` | settings, config service, security, audit, RLS, provider ports. Foundation code never imports `app.modules` (a test enforces it) |
| Provider ports | `app/providers/<port>/<adapter>.py` | each outside service is one port with a fake adapter (tests, offline) and a real one, selected by `ADAPTERS__<PORT>`: llm, embedder, guard, vision, blobstore, notifier, service_system, vectorstore, reranker |
| Config registry | `config/registry.yaml`, `app/core/config_service` | every business number, threshold and message is a setting with a default and an owner; leads change them in the app; nothing is hard-coded |
| Prompts | `prompts/` | the instructions of each agent step, loaded by name |
| Contract | `contracts/openapi/fieldserve.v1.yaml` | the one API description; the frontend generates its client from a copy |
| Migrations | `app/db/migrations/versions/0001..0020` | Alembic; the tables live in schemas `svc` (service data), `app` (application), `kb` (knowledge) |
| Seed | `scripts/seed`, `fixtures/seed` | the sample data; safe to re-run; backfills for older databases |

## Agents (LangGraph)

| Agent | Name in the screens | Steps | Writes |
|---|---|---|---|
| Intake | SERVA | understand, decide | chat messages, the ticket (with who raised it) |
| Triage | | safety check, diagnose (rules, search, model), estimate (tools: sum, multiply, divide, percent), check | priority, fault, recommendation, work order, offer or approval |
| Copilot | FIXORA | compose, verify | cited answers, proposed actions |
| Finish and settle | | draft log, settle | visit log, parts, stock, repair history, candidate case |

Agents never call each other: they hand over through rows, ticket events and the job queue. Every real tool call goes
through the Tool Gateway (schema, role and idempotency checks). MCP servers (`sms`, `knowledge`, `calculator`,
`toolbox`) expose the same tools; the agents call them in-process.

## Tickets and offers

States are in `spec/states.yaml` (new, triaged, awaiting_approval, approved, offered, assigned, scheduled, in_progress,
awaiting_review, closed, escalated, cancelled). `offered` means nobody has accepted yet; `assigned` means an engineer
accepted. A ticket therefore has an engineer name (`engineer_name`) only from `assigned` on; while it is `offered` the API
gives `offered_to` (the engineers asked) instead.

`assignment.first_offer` selects how a job is first offered: `fcfs` (default: to every qualified engineer who is free; the
first to accept gets it, the others are told) or `ranked` (the assignment model picks one). When nobody accepts in time
(1 hour for critical, 24 hours for the rest) the model chooses among the engineers who have not been asked.
A customer who says the fix did not work reopens the job as a new work order (round 2, up to `rework.max_rounds` = 2).

## What a ticket carries to the screens

`Ticket` and `WorkOrder` carry `customer_name` (the person the ticket is for: who raised it, or the customer's sign-off
contact for older tickets), `customer_org` (the company), `site_address` (where the machine stands), the product and serial
number. A visit pack adds `est_hours` (the repair work), `setup_minutes` and, from the engineer's depot to the site,
`travel_km` and `travel_minutes` (settings `visit.setup_minutes`, `visit.travel_speed_kmph`, `visit.road_factor`).

## Learning

A settled job becomes a candidate case. Evidence and safety gates decide whether search may use it; it starts on
probation and becomes active after enough followed successes or quiet days (`learning.min_successes_to_activate`,
`learning.probation_days`). Later outcomes count for or against it. A lead approves fixes on `/lead/knowledge` (tab **Self learning**).

**The 120-day refresh** keeps the knowledge current without deleting anything (`app/modules/learning/recency.py`, `refresh.py`).
A fix is *recent* when a followed success or the lead's approval confirmed it inside `learning.window_days` (120) and it has at
least one followed success (`last_confirmed_at`). Recent fixes are ranked first in "Fixed before", the advice, `similar_cases`, the
fast path and search (a bounded lift of `learning.recency_weight`, 0.25; 0 ignores age); older fixes follow and are still used. The
daily job `learning_refresh` (switched on with `learning.refresh_enabled`, off by default, needs `flags.learning_enabled`) queues
the normal `learn_case` job for closed jobs of the window that never reached learning (at most `learning.refresh_batch`, 50, per
run) and marks an older unconfirmed fix `superseded_by` a newer one for the same fault and model. The lead still approves every
new case. A fix confirmed again loses the mark. Retention (3 months) never touches learned cases, lessons or the knowledge base.
Migration 0021 adds `last_confirmed_at` and `superseded_by` to `app.resolved_cases` and `app.lessons` and fills existing rows.

## Security

| Area | How |
|---|---|
| Sign-in | email or phone and a password (scrypt); optional passkey step (`auth.passkey_mode`); JWT access token 15 minutes, 7-day single-use refresh cookie per tab |
| Roles | customer, engineer, lead (and admin permissions from `app.role_permissions`) |
| Data | row-level security on every table; the app logins are least-privilege (see [RLS.md](RLS.md)) |
| Safety | Content Safety on chat; prompt-injection checks; rate limits (`bot.rate_limit`) |
| Privacy | [PRIVACY.md](PRIVACY.md); retention 3 months (`retention.months`) |
| Production | `APP_PROFILE=production` refuses fake adapters and a missing `JWT_SECRET`; `/docs` is off |

## The three optional adapters

Notifier (Azure email), service system (the real `svc` tables) and vector store (Azure AI Search) are written and
tested against fakes only: [CONNECTIVITY.md](CONNECTIVITY.md) section 17.
