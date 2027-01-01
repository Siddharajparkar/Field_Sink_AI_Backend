# 05 Backend Tickets and Dispatch
## 1. Purpose, in simple words
A **ticket** is one customer problem. This module (`app/modules/tickets/`) moves a ticket from "new" to "closed": it records the problem, asks the lead to approve big costs, **offers the job to engineers**, tracks the visit, asks the customer for a review, and reopens the ticket if the fix did not work. It also feeds the lead's board, metrics and reports. The AI pieces that help (triage, assignment model, finish and settle) live in `app/modules/agents/` and are described in their own PDFs; this PDF covers the business flow and the database logic around them.

Main files: `service.py` (1,439 lines, all business rules), `router.py` (about 45 endpoints), `states.py` plus `spec/states.yaml` (the state machine), `schedule.py`, `rework.py`, `settle.py`, `proof.py`, `service_level.py`, `reports.py`, `analytics.py`, `webhook.py`, and the job handlers in `app/jobs/handlers/`.

## 2. Architecture diagram: the ticket states
```mermaid
stateDiagram-v2
  [*] --> new
  new --> triaged: triage job
  triaged --> awaiting_approval: cost at or over threshold
  triaged --> offered: cost under threshold
  triaged --> escalated: cannot diagnose or estimate
  awaiting_approval --> approved: lead approves
  approved --> offered
  offered --> assigned: engineer accepts
  assigned --> scheduled
  scheduled --> in_progress: engineer starts
  in_progress --> awaiting_review: finish, proof, review request
  awaiting_review --> closed: customer says fixed, or deadline passes
  awaiting_review --> triaged: not fixed (next round)
  awaiting_review --> escalated: too many rounds
  offered --> escalated: no one can be offered
  escalated --> offered: lead
  closed --> [*]
```
The rules (`spec/states.yaml`, contract C4) list every allowed move and who may make it (customer, engineer, lead, system). `states.py` refuses any other move.

## 3. Sub-modules, workflows and features
| Feature | Code | Behaviour |
|---|---|---|
| Create ticket | `service.create_ticket` | Locks per customer (`pg_advisory_xact_lock`), enforces `tickets.max_open_per_customer` (10) and `tickets.max_open_per_fault` (1), adds the product line and serial to the description, writes event `ticket.created` |
| Triage | `agents/triage.py`, job `triage_ticket` | See the agents PDF. Result: priority, fault, estimate, parts; then `route_by_cost` |
| Cost routing | `service.route_by_cost` | Estimate under `approval.cost_threshold`: work order `open` and ticket `offered`. At or over: work order `draft`, `app.approvals` row with a due time from `approval.timer_minutes_by_priority`, ticket `awaiting_approval`, lead notified |
| Approvals | `decide_approval`, `escalate_overdue_approvals` | Lead approves or rejects; late approvals escalate along `approval.escalation_chain` |
| Offers | `make_offer`, `_broadcast`, `accept_offer`, `reject_offer`, `expire_offers`, `remind_offers` | First offer mode `assignment.first_offer`: **fcfs** (to every qualified free engineer; the first accept wins, others get "taken") or **ranked** (the assignment model picks one) |
| Eligibility | `candidates_for`, `schedule.py` | Engineers with a free slot in the next `assignment.days_ahead` days, valid certificates (model and special), distance from depot, open jobs, experience, declines and expiries in 30 days |
| Hand back, hold | `hand_back`, `hold_job`, `resume_job` | Reasons come from `decline.categories` and `hold.categories` |
| Lead reassign | `lead_reassign`, `eligible_engineers` | Lead moves a job; history in `reassignment_history` |
| Visit | `start_job`, `save_notes`, `draft_log`, `confirm_log` | Notes become a structured log (summary, root cause, fix steps, parts, hours) the engineer confirms |
| Proof | `proof.py` | After photo and machine serial or QR check before finishing (`proof.*` settings); photo checks in `images/checks.py` |
| Review | `request_review`, `review`, `close_unreviewed` | Customer gives stars, text and fixed yes or no; `review.deadline_hours` (48) closes it "no review" |
| Rework | `rework.py`, job `rework_ticket` | "Not fixed" opens a new work order (round + 1) up to `rework.max_rounds` (2), then the lead |
| Settle | `settle.py`, job `settle_work_order` | Parts, stock and repair history written once; outcome and learning queued |
| Lead screens | `reports.py`, `analytics.py`, `board`, `list_exceptions` | Counted from the database when asked |
| Webhook | `webhook.py` | HMAC-signed `ticket.created` (header `X-FieldServe-Signature`, timestamp max 300 s) queues `triage_ticket`. **The URL route exists in `router.py` (`/webhooks/ticket-created`)** |

