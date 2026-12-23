> Written before 17 Dec 2026. Setup is now one command: see [../OFFICE_SETUP_GUIDE.md](../OFFICE_SETUP_GUIDE.md); current state: [STATUS.md](STATUS.md).

# Frontend integration guide (for M4 Priyanshu)

**Purpose:** build the complete API layer of the frontend and connect it to the backend, end to end.
**Owner of this file:** M1 Siddharaj. **Written:** 16 Dec 2026, from the backend working branch (contract C1 version 2.2.0, additive change CC-005).
**Deadline:** Sun 20 Dec 2026, freeze 12:00. Integration Day 2 is today, Wed 16 Dec.

## 1. The three rules

1. **The contract is the truth:** `contracts/openapi/fieldserve.v1.yaml` (C1). Generate the typed client from it. Do not write API types by hand and do not copy them from this file.
2. **Do not wait for the backend.** Every endpoint in the contract already answers (see section 3), some with real logic and some with a fixed answer in the right shape. Build every screen against the contract now. When a task merges, the answer becomes real and your code does not change.
3. **Never edit the contract yourself.** If a shape is wrong or missing, post `CONTRACT CHANGE C1: what, why, who is affected` and ask M1. You approve every C1 and C4 change, so tell us early.

## 2. Run the backend on your laptop

| Step | Command (Windows PowerShell) | You should see |
|---|---|---|
| 1 | In the backend repo: `uv sync` | packages installed |
| 2 | `uv run uvicorn app.main:app --reload` | the server starts on port 8000 |
| 3 | Open `http://127.0.0.1:8000/health` | `{"status":"ok"}` |
| 4 | Open `http://127.0.0.1:8000/docs` | the interactive API list (development only) |

- No database and no Azure account are needed. Without `DATABASE_URL` the app answers from `fixtures/` and keeps config and the audit log in memory. Full setup: `docs/SETUP.md`.
- **CORS:** in dev the backend allows `http://localhost:5173` and `http://127.0.0.1:5173` (the Vite dev server), with credentials. Run Vite on port 5173, or ask M1 to add your origin (setting `CORS_ORIGINS`). Do not use `*`.
- **API address:** `/api/v1` on the same host. Put it in one config value (for example `VITE_API_BASE`, default `/api/v1`), never in components. With a Vite proxy for `/api` to `http://127.0.0.1:8000` you need no CORS at all.
- **One server in production:** the backend serves your built `dist` folder and `/api/v1` on the same address (decision D-021). Start it with `FRONTEND_DIST=<path to dist>`. Every non-API path returns `index.html`, so reload on `/lead/board` works. Use relative URLs only.

## 3. What is real today and what is a fixed answer

| Status | Count | Meaning for you |
|---|---|---|
| Works | 15 | Real logic. Login, refresh, logout, `/me`, dev-login, runtime config, admin config, admin users and certifications (kept in memory). |
| Works with `DATABASE_URL` | 27 | Real logic on PostgreSQL; without a database, a fixed answer in the right shape. Tickets, timeline, approvals, engineer jobs, offers, start, notes, log, request review, customer review, fix-failed, lead board, uploads, knowledge base, ingestion runs, jobs. |
| Works in memory | 4 | Notifications: list, create, mark read, stream. Events such as "approval needed" are not raised for every step yet. |
| Fixed answer | 17 | Right shape, fixed content from `fixtures/`. Customer chat, Copilot (answers and streams), the visit pack, lead exceptions, audit and undo, contacts, learning report, sync, ticket feedback. The task number in the table says which work makes each one real. |

Run the backend with `DATABASE_URL` set (see `docs/SETUP.md`) to get the real ticket flow. Three config values must be set by the admin first, or the routes that need them answer `503 Configuration value not set`: `approval.cost_threshold`, `approval.timer_minutes_by_priority`, `offer.expiry_minutes` (use `PUT /admin/config/{key}`).

**What this means:** your screens will show the same fixture ticket every time until those tasks merge. That is expected. Build the screens, the loading and error states, and the flows now. Do not hard-code fixture values in the UI. After each merge, rerun your tests against the real answers.

## 4. Sign in

