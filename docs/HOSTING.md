# HOSTING: run it on one Azure VM, safely

Target: one Ubuntu 24.04 VM runs the API, the worker and the built frontend (decision D-021: no containers). The database is the Azure PostgreSQL server. The files for the VM are in `deploy/` ([deploy/README.md](../deploy/README.md)): settings example, systemd unit, nginx. First setup: `scripts/server.py first-setup`; every release: `scripts/server.py deploy <tag>`.

## 1. The checklist (tick each before the demo)
| # | Check | How |
|---|---|---|
| 1 | Runs as a normal user, not root or Administrator | create a user `fieldserve` and run both programs as it |
| 2 | Only ports 22 (or RDP 3389, from your IP only) and 443 are open | VM network security group; port 8000 is **not** open to the internet |
| 3 | HTTPS in front of the app | a reverse proxy (Caddy or nginx) or Azure Application Gateway on 443, forwarding to `127.0.0.1:8000` |
| 4 | Production mode | `APP_PROFILE=production`; the app refuses to start with a Fake adapter or no `JWT_SECRET` |
| 5 | Secrets only in the environment | a protected file read by the service (permissions: only the service user), never in the repo; later Azure Key Vault |
| 6 | CORS limited | `CORS_ORIGINS=["https://your-site"]`; if the app serves the frontend itself, no CORS is needed |
| 7 | No API docs in production | already automatic (`/docs` and `/openapi.json` are off) |
| 8 | Security headers on | already automatic |
| 9 | Database logins are least-privilege | `DATABASE_URL` = the `app` login, never admin or migrator |
| 10 | Health check | `GET /health` for the load balancer or a monitor |
| 11 | Logs are kept and hold no secrets or document text | `LOG_LEVEL=INFO`; ship to a file or Azure Monitor |
| 12 | Dependencies are pinned | `uv sync --frozen` (exact versions from `uv.lock`) |
| 13 | Backups | turn on the server's automatic backups; test one restore |
| 14 | The worker runs and restarts | see section 3 |
| 15 | Timers are queued | `scripts/queue_timers.py` every 5 minutes |
| 16 | Budget alert exists | [CONNECTIVITY.md](CONNECTIVITY.md) section 13 |
| 17 | Releases use the deploy task | `scripts/server.py deploy <tag>` (migrates, runs the backfill, restarts, checks health, rolls back) |

## 2. Start the API
```
$env:APP_PROFILE="production"   # plus the other settings, from your protected environment
$env:FRONTEND_DIST="C:\fieldserve\frontend\dist"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Bind to `127.0.0.1` so only the reverse proxy can reach it. The same process serves the built frontend and `/api/v1`.

## 3. Keep it running
- Linux: a `systemd` service for the API and one for the worker (`Restart=always`, `User=fieldserve`, `EnvironmentFile=` the protected file).
- Windows: use a service wrapper such as NSSM, or Task Scheduler "at startup" with restart on failure.
- Worker command: `uv run python -m app.jobs.runner`.

## 4. After a deploy: the 5-minute check
1. `GET /health` is ok.
2. Log in as each role; each sees only its own screens.
3. A lead cannot be reached with a customer token (`403`).
4. Create a test ticket, walk it through [END_TO_END_WORKFLOW.md](END_TO_END_WORKFLOW.md).
5. Open "Fixed before" on a ticket with a fault code: it names an engineer.
6. Look at the logs: no stack trace, no secret.

## 5. Known limits (say them out loud)
- One VM is one point of failure. That is accepted for the MVP.
- Customers sign in with a password (like staff); the passkey step is off unless `auth.passkey_mode` is set.
- Migration 0020 changes tables: take a database backup before the first deploy that contains it.
- The three optional Azure adapters and passkeys on real devices are untested (see [STATUS.md](STATUS.md)).
