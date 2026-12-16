# M5 Deepali: decisions for Customer Intake

Tasks 302, 303, 304, 311 and 314. One row per decision.
"Decided by M5" means Deepali said it. "Proposed" means it was chosen while building and Deepali has not confirmed it yet.

## 1. Scope and ways of working

| ID | Date | Task | Decision | Why | Decided by | Reference |
|---|---|---|---|---|---|---|
| M5-001 | 15 Dec 2026 | 311, 314, 302, 303, 304 | Build the whole Intake graph end to end | These tasks depend on each other | M5 | `docs/plan/GUIDE_M5_Deepali.md`; `team/SSOT.md` section 6 |
| M5-002 | 15 Dec 2026 | 312 | No language mirroring. English only | Not needed for now | M5; **M1 must agree** (SSOT section 1: no scope is cancelled without M1) | `app/modules/customer/chat_repository.py` |
| M5-003 | 15 Dec 2026 | 381 | No FAQ answers in Intake. A general question gets a short "what I can do" answer | Not needed for now | M5; **M1 must agree** | `graphs/intake/graph.py`, `HELP` |
| M5-004 | 15 Dec 2026 | 313, 381 | No duplicate check of any kind | Dropped for now | M5; **M1 must agree** | none |
| M5-005 | 15 Dec 2026 | all | Only small edits in shared files. Ask Deepali before a major one | Other people own them | M5 | `team/CHANGELOG.md` CL-028 to CL-034 |
| M5-006 | 15 Dec 2026 | 122, 141, 301 | Other people's tasks are built only as reference, outside this repo, and only as much as Intake needs | M2 and M3 own them | M5 | `C:\Field_Sink_AI_Reference` |
| M5-007 | 15 Dec 2026 | all | Every task gets unit and integration tests | Quality | M5 | `tests/intake/`, `tests/integration/test_intake_api.py`, `tests/integration/test_intake_pg.py` |

## 2. Review and sign-off (task 304, new flow)

| ID | Date | Task | Decision | Why | Decided by | Reference |
|---|---|---|---|---|---|---|
| M5-008 | 15 Dec 2026 | 304 | Intake has no sign-off contact step and does not use `svc.site_contacts`. This replaces the flow in the plan | The ticket already records who created it | M5 | Replaces task 304 in `GUIDE_M5_Deepali.md` |
| M5-009 | 15 Dec 2026 | 304 | When the engineer finishes, the person who raised the ticket gets an in-app notification over SSE and approves or disputes | Same | M5 | `app/modules/tickets/router.py`, `request_review` and `review_job`; D-023 |
| M5-010 | 15 Dec 2026 | 304 | New column `svc.tickets.created_by_user_id` | Needed to know who to ask | M5 | Migration `0007_ticket_creator.py` |
| M5-011 | 16 Dec 2026 | 304 | Only that person can review. A colleague on the same account gets 403 | Follows from M5-009 | Proposed | `customer/service.py`, `may_review` |
| M5-012 | 16 Dec 2026 | 304 | A ticket without a creator (older ones, webhook) goes to the customer's login, as before | Those tickets still need a review | Proposed | `tickets/router.py`, `request_review` |
| M5-013 | 16 Dec 2026 | 304 | The creator is taken from the signed-in person, never from a tool argument | The model must not be able to name somebody else | Proposed | `mcp/servers/sms/server.py`; `mcp/acting_as.py` |

## 3. What Intake asks (task 311)

| ID | Date | Task | Decision | Why | Decided by | Reference |
|---|---|---|---|---|---|---|
| M5-014 | 15 Dec 2026 | 311 | Mandatory: machine, problem, error code or "no code", safety risk yes or no. The photo is optional | Triage needs them | M5 | `graphs/intake/graph.py`, `missing_slot` |
| M5-015 | 16 Dec 2026 | 311 | The photo is added after the ticket exists | `POST /uploads` needs a ticket id | Proposed | `app/modules/images/` (task 401) |
| M5-016 | 16 Dec 2026 | 311 | Rules read the message first. The model only fills gaps, and a code it reports must be in the customer's own text | Cheaper, and nothing is invented | Proposed | `graphs/intake/understand.py` |
| M5-017 | 16 Dec 2026 | 311 | A code that is not in the catalogue is asked about once, then kept as the customer wrote it | It may be a typing error or a new code | Proposed | `graph.py`, `_doubt` |
| M5-018 | 16 Dec 2026 | 311 | "Not sure" about safety counts as yes. Only the customer can say no | The safe side | Proposed | `understand.py`, `safety_answer` |
| M5-019 | 16 Dec 2026 | 311 | With a safety risk the customer first reads: keep away, do not use it, call the local emergency number if in danger | Safety | Proposed; **please check the wording** | `graph.py`, `SAFETY_FIRST` |
| M5-020 | 16 Dec 2026 | 311 | "Completely out of use" is not a question. It is read from the text and shown in the summary | It is not on the mandatory list | Proposed | `graph.py`, `summary_for_customer` |
| M5-021 | 16 Dec 2026 | 311 | A customer with one machine is not asked which one, unless they name a serial number that is not theirs | One question less | Proposed | `graph.py`, `identify_asset` |

## 4. Priority and ticket (task 314)