- **Customer:** the registered phone **and** email together. No code is sent (D-023). Staff (engineer, lead, admin): email and password.
- **Separate entry per role, no role cards:** each role has its own login page. Send the entry's role in the body as `role`; a customer cannot sign in through the lead entry. All refusals return the same `401`, so show one message ("These details do not match a registered account").
- **Development shortcut:** `POST /auth/dev-login` with `{"role": "customer" | "engineer" | "lead" | "admin"}` returns a token for that role. It exists only when `APP_PROFILE` is `dev` or `test`. The fixture accounts use made-up addresses, so use dev-login in your tests and for local work. Never ship a dev-login button.

```http
POST /api/v1/auth/login
{"email": "...", "phone": "...", "role": "customer"}                     // customer
{"email": "...", "password": "...", "role": "lead"}                      // staff
-> 200 {"access_token": "...", "token_type": "bearer", "expires_in": 900, "role": "lead"}
```

- Keep the **access token in memory only** (a variable or state), never in `localStorage`. Send it as `Authorization: Bearer <token>`.
- The **refresh token is an httpOnly cookie** (`refresh_token`, path `/api/v1/auth`). Call every API with `credentials: "include"` so the cookie travels. `POST /auth/refresh` (no body) returns a new access token; on a `401`, call it once, repeat the request once, and if it fails go to the login page for that role.
- `GET /me` returns `{user_id, role, name, email, phone, permissions[]}`. Use `role` to open the right app and `permissions` to show or hide actions. The server enforces roles anyway.

## 5. Rules for every call

| Topic | Rule |
|---|---|
| Errors | Every error is `application/problem+json`: `{type, title, status, detail, instance}`; a `422` also has `errors[]`. Show `detail`. Never show a stack trace or the raw body. |
| Lists | Paged: `?limit=20&cursor=...` (limit 1 to 100). The answer is `{items, next_cursor}`; a `null` cursor is the end. |
| Writes | Send an `Idempotency-Key` header (a new UUID per user action; reuse it when you retry the same action). The server stores and enforces it after task 123; sending it already is correct. Offline queue items keep their key. |
| Ids and times | Ids are strings. Times are ISO 8601 UTC (`2026-12-16T09:30:00Z`); format them in the viewer's time zone. |
| Roles | The roles allowed per call are in the table (and `x-roles` in the contract). A wrong role gets `403`. Do not call endpoints your role cannot use. |
| Config | Read `GET /config/runtime` once after login: `flags`, `languages`, `limits` (for example `limits["review.deadline_hours"]`, `limits["images.max_upload_mb"]`). No timer, limit or language list may be written in UI code. |
| Uploads | `POST /uploads` is `multipart/form-data` with `file`, `ticket_id`, optional `kind` (`customer`, `before`, `after`) and `consent`. JPEG and PNG only. Resize on the device first. Show the file through `GET /uploads/{id}/link`, a short-lived URL: request it when you need it, never store it. |

### Live streams (SSE)
- Chat, Copilot and notifications stream `text/event-stream`. Each message is `id`, `event`, `data` (JSON). Event names: `token` (part of an answer), `message` (the final message), `citation`, `status`, `notification`, `ping`, `error`, `done`.
- The browser `EventSource` cannot send the `Authorization` header. Read the stream with `fetch` and a stream reader (or a small library that supports headers). Build one `useEventStream(url)` hook with reconnect and resume, and use it everywhere.
- `GET /notifications/stream?wait=30` stays open up to `wait` seconds (maximum 60) for new notifications and then ends. **Reconnect when it ends.** Today the chat and Copilot streams are short and finish with `done`.
- For each streamed answer: append `token` text as it arrives, replace it with the `message` when it comes, and show Copilot `citation` chips that open `GET /kb/sections/{chunk_id}`.

## 6. Screens and the calls behind them

### Customer app
| Screen | Calls |
|---|---|
| Login (phone + email) | `POST /auth/login`, `GET /me`, `GET /config/runtime` |
| Chat | `POST /chat/threads`, `POST /chat/threads/{id}/messages` (`{text, language, upload_ids}`), `GET /chat/threads/{id}/stream`, `GET /chat/threads/{id}` |
| Photos | `POST /uploads`, `GET /uploads/{id}/link` |
| My tickets | `GET /customer/tickets` (own tickets only) |
| Review (after the job) | the notification bell shows "review requested"; the screen sends `POST /jobs/{id}/review` with `{stars 1-5, text, fixed true|false}`. `fixed: true` closes the job. `fixed: false` reopens it. No review within the deadline (config value) closes it, flagged "no review". |
| Notifications | `GET /notifications`, `POST /notifications/{id}/read`, `GET /notifications/stream` |

