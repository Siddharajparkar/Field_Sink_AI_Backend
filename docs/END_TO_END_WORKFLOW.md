# How a ticket moves

| # | Who | What happens | Stored in |
|---|---|---|---|
| 1 | Customer | Describes the fault in SERVA's chat, answers questions, adds a photo, confirms | `app.chat_*`, `app.uploads` |
| 2 | Intake agent | Creates the ticket (recording the user who raised it) and queues triage | `svc.tickets`, `svc.ticket_events` (`ticket.created`), `app.jobs` |
| 3 | Triage agent | Safety check, knowledge search, diagnose, estimate, check, priority | `app.agent_runs`, `app.agent_steps`, `app.recommendations` |
| 4a | Router, under the cost limit | Work order and offer: first come first served to every qualified engineer who is free (or one, when `ranked`) | `svc.work_orders`, `app.offers`, events `offer.sent`, `offer.broadcast` |
| 4b | Router, at or over the limit | Draft work order and approval for the lead | `app.approvals` |
| 4c | Cannot decide | The lead sees it and sends it to an engineer | `svc.ticket_events` |
| 5 | Engineer | Accepts (the first to accept gets it; event `offer.taken`, status `assigned`); the visit is scheduled in that engineer's next free slot | `app.offers`, `svc.work_orders` |
| 6 | Engineer | Asks FIXORA, starts the visit, takes notes, confirms the visit log, asks for review | `app.copilot_*`, `app.visit_logs` |
| 7 | Customer | Rates and says whether it is fixed; fixed closes the ticket | `app.reviews` |
| 8 | Settle | Parts, stock, repair history (with the engineer), candidate case | `svc.*`, `svc.work_orders_history`, `app.resolved_cases` |
| 9 | Gates | Evidence and safety; passing cases become searchable | `kb.documents`, `kb.chunks` |
| 10 | Not fixed | Reason saved, advice counted against, a new work order (round 2); after `rework.max_rounds` the lead gets it | `app.resolved_cases`, `svc.work_orders` |

If nobody accepts in time the model offers the job to another engineer; the lead can also reassign at any time.

## What each role sees of the same ticket

| Role | Sees |
|---|---|
| Customer | the ticket, with an Activity of four steps only: **Ticket created**, **Ticket allocation in progress**, **Status: Accepted**, **Status: Scheduled** |
| Engineer | their jobs and jobs offered to them; per job: the customer's person, company and site, repair time, set-up and travel time and distance, FIXORA, "Fixed before" (who fixed this fault before and how), Activity (without the broadcast and taken lines; one "offered" line) |
| Lead | the board by state (the offered state is titled **Allocation in progress**); each card shows the person, the company, the site and either the engineer who accepted or who it is offered to; the ticket page with the full timeline; **Knowledge, Self learning** tab: the learning pipeline with live counts, a **Staying up to date** card (recent, older and replaced fixes; what the last daily check found), the fixes and lessons waiting for approval (approve or reject), the learned fixes with worked and failed counts, the fast path, where FIXORA's answers come from, and what each state means |

"Fixed before" shows the engineer of each earlier repair. A repair whose engineer cannot be found shows "Engineer not
detected"; the seed data and the backfill (see [SETUP.md](SETUP.md)) name all 300 earlier repairs.

Lead, engineer and customer screens read the same rows. Notices are rows of `app.notifications`.
