# How a ticket moves

| # | Who | What happens | Stored in |
|---|---|---|---|
| 1 | Customer | Describes the fault in chat, answers questions, adds a photo, confirms | `app.chat_*`, `app.uploads` |
| 2 | Intake agent | Creates the ticket through the Tool Gateway and queues `triage_ticket` | `svc.tickets`, `app.ticket_events`, `app.jobs` |
| 3 | Triage agent | Safety check, knowledge search, diagnose, estimate, check, priority | `app.agent_runs`, `app.agent_steps`, `app.recommendations` |
| 4a | Router, under the limit | Work order and offer to the best engineer | `svc.work_orders`, `app.offers` |
| 4b | Router, at or over | Draft work order and approval for the lead | `app.approvals` |
| 4c | Cannot decide | Lead sees it and sends it to an engineer | `app.ticket_events` |
| 5 | Engineer | Accepts; asks the Copilot; confirms "Start the visit" | `app.copilot_*`, `app.action_proposals` |
| 6 | Engineer | Notes, draft log, edit, confirm, ask for review | `app.visit_logs` |
| 7 | Customer | Rates and says whether it is fixed; the ticket closes | `app.reviews` |
| 8 | Settle | Parts, stock, repair history; candidate case; outcome recorded | `svc.*`, `app.resolved_cases`, `app.recommendation_outcomes` |
| 9 | Gates | Evidence and safety; passing cases become searchable | `kb.documents`, `kb.chunks` |
| 10 | Failure | "Fix did not work" saves the reason and counts against the advice that was followed | `app.resolved_cases` |

Lead, engineer and customer screens read the same rows. Notices are rows of `app.notifications`.