### Engineer app
| Screen | Calls |
|---|---|
| My jobs, offers | `GET /engineer/jobs`, `POST /engineer/offers/{id}/accept`, `POST /engineer/offers/{id}/reject` (`{reason}`) |
| Job and visit pack | `GET /tickets/{id}`, `GET /engineer/jobs/{id}/visit-pack`, `POST /engineer/jobs/{id}/start` |
| Copilot | `POST /copilot/sessions` (`{wo_id}`), `POST /copilot/sessions/{id}/messages`, `GET /copilot/sessions/{id}/stream`; citations open `GET /kb/sections/{chunk_id}`. A message with `safety_verbatim: true` is shown exactly as written, never shortened. |
| Finish wizard | `POST /jobs/{id}/notes` (`{text, upload_ids}`), `POST /jobs/{id}/draft-log` (`{summary, root_cause_id, parts_used, hours}`), `POST /jobs/{id}/confirm-log`, `POST /jobs/{id}/request-review` (answer `{accepted, deadline_at}`); "fix did not work": `POST /jobs/{id}/fix-failed` (`{reason, actual_fix}`) |
| Photos, offline | `POST /uploads`; offline drafts and queue replay: `POST /sync/batch` (`{client_time, items[]}` answer `{server_time, results[{op_id, outcome}]}`) |

### Lead app
| Screen | Calls |
|---|---|
| Board, Ticket 360 | `GET /lead/board`, `GET /tickets` (filters `status`, `priority`), `GET /tickets/{id}`, `GET /tickets/{id}/timeline` |
| Approvals | `GET /approvals`, `POST /approvals/{id}/decide` (`{decision: approve|reject, note}`). Show the estimate working and a "Needs review" badge when the estimate is a draft. |
| Exceptions, audit, undo | `GET /lead/exceptions`, `GET /audit`, `POST /audit/{id}/undo` |
| Knowledge | `GET /kb/documents`, `POST /kb/uploads`, `GET /kb/ingestion-runs`, `GET /kb/retrieval-logs`; learning: `GET /learning/report` |