| ID | Date | Task | Decision | Why | Decided by | Reference |
|---|---|---|---|---|---|---|
| M5-022 | 15 Dec 2026 | 314 | Fixed rules decide the priority. Safety concern = P1; otherwise the fault code's severity decides; a contract SLA or a full outage raises it | Same result every time | M5 | `graphs/intake/rules.py` |
| M5-023 | 15 Dec 2026 | 314 | Critical P1, Major P2, Minor P3, Info P4 | Follows the severity order | M5 | `config/registry.yaml`, `intake.priority_rules`; `svc.fault_codes` |
| M5-024 | 15 Dec 2026 | 314 | Without a known code the model may point at a fault in the catalogue, and that fault's severity is used. Otherwise it counts as Major | The model never sets the priority | M5 | `graph.py`, `classify_severity` |
| M5-025 | 16 Dec 2026 | 314 | **A contract of 4 hours or less raises the priority** (the PLATINUM contracts: 45 of 120) | No number was given. At 8 hours, 88 of 120 machines would be raised and it would mean little | M5 (confirmed 16 Dec 2026, "fine for now") | `intake.priority_rules`, `sla_raise_max_hours` |
| M5-026 | 16 Dec 2026 | 314 | SLA and outage together raise it one level, not two | "SLA or outage raises it" was read as one step | M5 (confirmed 16 Dec 2026, "fine for now") | `rules.py`, `decide` |
| M5-027 | 16 Dec 2026 | 314 | Tickets store critical, high, medium, low for P1 to P4 | The other modules and fixtures use these words | Proposed | `level_names` in `intake.priority_rules` |
| M5-028 | 16 Dec 2026 | 314 | New config key `intake.priority_rules`. M3's empty `priority.policy` is not touched | It belongs to M3, who may want to merge the two | Proposed | `config/registry.yaml` |
| M5-029 | 16 Dec 2026 | 314 | A fault suggested by the model is not saved on the ticket | Nobody confirmed it | Proposed | `graph.py`, `create_ticket` |
| M5-030 | 16 Dec 2026 | 314 | If creation fails, the answers are kept and "yes" tries again with the same idempotency key | No lost report. M2's gateway can refuse a second copy | Proposed | `graph.py`, `create_ticket` |

## 5. Customer reads and resume (tasks 303, 302)

| ID | Date | Task | Decision | Why | Decided by | Reference |
|---|---|---|---|---|---|---|
| M5-031 | 15 Dec 2026 | 303 | Customers see only their own machines, tickets and contacts. Another id answers 404 | Nobody can find out which ids exist | M5 | `app/modules/customer/service.py` |
| M5-032 | 16 Dec 2026 | 303 | The same rule now covers `GET /tickets/{id}`, its timeline and its feedback | Any customer could read any ticket there | Proposed | `tickets/router.py`, `_visible_ticket` |
| M5-033 | 16 Dec 2026 | 302 | One call after login, `GET /chat/resume`, returns the thread used last, whether a question is open, and the open tickets | One call for the app | Proposed | `customer/chat_service.py`, `resume` |
| M5-034 | 16 Dec 2026 | 302 | A chat belongs to one person. Colleagues do not see each other's chats | The database rule is per user already | Proposed | Migration `0004`, `chat_threads_access` |
| M5-035 | 16 Dec 2026 | 302, 311 | The graph runs when the message is posted. The stream only reads the answer | Opening the stream twice must not answer twice | Proposed | `agents/router.py` |

## 6. Photos (task 401)

| ID | Date | Task | Decision | Why | Decided by | Reference |
|---|---|---|---|---|---|---|
| M5-036 | 16 Dec 2026 | 401, 311 | A photo is optional on both sides: for the customer's ticket and for the engineer's question | Only if the user wants it | M5 | `images/README.md` |
| M5-037 | 16 Dec 2026 | 401 | Fix photo upload on Postgres now | Row-level security hid every ticket from the `app` login, so no upload could work | M5 | `images/access.py`, `images/repository.py` |
| M5-038 | 16 Dec 2026 | 401 | Upload lookups run as the system; the person's access is checked in code before anything is stored or returned | Keeps the access rules of task 401 as they were | Proposed | `images/access.py`, `can_access_ticket` |
| M5-039 | 16 Dec 2026 | 401, 182 | New `photo_loader` for the Copilot. M1's `vision.blob_loader` is not changed | The Copilot looked in a folder where uploads are never stored | Proposed | `images/service.py` |

## 7. Known limits

| What | Who | What is needed |
|---|---|---|
| Tickets from the chat are kept in memory, not in `svc.tickets`, even with a database | M2 | Tasks 122 and 141 replace the sms-mcp stub. It works on the reference version |
| A review is answered but not saved, and the work order does not change | M2 | Tasks 331 and 193 |
| Notifications shown in the app are kept in memory and are lost on a restart | M3 | The notifications module |
| The Copilot chat routes still give a fixed answer, so an engineer cannot send a photo with a question in the app yet | M3 | Task 185, with `photo_loader` from the images module |
| Three expired contracts still count for the SLA rule, because `svc.contracts` has no status column | M2 | Add the column |
| Customers get a real `customer_id` in their token only from the fixtures | M3 | Task 301 |
