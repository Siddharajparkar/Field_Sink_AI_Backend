# FieldServe AI: backend

A field-service and work-order system. A customer reports a fault in chat; agents create the ticket, diagnose and
estimate it, route it to an engineer or the lead, help the engineer with cited answers, close the job and learn from it.
Everything is stored in PostgreSQL. The AI services are stand-ins (fake adapters) until Azure is connected; with Azure connected they are the real ones (see docs/CONNECTIVITY.md).

## Run it

```powershell
uv sync
uv run python -m app
```

This prepares the database (built in, or your own when `ADMIN_DATABASE_URL` is set), loads the data on the first run,
prints the sign-in details and starts the API on http://localhost:8000. Running it again duplicates and wipes nothing, and it fills in what a newer release stores (see [docs/SETUP.md](docs/SETUP.md) section 4).
The full walk-through, including pgAdmin and a phone, is in [OFFICE_SETUP_GUIDE.md](OFFICE_SETUP_GUIDE.md).

| Setting in `.env` | Effect |
|---|---|
| none | built-in PostgreSQL, generated passwords (the staff password is printed at each start) |
| `ADMIN_DATABASE_URL` and the names in `.env.example` | your own PostgreSQL with pgvector |
| `SEED_DEMO_PASSWORD` | the staff password you choose |
| `CORPUS_DIR` | also loads those documents through the ingestion repository next to this one |

## The agents

