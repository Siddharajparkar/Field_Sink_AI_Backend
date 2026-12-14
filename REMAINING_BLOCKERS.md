# Remaining Blockers

## Runtime / verification

1. Project runtime is Python 3.12; current environment is CPython 3.13 and locked `pgserver==0.1.4` is not compatible. Network package downloads timed out.
2. `psycopg`, LangGraph, Ruff and OpenAPI validator are unavailable; PostgreSQL is not running.
3. Full pytest collection fails before tests start due missing `psycopg`. No DB/migration/seed/API/MCP/graph/CI pass is claimed.

## Active M2 tasks

- **121:** 300 supplied work orders are history rows, not 300 live `svc.work_orders`; no DB seed run or rollback/idempotency verification.
- **122/123:** C1 proposal is not canonical/approved; PostgreSQL API and concurrency tests pending.
- **113 legacy auth gap:** finalized guide says old Task 113 was done, but current C1 v2.0 requires customer phone+email and staff email+password; source `/auth/login` is a 401 stub and old OTP routes remain. Refresh rotation/revocation and lockout are absent.
- **331/332:** final D-023 requires in-app review with no OTP; current tickets router still has OTP sign-off paths and no persisted review/48-hour close/reopen flow. M3 owns `tickets/` and `jobs/`; coordinate changes.
- **141–144:** Tool Gateway, central inverse registry, undo and persisted approval lifecycle incomplete.
- **193:** settle handler is a logging stub.
- **391/392:** Task 171 handoff integrated, but M2 MCP client allow-lists/acting-as tokens and live SMS-MCP/Tool Gateway are incomplete.
- **690/691:** config scopes/CLI and full migration of business values incomplete; retain owner-controlled TODOs.
- **724, 722, 726, 635:** calculator, RLS, SPA hosting/CI artifact, and duplicate threshold calibration are not implemented or depend on upstream owners.
- **158b/158c, 620/626/627/701/623/684/646/656:** persona/eval, policy/learning, privacy and proof flows incomplete or waiting on M1/M3/M5.
- **001/362/604/103/352/353:** Foundry/pgvector, Entra, deployment, CI/CD, load and security review require external resources or owner work.

## Legacy tasks

- 102 Dockerfile is dropped by the finalized guide (no containers).
- 392a and 613 are marked already done in the finalized guide; current stub/schema exists for 392a, but tests not run; a signed 613 design artifact was not found.
- 361 OTP provider is removed from scope by D-023.

## Approvals

- M1/M4 approval for C1 proposal and C1 v2.0 route alignment.
- M3 review of Task 171 handoff integration and any tickets/jobs route changes.
- M5 review of integrated seed fixtures and any image/deployment dependencies.
- Teammate review/merge required before any task is marked Done in SSOT.
