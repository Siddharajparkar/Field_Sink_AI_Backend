# END_TO_END_WORKFLOW: one job from the first message to the closed ticket

Use this to understand the product and to test it step by step. Each step says **who**, **what happens**, **which call**, and **is it real today** (R = real with `DATABASE_URL`, F = fixed answer, N = not built yet).

```
Customer ──chat──> ticket (new) ──triage──> triaged ──cost?──┬─ under threshold ─> offered
                                                              └─ at/over ─> awaiting_approval ─lead─> approved ─> offered
offered ──engineer accepts──> assigned ──system──> scheduled ──engineer starts──> in_progress
in_progress ──engineer: notes, log, request review──> awaiting_review
awaiting_review ──customer: fixed yes──> closed        (no review in time: closed, flagged "no review")
awaiting_review ──customer: fixed no──> in_progress (reopened)
any wait that runs out (approval late, offer refused 3 times) ──> escalated ──lead──> offered / approved / cancelled
```

| # | Who | What happens | Call | Today |
|---|---|---|---|---|
| 1 | Customer | Signs in with the registered phone and email | `POST /auth/login` | R |
| 2 | Customer | Chats about the fault, may send a photo | `POST /chat/threads`, `.../messages`, `POST /uploads` | chat F, photo R |
| 3 | Service system or chat | A ticket is created (`new`) and the webhook fires | `POST /webhooks/ticket-created` | webhook R, chat-to-ticket N (311) |
| 4 | System | Triage: find the fault, estimate cost and hours, set priority, move to `triaged` | worker job `triage_ticket` | N (172, 173, 175, 725). The rules and tables are ready: `service.triage`, `service.route_by_cost` |
| 5 | System | Cost under the threshold: work order open, offer sent. At or over: draft work order and an approval with a due time; the lead gets a notice | `service.route_by_cost` | R |
| 6 | Lead | Approves or rejects (reject cancels) | `GET /approvals`, `POST /approvals/{id}/decide` | R |
| 7 | System | Picks the engineer: valid certificate for the model, fewest open jobs, nearest depot. Offer lasts `offer.expiry_minutes` | `service.make_offer` | R |
| 8 | Engineer | Accepts or refuses (with a reason). A refusal or timeout passes the offer on. After the third, the ticket is escalated and the lead gets a notice | `POST /engineer/offers/{id}/accept` or `/reject` | R |
| 9 | Engineer | Sees the job and the visit pack, starts the visit | `GET /engineer/jobs`, `GET /engineer/jobs/{id}/visit-pack`, `POST /engineer/jobs/{id}/start` | jobs and start R, visit pack F |
| 10 | Engineer | Asks the Copilot about the repair, with citations | `POST /copilot/sessions`, `.../messages`, `.../stream` | F (185, 186) |
| 11 | Engineer | Finish: notes, draft log, edit and confirm, request the review | `POST /jobs/{id}/notes`, `/draft-log`, `/confirm-log`, `/request-review` | R (the draft is a plain tidy-up of the notes, the model draft is task 191) |
| 12 | Customer | Gets the notice, rates 1 to 5, writes a review, says fixed yes or no | `GET /notifications`, `POST /jobs/{id}/review` | R |
| 13 | System | Timers: late approval escalates, unanswered offer passes on, no review in time closes the job | job `ticket_timers` (`scripts/queue_timers.py`) | R |
| 14 | Engineer | If the fix did not work: reports why | `POST /jobs/{id}/fix-failed` | R |
| 15 | System | A closed job becomes a candidate knowledge entry after automatic gates | jobs `settle_work_order`, `learn_case`, `reflect_failure` | partly built (560 to 565, 194b, 624 to 633 are In Review or In Progress) |
| 16 | Lead | Watches the board, the timeline, exceptions, audit and undo | `GET /lead/board`, `/tickets/{id}/timeline`, `/lead/exceptions`, `/audit` | board and timeline R, exceptions and audit F |

## Test it yourself (local, no Azure)
1. Start Postgres-backed tests: `uv run pytest -q tests/integration/test_ticket_lifecycle.py tests/integration/test_ticket_api.py` (Python 3.11 or 3.12; they start their own throwaway database). They walk steps 5 to 14.
2. To click through it yourself, use a local PostgreSQL, run `uv run python scripts/db_init.py` and `uv run alembic upgrade head`, load the seed (`scripts/seed`), set the three admin config values (`docs/AZURE_CONNECT.md` step 7), start the API and the worker, and call the endpoints with `dev-login` tokens (`docs/SETUP.md` section 7).
3. Read a ticket's story: `GET /tickets/{id}/timeline` lists every move with who made it.

## Rules the code enforces (so you can trust them)
- A move that the state file does not allow, or that the wrong role tries, is refused with `409`.
- A customer sees only their own tickets (row-level security). An engineer sees only their own jobs.
- The engineer cannot touch another engineer's work order. A customer cannot review another customer's job (`403`).
- No raw errors reach the user. Notices go only to people with an active account.
