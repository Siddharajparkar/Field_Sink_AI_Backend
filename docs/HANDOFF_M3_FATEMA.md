# HANDOFF to Fatema (M3): what M1 built from your list, and what is left

**Do not rebuild the "built" rows. Build on them.** Written 16 Dec 2026 by M1. All code is in the backend repo under `app/modules/tickets/`, `app/jobs/handlers/`, `app/core/security_headers.py`. Status of every row is **In Review**: written and tested locally, not merged, never run on Azure.

## Built (use these functions; do not write new SQL)
| Your task | What exists | Function or file |
|---|---|---|
| **170** states and engine | Engine over `spec/states.yaml`: `move`, `next_states`, `can_move`, `check_spec` (finds dead ends and unreachable states). 7 tests. | `tickets/states.py` |
| **176** assign_engineer rule | Valid certificate for the model, then fewest open jobs, then nearest depot. | `rank_engineers`, `candidates_for` |
| **176b** approval timers | Due time by priority; late approval escalates; lead notified. | `approval_due`, `escalate_overdue_approvals` |
| **177** threshold_router | Under the threshold: work order opens and an offer goes out. At or over: draft work order and an approval. | `route_by_cost` |
| **323** offers | Accept, reject with reason, timeout (config), pass to the next engineer, escalate after 3. | `make_offer`, `accept_offer`, `reject_offer`, `expire_offers` |
| **192** confirm log | The engineer edits and confirms the structured log. | `save_notes`, `draft_log`, `confirm_log` |
| **622** failure capture | Reason required; stored as ticket event `fix.failed`. | `report_fix_failed` |
| **117 / 341** notices (partly) | Notices for approval needed, escalation, job assigned, ticket done, review requested. Pass a `notify` function (the router and the timers job pass the real notifier). | `tell_role`, `tell_customer` |
| **124** webhook | Signature check and the route `POST /api/v1/webhooks/ticket-created`, queues `triage_ticket`. The `triage_ticket` handler itself is still a stub. | `tickets/webhook.py`, `router.py` |
| **118** timeline (partly) | Ticket events in order. Not yet merged with chat, agent steps and audit by trace id. | `timeline` |
| **191** structure notes (partly) | A plain tidy-up of the notes, no model. Replace `structure_notes` with the model-written draft. | `structure_notes` |
| **175b** policy (partly) | Only `approval_due`. Priority with the customer safety flag is not built. | `approval_due` |

## Left for you (needs a real model, so M1 did not fake it)
Intake and Triage graphs (172, 173, 311 to 313), estimate and checker (175, 725), Copilot (185 to 187, 181, 184), failure learning prompts (629), data-driven wiring (692, 693), graph tests with the Fake model (581), availability calendar (321), candidate scoring (322), outbox (118b), safety (665 to 669).
Where your graphs plug in: Triage calls `service.triage(engine, ticket_id, fault_id, priority)`, then `service.route_by_cost(...)`, then `service.make_offer(...)`. The `triage_ticket` job handler (`app/jobs/handlers/triage_ticket.py`) is yours to fill.

## Rules to keep
- Agents never write SQL; they call these functions.
- Change a ticket state only through `states.move` (the service does it for you).
- No shell scripts; Python programs only. No secrets in files.

Branch rule: start from `main`, work on `feature/FSA-<task>-short-name`, one pull request per task, nobody pushes to `main`. Contract changes CC-005, CC-006 and CC-007 are in `team/CONTRACT_LOG.md` and need the consumers named there to approve.
