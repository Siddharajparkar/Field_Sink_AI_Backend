# FieldServe AI: backend

A field-service and work-order system. A customer reports a fault in chat; agents create the ticket, diagnose and
estimate it, route it to an engineer or the lead, help the engineer with cited answers, close the job and learn from it.
Everything is stored in PostgreSQL. The AI services are stand-ins until Azure is connected.

## Run it

```powershell
uv sync
uv run python -m app
```

This prepares the database (built in, or your own when `ADMIN_DATABASE_URL` is set), loads the data on the first run,
prints the sign-in details and starts the API on http://localhost:8000. Running it again duplicates and wipes nothing.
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
| Intake | understand, decide | chat messages, the ticket |
| Triage | diagnose (rules, knowledge search, then model), estimate, check | priority, fault, recommendation, work order, offer or approval |
| Copilot | compose, verify | questions, cited answers, proposed actions |
| Finish and settle | draft_log, settle | visit log, parts and stock, repair history, candidate case |

Agents never call each other. Each hands over through the database: rows, ticket events and the job queue (`app.jobs`).
A settled job becomes a candidate case; the automatic gates decide whether search may use it, and later outcomes
count for or against it.

## Sign-in and permissions

| | How it works |
|---|---|
| Customer sign-in | Registered **phone and email** together. No password and no code (decision D-023) |
| Lead and engineer sign-in | Email and password (scrypt hash in `app.users`) |
| Session | Signed access token (JWT, HS256, 15 minutes) in the `Authorization` header; 7-day refresh token in an httpOnly cookie, single use, stored in the database |
| Lockout | 5 failed attempts lock that email for 15 minutes (counted per process) |
| Authorization | Every route lists the roles that may call it; admin routes also check a permission from `app.role_permissions`; row-level security limits which rows each role sees |
| `dev-login` | Gives any role without a password. Exists only when `APP_PROFILE` is not `production` |

Not Microsoft Entra ID: identity is the application's own user table.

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
| [OFFICE_SETUP_GUIDE.md](OFFICE_SETUP_GUIDE.md) | Setting up a laptop end to end |
| [docs/STATUS.md](docs/STATUS.md) | What is done and what remains |
| [docs/END_TO_END_WORKFLOW.md](docs/END_TO_END_WORKFLOW.md) | How a ticket moves |
| [docs/AZURE_CONNECT.md](docs/AZURE_CONNECT.md) | Connecting the Azure services |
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
