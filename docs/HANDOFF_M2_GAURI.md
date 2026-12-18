# HANDOFF to Gauri (M2): parts of your tasks that M1 already built

**Please read before you start 144, 331, 332, 123, 122. Do not build these parts again; review and extend them.**
Written 16 Dec 2026 by M1 (Siddharaj). Code: backend repo, `app/modules/tickets/service.py` (logic) and `router.py` (routes). Tests: `tests/integration/test_ticket_lifecycle.py`, `test_ticket_api.py`.

## What is built (status In Review, tested on a local PostgreSQL)
| Your task | What exists | Where |
|---|---|---|
| **144** approvals (create with due time, approve, reject) | `route_by_cost` creates the draft work order and the approval with a due time by priority (config `approval.timer_minutes_by_priority`). `decide_approval` approves (ticket to `approved`, work order opens) or rejects (ticket `cancelled`). `list_approvals`. Routes `GET /approvals`, `POST /approvals/{id}/decide` are real with `DATABASE_URL`. | `service.py` |
| **144b** re-scope, hold | **Not built.** Only approve and reject. Add them on top of `decide_approval`; a new decision value needs a C1 change. | - |
| **331** review request | `request_review` moves the ticket to `awaiting_review`, sends the in-app notice `review.requested`, queues the `review_deadline` job. | `service.py`, `router.py` |
| **332** no review in 48 h | `close_unreviewed` closes the ticket flagged "no review"; it runs inside the `ticket_timers` job (`scripts/queue_timers.py` queues it). `review`: fixed yes closes, no reopens. | `service.py`, `app/jobs/handlers/` |
| **193** settle | **Not built.** Hook it on the `closed` move. | - |
| **123** Idempotency-Key | **Not built.** My write routes do not enforce it yet. Add it in the foundation (`app/core/idempotency`), not in each route. | - |
| **122** mock service-system REST API | **Not built.** The ticket code reads and writes the `svc.*` tables directly. | - |
| **121** svc schema and seed | Untouched. The lifecycle uses these tables: `svc.tickets`, `work_orders`, `ticket_events`, `engineers`, `engineer_skills`, `depots`, `sites`, `assets`, `customer_contacts`. Keep their column names. | - |

## What you need to do
1. Pull the integration branch, run `uv sync --frozen` and `uv run pytest -q`.
2. Read `service.py` for the functions: `route_by_cost`, `list_approvals`, `decide_approval`, `escalate_overdue_approvals`, `request_review`, `review`, `close_unreviewed`.
3. Review the three contract changes (CC-005 notification kinds, CC-006 job `ticket_timers`, CC-007 webhook path). The webhook should be pointed at `POST /api/v1/webhooks/ticket-created`, signed with `TICKET_WEBHOOK_SECRET`.
4. Build what is marked "Not built". Keep the function names so the routes keep working.

## Facts you may rely on
- No new migration was added; migrations `0001` to `0006` are enough. The next free number is `0007`.
- Three config keys have no default and must be set by the admin: `approval.cost_threshold`, `approval.timer_minutes_by_priority`, `offer.expiry_minutes`.
- Every ticket move goes through `app/modules/tickets/states.py` (reads `spec/states.yaml`). Do not change status with raw SQL.

Branch rule: start from `main`, work on `feature/FSA-<task>-short-name`, one pull request per task, nobody pushes to `main`. Contract changes CC-005, CC-006 and CC-007 are in `team/CONTRACT_LOG.md` and need the consumers named there to approve.