| Agent | Steps | What it writes |
|---|---|---|
| Intake (the customer's SERVA) | understand, decide | chat messages, the ticket |
| Triage | diagnose (rules, knowledge search, then model), estimate, check | priority, fault, recommendation, work order, offer or approval |
| Copilot (the engineer's FIXORA; the code and the `/copilot/...` paths keep this name) | compose, verify | questions, cited answers, proposed actions |
| Finish and settle | draft_log, settle | visit log, parts and stock, repair history, candidate case |

Agents never call each other. Each hands over through the database: rows, ticket events and the job queue (`app.jobs`).
A settled job becomes a candidate case; the automatic gates decide whether search may use it, and later outcomes
count for or against it.

## Sign-in and permissions

| | How it works |
|---|---|
| Sign-in (every role) | **Email or phone number** and a password (scrypt hash in `app.users`). Customers are seeded with the demo password (`SEED_DEMO_PASSWORD`) |
| Passkey step | `auth.passkey_mode` is `off` (default), `optional` or `required`. With `required` each person registers a passkey on the first sign-in; a lead can reset it (`DELETE /admin/users/{id}/passkeys`) |
| Session | Signed access token (JWT, HS256, 15 minutes) in the `Authorization` header; 7-day refresh token in an httpOnly cookie, single use, stored in the database |
| Lockout | 5 failed attempts lock that email or phone for 15 minutes (counted per process) |
| Authorization | Every route lists the roles that may call it; admin routes also check a permission from `app.role_permissions`; row-level security limits which rows each role sees |
| `dev-login` | Gives any role without a password. Exists only when `APP_PROFILE` is not `production` |

Not Microsoft Entra ID: identity is the application's own user table.

## Assignment, first come first served

A new job is first offered by the setting `assignment.first_offer`:

| Value | What happens |
|---|---|
| `fcfs` (default) | The job goes to **every qualified engineer who is free** (certificate valid, a free slot). It stays on all their boards. The first to accept gets it exclusively: the others are told (`job_taken`) and a late accept answers 409. Nothing is booked until someone accepts, and then it is that engineer's own next free slot. |
| `ranked` | The assignment model chooses one engineer, as before. |

With one qualified engineer the offer is direct either way. When nobody accepts in time, the model chooses among the engineers who
did not say no (`ranked`, with the same context as before); when it has no confident choice, or nobody is left, the ticket goes to the
service lead. The lead can still reassign by hand at any time. Tests: `tests/integration/test_fcfs.py` (including four engineers
accepting at the same moment).

## What is kept, and for how long

The job `retention` runs once a day (and when the server starts with `RUN_WORKER=true`). With `retention.months` = 3 it deletes
closed or cancelled tickets that had no activity for 3 months, with their work orders, visits, offers, approvals, photos (and the
files), photo readings, AI runs, chats, FIXORA conversations and timeline; chats and conversations that never became a ticket;
notifications, expired sign-in tokens and finished background jobs. It never deletes open tickets, the audit log (only the
change-log copies of the deleted records), the knowledge base, learned cases and lessons, the repair history the learning reads,
users, passkeys or consents. Tests: `tests/integration/test_retention.py`.

## The Azure adapters

| Port | Adapter | Select with | Needs |
|---|---|---|---|
| `llm`, `embedder` | `azure` | `ADAPTERS__LLM=azure`, `ADAPTERS__EMBEDDER=azure` | Azure OpenAI / Foundry endpoint and key |
| `guard` | `azure` | `ADAPTERS__GUARD=azure` | Azure AI Content Safety endpoint and key |
| `vision` | `azure` | `ADAPTERS__VISION=azure` | Azure AI Vision endpoint and key |
| `blobstore` | `azure` | `ADAPTERS__BLOBSTORE=azure` | Storage account connection string (or Entra ID) |
| `notifier` | `azure` | `ADAPTERS__NOTIFIER=azure` | Azure Communication Services: `AZURE_COMMUNICATION_CONNECTION_STRING`, `AZURE_EMAIL_SENDER`. The bell keeps working; each notice is also emailed to the user's address |
| `service_system` | `azure` | `ADAPTERS__SERVICE_SYSTEM=azure` | Nothing extra: reads and writes the `svc` tables of the database in `DATABASE_URL` (Azure Database for PostgreSQL) |
| `vectorstore` | `azure` | `ADAPTERS__VECTORSTORE=azure` | Azure AI Search: `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_KEY`; run `python -m scripts.search_index` once. The default stays `pgvector` |

`scripts/run_local_azure.py` reads the keys from Key Vault into memory (nothing is written to disk) and starts the backend only
when `scripts/azure_check.py` passes for chat, embeddings, content safety, vision and blob storage. The three newer adapters are
optional and are switched on the same way, with the variables above.

## Test it

```powershell
uv run ruff check .
uv run pytest -q
```

Database tests start their own throwaway PostgreSQL. Tests use the fake model and made-up data.

## Where things are, and how to add things
| Folder | What | Who may change it |
|---|---|---|
| `app/core`, `app/providers`, `app/db`, `app/main.py`, `app/jobs/runner.py`, `app/jobs/registry.py` | **Foundation** (plumbing). List: `docs/FOUNDATION.md` | M1 only |
| `app/modules/<name>/` | **Domain**: one folder per module, each with a README and its owner | the owner (`.github/CODEOWNERS`) |
| `contracts/`, `spec/`, `config/`, `fixtures/`, `prompts/` | The agreements (C1 to C9) and shared data | owners; contract rule in section 12 |
| `team/` | `SSOT.md` (status board), `CHANGELOG.md`, `CONTRACT_LOG.md`, `DECISIONS.md` | everyone edits only their own rows |
| `tests/` | `unit`, `integration`, `contract`, `graphs`, `drills` | everyone |
| `docs/plan/` | The plan, the five personal guides, `dev.md`, the folder structure | M1 |

Add things **without editing foundation files**:
| To add | Do |
|---|---|
| Endpoint or module | Add the endpoint to `contracts/openapi/fieldserve.v1.yaml` first (contract pull request), then a route in `app/modules/<name>/router.py` with `dependencies=guard("<operationId>")` |
| Config value | One entry in `config/registry.yaml` |
| Outside service | One file `app/providers/<port>/<name>.py` and `ADAPTERS__<PORT>=<name>` |
| Graph | A folder under `app/modules/agents/graphs/` and one line in `app/modules/agents/registry.py` |
| MCP server | A folder under `app/modules/mcp/servers/` and one line in `app/modules/mcp/registry.py` |
| Job type | A handler file in `app/jobs/handlers/` and one entry in `contracts/jobs.yaml` |
| Table | A new migration file at the end of the chain. Never edit an earlier one |
The full table with the test for each is in `docs/plan/dev.md`, section 5.

---

## Your working day
Times: stand-up **09:30**, pull `main` **09:40** and **13:30**, merge window closes **18:00**, end-of-day update **18:30**, M1 posts `MAIN GREEN` or `MAIN RED` at **18:45**.

**One task from start to finish** (task numbers and "done when" checks are in your guide):
```
git checkout main
git pull
git checkout -b feature/FSA-123-short-name        # one branch per task
# ... write the code in YOUR folder, with a test ...
uv run ruff check .
uv run pytest -q
git add <your files>
git commit -m "FSA-123: what changed"
git push -u origin feature/FSA-123-short-name
```
Open a pull request with the template. **One teammate who is not you must approve it** (answer within 2 hours). Merge it, then:
1. Add your own row to `team/CHANGELOG.md` (only your row, at the end).
2. Set the task to Done in `team/SSOT.md` section 6.
3. If someone is waiting for it, post: `HANDOVER FSA-123 merged. Use: <one line>. Contract change: none.` They answer `GOT IT` or `PROBLEM <what>`.

**Stuck?** Within 30 minutes post `BLOCKED FSA-<n> by <who>. I need <what> by <time>.` Meanwhile use fixtures or mock mode, or take the next task. Never wait idle.

---

## Documents

| File | For |
|---|---|
| [docs/README.md](docs/README.md) | The index of all current documents |
| [docs/SETUP.md](docs/SETUP.md) | Install, start, re-run and update (laptop and VM) |
| [docs/CONNECTIVITY.md](docs/CONNECTIVITY.md) | Connecting the Azure services |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | The parts and how they fit |
| [docs/END_TO_END_WORKFLOW.md](docs/END_TO_END_WORKFLOW.md) | How a ticket moves, and what each role sees |
| [docs/FRONTEND_INTEGRATION.md](docs/FRONTEND_INTEGRATION.md) | Building a screen against the API |
| [docs/TESTING.md](docs/TESTING.md) | Every test and the real-Azure checks |
| [docs/HOSTING.md](docs/HOSTING.md) | One Azure VM |
| [docs/STATUS.md](docs/STATUS.md) | What works and what is open |
| [OFFICE_SETUP_GUIDE.md](OFFICE_SETUP_GUIDE.md) | The long laptop walk-through (pgAdmin, phone, proxy) |
| [docs/plan/](docs/plan/README.md) | Master plan and team guides (the plan, not the current state) |
| [team/DECISIONS.md](team/DECISIONS.md), [team/CONTRACT_LOG.md](team/CONTRACT_LOG.md) | Why, and what changed in the contracts |

## Rules for everybody
- **One owner per folder.** Need a change in someone else's folder: open a pull request and ask the owner.
- **Foundation paths** . **Contracts** change only by their own pull request: announce `CONTRACT CHANGE <ID>: what, why, who is affected` first, merge the contract before the code, and update both sides within one working day.
- **Shared database:** a new migration goes at the end of the chain; apply it only from an up-to-date `main`, then post `MIGRATED <revision>`. Never delete what you did not create. Test rows start with `[T-<your initials>]`.
- **A new package** (`pyproject.toml`, `package.json`) needs M1's approval and a row in `team/DECISIONS.md`.
- **No shell scripts** (`.sh`, `.bat`, `.ps1`, Makefile). Python or Node programs only. In workflow files: one tool call per `run` line.
- **Vectors and full-text search use PostgreSQL with pgvector. No OTP, SMS or email-delivery login; staff use email and password.** No hard-coded business numbers or messages: use `config/registry.yaml`. Mocks only in dev: the production profile refuses them.
- **Never commit** secrets, `.env`, keys, or real customer, phone or email data. Ask M1 privately for any real value.
- Never force-push `main`. Every pull request needs one approval from someone who is not the author.