## 4. Step by step: input to output
```mermaid
flowchart TD
  C[Customer chat or webhook] --> T[ticket new]
  T --> J1[job triage_ticket]
  J1 --> R{est_cost >= threshold?}
  R -->|yes| AP[approval for lead]
  AP --> OF
  R -->|no| OF[offer to engineers]
  OF --> AC[engineer accepts: assigned, scheduled]
  AC --> V[visit: start, notes, log, proof]
  V --> RV[request review, 48 h]
  RV --> CL{fixed?}
  CL -->|yes| ST[settle: parts, stock, history]
  CL -->|no| RW[rework round]
  ST --> LR[learn_case, outcome]
```
1. **Create.** `create_ticket` stores the ticket as `new` and the event `ticket.created`; a job `triage_ticket` is queued.
2. **Triage** runs the Triage graph, then calls `route_by_cost`.
3. **Offer.** `make_offer` takes a booking lock, builds eligible candidates, writes `app.offers` rows (status `pending`, `expires_at` from `offer.expiry_minutes_by_priority`: 60 minutes for critical, 1,440 for the rest) and notifies the engineers.
4. **Accept.** `accept_offer` locks the work order `FOR UPDATE`, re-checks free time, sets `scheduled_at`, marks other offers `withdrawn` ("taken by another engineer") and moves the ticket `assigned` then `scheduled`.
5. **Timers.** Job `ticket_timers` (every minute) escalates late approvals, expires unanswered offers (the next engineer is queued through `assign_engineer`), sends reminders (`offer.reminder_minutes_before`, 30), closes unreviewed jobs, promotes learned cases and checks the fast-path breaker.
6. **Visit and finish.** Start, notes, draft log (Finish-and-Settle graph), confirm, proof checks, request review.
7. **Review.** Fixed: `closed`, lead notified, `settle_work_order` queued. Not fixed: next round or lead.

## 5. Code walkthrough: key data
- Tables: `svc.tickets`, `svc.work_orders` (`status` draft, open, offered... closed, reworked; `round`, `reopened_from_wo_id`, `scheduled_at`), `svc.ticket_events` (the timeline: `ticket.created`, `status.<state>`, `offer.*`, `estimate.parts`, `proof.flag`, `asset.verified`, `fix.failed`, `work_order.settled`, `learning.decision`), `app.offers`, `app.approvals`, `app.visits`, `app.visit_logs`, `app.rework_rounds`, `svc.work_orders_history`.
- `_move` writes a status event and updates the ticket in one transaction after locking it (`_lock_ticket`); state rules are checked in `states.py`.
- Notifications: `tell_role`, `tell_engineer`, `tell_customer` call a `notify` callback that the job handler supplies.

## 6. Configuration and settings
| Key | Default | Purpose | If wrong |
|---|---|---|---|
| `approval.cost_threshold` | none (demo 100000) | cost that needs approval | unset: triage cannot route by cost |
| `approval.timer_minutes_by_priority` | none (demo 15, 60, 240, 480) | due time of an approval | unset: approvals have no clock |
| `offer.expiry_minutes_by_priority` | critical 60, others 1440 | how long an offer stays open | too short: jobs bounce to the lead |
| `offer.reminder_minutes_before` | 30 | reminder before expiry (0 none) | |
| `assignment.first_offer` | fcfs | fcfs or ranked | any other text is refused (`Conflict`) so a typo cannot switch the mode silently |
| `assignment.max_offers` | 3 | engineers asked before the lead | |
| `assignment.days_ahead`, `shift_start`, `shift_end`, `timezone_offset`, `default_job_hours`, `ai_max_retries` | 7, 09:00, 18:00, +05:30, 2, 2 | scheduling window and model retries | no free slot: job is escalated |
| `tickets.max_open_per_customer`, `max_open_per_fault` | 10, 1 | duplicate and flood guard | |
| `priority.high_hours_left`, `urgent_hours_left` | 8, 2 | priority from the contract response time | |
| `review.deadline_hours` | 48 | auto close | |
| `rework.max_rounds`, `rework.context_chars` | 2, 1800 | reopening limit and context size | 0 sends every "not fixed" to the lead |
| `proof.*` | after photo and asset check required | finish rules | |
| `hold.categories`, `decline.categories` | lists | reasons shown to engineers | |
| `jobs.stale_minutes` | 30 | a running job older than this is run again | |

## 7. Edge cases
| Problem | Solution | Where |
|---|---|---|
| Two engineers accept at the same time | Work order row lock, then one `accepted`; others `withdrawn` with reason "taken" and a clear 409 | `accept_offer`, unique index `ux_offers_one_accepted` (migration 0020) |
| Slot taken between offer and accept | Free slot is looked up again at accept time | `accept_offer` |
| Two reports of the same fault at once | Per-customer advisory lock and open-ticket limits | `create_ticket` |
| Nobody eligible or all declined | Ticket `escalated`, lead notified | `make_offer` end |
| Critical job outside shift hours | Still offered; lead gets a notice | `make_offer` |
| Customer never reviews | Closed after 48 h, flagged `no review` | `close_unreviewed` |
| Customer says not fixed again and again | After `rework.max_rounds` the ticket goes to the lead | `rework.open_next` |
| Settle run twice | `history_id = hist-<wo_id>` with `ON CONFLICT DO NOTHING`; stock changes only when a row was added | `settle.py` |
| Engineer scans the wrong machine | Event `proof.flag` and a conflict error | `proof.verify_asset` |
| Webhook replay or forged call | HMAC plus 300 s timestamp window | `webhook.verify` |