### Admin app
| Screen | Calls |
|---|---|
| Users, certifications | `GET/POST /admin/users`, `PUT /admin/users/{id}`, `GET/POST /admin/certifications`, `PUT /admin/certifications/{id}` |
| Customer contacts (phone + email = the customer's login) | `GET/POST /admin/contacts`, `PUT /admin/contacts/{id}` |
| Config | `GET/PUT /admin/config/{key}` (cost threshold and the other values) |
| Knowledge upload | `POST /kb/uploads`, `GET /kb/ingestion-runs` |
| Jobs | `GET /admin/jobs`, `GET /admin/jobs/{id}` |

**Knowledge upload (lead and admin only):** send JSON `{doc_type, title, product_id, file_name, content_base64, acl_role?}`. Allowed files: `.pdf`, `.md`, `.txt`, `.html`, at most 25 MB. The answer is the document with status `pending`; poll `GET /kb/ingestion-runs` for progress. Show the `422` message to the user, it says what is wrong.

## 7. Ticket states (contract C4, `spec/states.yaml`)
`new`, `triaged`, `awaiting_approval`, `approved`, `offered`, `assigned`, `scheduled`, `in_progress`, `awaiting_review`, `closed`, `escalated`, `cancelled`.
Take the list and the allowed transitions from the file (a copy lives in your repo). Show a status label from a lookup, never from an `if` chain. Treat an unknown status as a plain label, so a new state does not break the screen.

## 8. All endpoints (generated from contract C1 on 16 Dec 2026)
Base path `/api/v1`. "Status today" is explained in section 3; the task number is the task whose merge makes the answer real.

| Method | Path | operationId | Roles | Body | Success | Status today |
|---|---|---|---|---|---|---|
| GET | `/health` | getHealth | none | - | 200 Health | Works |
| POST | `/auth/login` | login | customer, engineer, lead, admin | LoginRequest | 200 TokenResponse | Works |
| POST | `/auth/refresh` | refreshToken | customer, engineer, lead, admin | - | 200 TokenResponse | Works |
| POST | `/auth/logout` | logout | customer, engineer, lead, admin | - | 204 no body | Works |
| GET | `/me` | getMe | customer, engineer, lead, admin | - | 200 Me | Works |
| POST | `/auth/dev-login` | devLogin | customer, engineer, lead, admin | DevLoginRequest | 200 TokenResponse | Works |
| GET | `/config/runtime` | getRuntimeConfig | customer, engineer, lead, admin | - | 200 RuntimeConfig | Works |
| GET | `/admin/config/{key}` | getConfigValue | admin | - | 200 ConfigValue | Works |
| PUT | `/admin/config/{key}` | putConfigValue | admin | ConfigUpdate | 200 ConfigValue | Works |
| POST | `/chat/threads` | createChatThread | customer | ChatThreadCreate | 201 ChatThread | Fixed answer (task 311) |
| GET | `/chat/threads/{id}` | getChatThread | customer | - | 200 ChatThreadDetail | Fixed answer (task 311) |
| POST | `/chat/threads/{id}/messages` | postChatMessage | customer | ChatMessageCreate | 202 ChatMessage | Fixed answer (task 311) |
| GET | `/chat/threads/{id}/stream` | streamChatThread | customer | - | 200 Sse | Fixed answer (task 311) |
| GET | `/customer/tickets` | listCustomerTickets | customer | - | 200 TicketPage | Works with DATABASE_URL; fixed answer without |
| GET | `/tickets` | listTickets | engineer, lead, admin | - | 200 TicketPage | Works with DATABASE_URL; fixed answer without |
| GET | `/tickets/{id}` | getTicket | customer, engineer, lead, admin | - | 200 Ticket | Works with DATABASE_URL; fixed answer without |
| GET | `/tickets/{id}/timeline` | getTicketTimeline | customer, engineer, lead, admin | - | 200 TicketEventPage | Works with DATABASE_URL; fixed answer without |
| POST | `/tickets/{id}/feedback` | postTicketFeedback | customer | Feedback | 201 Feedback | Fixed answer (task 334) |
| GET | `/approvals` | listApprovals | lead | - | 200 ApprovalPage | Works with DATABASE_URL; fixed answer without |
| POST | `/approvals/{id}/decide` | decideApproval | lead | ApprovalDecision | 200 Approval | Works with DATABASE_URL; fixed answer without |
| GET | `/engineer/jobs` | listEngineerJobs | engineer | - | 200 WorkOrderPage | Works with DATABASE_URL (also lists jobs offered and unanswered, with `offer_id`, `offer_expires_at`); fixed answer without |
| GET | `/engineer/jobs/{id}/visit-pack` | getVisitPack | engineer | - | 200 VisitPack | Fixed answer (task 172, 173) |
| POST | `/engineer/offers/{id}/accept` | acceptOffer | engineer | - | 200 Offer | Works with DATABASE_URL; fixed answer without |
| POST | `/engineer/offers/{id}/reject` | rejectOffer | engineer | OfferReject | 200 Offer | Works with DATABASE_URL; fixed answer without |
| POST | `/engineer/jobs/{id}/start` | startJob | engineer | - | 200 WorkOrder | Works with DATABASE_URL; fixed answer without |
| POST | `/copilot/sessions` | createCopilotSession | engineer | CopilotSessionCreate | 201 CopilotSession | Fixed answer (task 185) |
| POST | `/copilot/sessions/{id}/messages` | postCopilotMessage | engineer | ChatMessageCreate | 202 CopilotMessage | Fixed answer (task 185, 186) |
| GET | `/copilot/sessions/{id}/stream` | streamCopilotSession | engineer | - | 200 Sse | Fixed answer (task 185) |
| POST | `/jobs/{id}/notes` | postJobNotes | engineer | JobNotes | 201 JobNotes | Works with DATABASE_URL; fixed answer without |
| POST | `/jobs/{id}/draft-log` | draftJobLog | engineer | - | 200 DraftLog | Works with DATABASE_URL; fixed answer without |
| POST | `/jobs/{id}/confirm-log` | confirmJobLog | engineer | DraftLog | 200 DraftLog | Works with DATABASE_URL; fixed answer without |
| POST | `/jobs/{id}/request-review` | requestReview | engineer | - | 202 ReviewRequestAccepted | Works with DATABASE_URL; fixed answer without |
| POST | `/jobs/{id}/review` | reviewJob | customer | JobReview | 200 WorkOrder | Works with DATABASE_URL; fixed answer without |
| POST | `/jobs/{id}/fix-failed` | reportFixFailed | engineer, customer | FixFailed | 201 FixFailed | Works with DATABASE_URL; fixed answer without |
| POST | `/uploads` | createUpload | customer, engineer | multipart (file, ticket_id, kind, consent) | 201 Upload | Works with DATABASE_URL; fixed answer without |
| GET | `/uploads/{id}` | getUpload | customer, engineer, lead | - | 200 Upload | Works with DATABASE_URL; fixed answer without |
| GET | `/uploads/{id}/link` | getUploadLink | customer, engineer, lead | - | 200 UploadLink | Works with DATABASE_URL; fixed answer without |
| GET | `/lead/board` | getLeadBoard | lead | - | 200 LeadBoard | Works with DATABASE_URL; fixed answer without |
| GET | `/lead/exceptions` | listLeadExceptions | lead | - | 200 ExceptionPage | Fixed answer (task -) |
| GET | `/audit` | listAudit | lead, admin | - | 200 AuditPage | Fixed answer (task 141) |
| POST | `/audit/{id}/undo` | undoAudit | lead | - | 200 AuditEntry | Fixed answer (task 141) |
| GET | `/learning/report` | getLearningReport | lead | - | 200 LearningReport | Fixed answer (task -) |
| GET | `/admin/users` | listUsers | admin | - | 200 UserPage | Works |
| POST | `/admin/users` | createUser | admin | UserWrite | 201 Me | Works |
| PUT | `/admin/users/{id}` | updateUser | admin | UserWrite | 200 Me | Works |
| GET | `/admin/certifications` | listCertifications | admin | - | 200 CertificationPage | Works |
| POST | `/admin/certifications` | createCertification | admin | Certification | 201 Certification | Works |
| PUT | `/admin/certifications/{id}` | updateCertification | admin | Certification | 200 Certification | Works |
| GET | `/admin/contacts` | listContacts | admin | - | 200 ContactPage | Fixed answer (task 303) |
| POST | `/admin/contacts` | createContact | admin | Contact | 201 Contact | Fixed answer (task 303) |
| PUT | `/admin/contacts/{id}` | updateContact | admin | Contact | 200 Contact | Fixed answer (task 303) |
| GET | `/admin/jobs` | listJobs | admin | - | 200 JobPage | Works with DATABASE_URL; fixed answer without |
| GET | `/admin/jobs/{id}` | getJob | admin | - | 200 Job | Works with DATABASE_URL; fixed answer without |
| GET | `/kb/documents` | listKbDocuments | lead | - | 200 KbDocumentPage | Works with DATABASE_URL; fixed answer without |
| POST | `/kb/uploads` | createKbUpload | lead, admin | KbUploadRequest | 201 KbDocument | Works with DATABASE_URL; fixed answer without |
| GET | `/kb/ingestion-runs` | listIngestionRuns | lead, admin | - | 200 IngestionRunPage | Works with DATABASE_URL; fixed answer without |
| GET | `/kb/sections/{chunk_id}` | getKbSection | lead, engineer | - | 200 KbChunk | Works with DATABASE_URL; fixed answer without |
| GET | `/kb/retrieval-logs` | listRetrievalLogs | lead | - | 200 RetrievalLogPage | Works with DATABASE_URL; fixed answer without |
| GET | `/notifications` | listNotifications | customer, engineer, lead, admin | - | 200 NotificationPage | Works with DATABASE_URL (rows in app.notifications; in memory without). Ticket events write notices |
| POST | `/notifications` | createNotification | lead, admin | NotificationCreate | 201 Notification | Works with DATABASE_URL (rows in app.notifications; in memory without). Ticket events write notices |
| POST | `/notifications/{id}/read` | markNotificationRead | customer, engineer, lead, admin | - | 200 Notification | Works with DATABASE_URL (rows in app.notifications; in memory without). Ticket events write notices |
| GET | `/notifications/stream` | streamNotifications | customer, engineer, lead, admin | - | 200 Sse | Works with DATABASE_URL (rows in app.notifications; in memory without). Ticket events write notices |
| POST | `/sync/batch` | syncBatch | engineer | SyncBatch | 200 SyncResult | Fixed answer (task -) |

## 9. Key shapes (the contract has all of them)
| Shape | Fields (`*` = required) |
|---|---|
| Ticket | ticket_id*, customer_id*, asset_id*, fault_id, status*, priority*, summary, created_at* |
| Approval | approval_id*, ticket_id*, kind*, status*, est_cost, due_at |
| ApprovalDecision | decision* (approve or reject), note |
| JobReview | stars* (1 to 5), text, fixed* (true or false) |
| ReviewRequestAccepted | accepted*, deadline_at* |
| Offer | offer_id*, wo_id*, engineer_id, status*, expires_at |
| VisitPack | wo_id*, procedure* (list of Citation), parts*, tools*, est_hours*, priority, sla_due_at |
| Citation | chunk_id*, doc_id*, section_ref*, doc_type*, title, quote |
| CopilotMessage | message_id*, session_id*, role*, text*, citations, safety_verbatim |
| Notification | notification_id*, user_id, kind*, text*, payload, read, created_at* |
| Upload | upload_id*, kind*, status*, ticket_id, caption, content_type, size_bytes, width, height, created_at |
| UploadLink | url*, expires_at*, expires_in |
| JobNotes | text*, upload_ids |
| DraftLog | summary*, root_cause_id, parts_used, hours |
| FixFailed | reason*, actual_fix |
| RuntimeConfig | flags*, languages*, limits* |
| Page | items*, next_cursor |

## 10. What to build, in this order
1. **API layer (first day):** generate the client from C1; one `request()` wrapper that adds the bearer token, sends `credentials: "include"`, adds `Idempotency-Key` on writes, refreshes once on `401`, and turns a problem response into one typed error; the `useEventStream` hook; the `VITE_API_BASE` setting.
2. **Auth and shell:** the four separate login entries, the route registry (the account decides the app; no role cards), `/me`, runtime config, the notification bell with the stream.
3. **Core path (priority A):** customer chat and review, engineer jobs and the Finish wizard, lead approvals. Then the knowledge upload page, Ticket 360, the rest.
4. **Offline (engineer):** local drafts and a queue; replay with `POST /sync/batch`, keeping each item's idempotency key.

## 11. Integration checklist (Integration Day 2 and the final rehearsal)
Run each flow in a real browser against the real backend and fix what breaks:
- [ ] Customer: login, chat gets an answer, a photo uploads, the ticket appears, the bell shows "review requested", the review (fixed yes) closes the job.
- [ ] Customer review with fixed no reopens the job.
- [ ] Engineer: job list, visit pack, Copilot answer with a citation chip that opens the section, Finish wizard to "request review".
- [ ] Lead: approval queue shows the working, approve and reject both work; audit entry and undo.
- [ ] Lead or admin: upload a document and see the ingestion run.
- [ ] Wrong role gets `403` and the UI shows a plain message; an expired token refreshes once, then goes to the login page.
- [ ] No secret, token or personal data in the console, the URL or `localStorage`.
- [ ] Playwright covers customer chat, Finish job and lead approval (D-011).

## 12. Known gaps (so you do not lose time on them)
| Gap | What to do |
|---|---|
| 17 endpoints return fixed answers (chat, Copilot, visit pack and others) | Build against the contract. Real answers arrive with the tasks named in section 8. |
| Tickets, approvals, offers and the Finish steps are real only with `DATABASE_URL` | Ask M1 for the shared database URL, or run the local database in `docs/SETUP.md`. |
| Chat does not create a ticket yet | Create tickets in your tests through the lead or database seed; the customer chat flow arrives with task 311. |
| `Idempotency-Key` is not enforced by the server yet | Send it anyway (task 123). |
| Notification `kind`: the contract now lists all 8 kinds (change CC-005, additive) | Regenerate the client. Still show any unknown `kind` with a default icon. |
| Customer login is phone + email only (a weak check) | Decided in D-023. Do not add extra fields; M1 will decide on a password before the demo. |
| Fixture accounts use made-up addresses | Use `POST /auth/dev-login` in dev and in tests. |
| In production there is no `/docs` or `/openapi.json` | Use the contract file `contracts/openapi/fieldserve.v1.yaml`. |
| Real Azure calls and the hosted database are not used in development | Do not depend on them for your screens. |

## 13. How to ask and how to report
- Wrong or missing shape: `CONTRACT CHANGE C1: <what, why, who is affected>` in the team channel (rule: master plan Part 6.4). M1 and you approve; the contract merges before the code.
- A call that does not match the contract: open an issue named `API mismatch: <operationId>` with the request, the answer and what the contract says. The contract wins; the backend owner fixes the code.
- Blocked more than 30 minutes: post `BLOCKED <why>` and take the next task. Use the fixtures and mock mode while you wait.
- When a screen is connected and tested, post `GOT IT <operationId list>` so the backend owner can mark the task.
