# Frontend integration guide

For anyone building or changing a screen. Current as of 28 December 2026: contract 2.2.0, 94 operations. The frontend
repository (`Field_Sink_AI_Frontend`) already implements all of it; this page says how the two fit together.

## 1. Rules

1. **The contract is the truth:** `contracts/openapi/fieldserve.v1.yaml`. The frontend keeps a read-only copy in
   `contracts/openapi/` and generates the typed client from it (`npm run gen:api`; `npm run check:api` fails when the client
   and the contract disagree). After a contract change: copy the file (LF line endings), regenerate, commit both.
2. **Never edit the contract or the generated client from the frontend side.** A change is a row in `team/CONTRACT_LOG.md`
   (the last is CC-056) and its own pull request, merged in the backend first.
3. **No business numbers or messages in screens.** They come from `GET /config/runtime` and the ticket data. Where the
   screen needs a rule (time to accept, rounds of rework) it is a setting in `config/registry.yaml`.
4. **Names on screen:** SERVA (customer chat) and FIXORA (engineer assistant). The paths `/copilot/...` and the
   operation ids keep the old name on purpose.

## 2. Run both

Backend: `uv run python -m app` (see [SETUP.md](SETUP.md)); frontend: `npm ci; npm run dev` on port 5173, which proxies
`/api` to port 8000. In production the backend serves the built frontend (`FRONTEND_DIST`) and `/api/v1` on one address.
`npm run dev:mock` runs the screens on mock data without a backend (the unit and CI browser tests use the same mocks).

## 3. Sign in

- `POST /auth/login` with `{identifier, password}`: the identifier is an **email or a phone number**; staff and customers
  alike have a password. With `auth.passkey_mode` on, a second step (`/auth/passkey/options`, `/auth/passkey/verify`) follows.
- The access token (15 minutes) is kept in memory and sent as `Authorization: Bearer`. The refresh token is an httpOnly
  cookie, single use, one per browser tab (so a customer, an engineer and a lead can be open in three tabs); every call
  sends `credentials: "include"`. `POST /auth/refresh` returns a new access token; a second `401` goes to the login page.
- `GET /me` returns the role and permissions; the role opens the right app. The server enforces roles anyway (`403`).
- `POST /auth/dev-login` exists only when `APP_PROFILE` is not `production`.
- Every write sends an `Idempotency-Key`.

## 4. Screens and the calls behind them

| Role | Screen | Calls |
|---|---|---|
| Customer | SERVA chat, chat history | `POST /chat/threads`, `.../messages`, `GET .../stream` (SSE), `GET /chat/latest`, `POST /uploads` |
| Customer | My tickets, ticket page | `GET /customer/tickets`, `GET /tickets/{id}`, `GET /tickets/{id}/timeline`; review: `POST /jobs/{id}/review`, `.../fix-failed` |
| Customer | My equipment | `GET /customer/assets` |
| Engineer | Jobs, offers | `GET /engineer/jobs?scope=`, `POST /engineer/offers/{id}/accept`, `.../reject`, `POST /engineer/jobs/{id}/hold`, `.../resume`, `.../hand-back`, `GET /engineer/reassignments` |
| Engineer | Job page | `GET /engineer/jobs/{id}/visit-pack`, `GET /tickets/{id}`, `GET /tickets/{id}/timeline`, `GET /tickets/{id}/seen-before`, `POST /engineer/jobs/{id}/start` |
| Engineer | FIXORA | `POST /copilot/sessions`, `.../messages`, `GET .../stream`, `POST /copilot/actions/{id}/confirm` |
| Engineer | Finish | `POST /jobs/{id}/notes`, `.../draft-log`, `.../confirm-log`, `.../verify-asset`, `.../request-review` |
| Engineer | Calendar | `GET /engineer/calendar` |
| Lead | Board, ticket page | `GET /lead/board`, `GET /tickets`, `GET /tickets/{id}`, timeline, seen-before, `POST /tickets/{id}/dispatch`, `GET /lead/tickets/{id}/engineers`, `POST /lead/tickets/{id}/reassign` |
| Lead | Approvals, exceptions, reassignments | `GET /approvals`, `POST /approvals/{id}/decide`, `GET /lead/exceptions`, `GET /lead/reassignments` |
| Lead | Documents, learning | `GET /kb/documents`, `POST /kb/uploads`, `GET /learning/overview` (with `refresh`, CC-057), `GET /learning/approvals`, `POST /learning/approvals/{id}/decide`; fixes carry `recent` and `superseded_by` |
| Lead | People, settings, metrics, audit | `/admin/users`, `/admin/certifications`, `/admin/contacts`, `/admin/config/{key}`, `/lead/metrics`, `/lead/analytics`, `/audit` |
| All | Notices | `GET /notifications`, `POST /notifications/{id}/read`, `GET /notifications/stream` |

Open screens refresh every 15 seconds and when a notice arrives.

## 5. What the ticket data means (read this before showing a ticket)

| Field | Meaning |
|---|---|
| `customer_name` | the **person** the ticket is for (who raised it; for older tickets the customer's sign-off contact) |
| `customer_org` | the customer's company (for example "Deccan Aero Infrastructure Ltd") |
| `site_address` | where the machine stands |
| `product_name`, `serial_no` | the machine |
| `status` | one of the states in `spec/states.yaml`; `offered` is shown as **Allocation in progress** |
| `engineer_name` | present **only after an engineer accepted** (`assigned` and later) |
| `offered_to` | staff only: the engineers who were asked and have not answered; present while the job is offered |
| `hold` | staff only: present while a job is on hold |
| `closed_at` | when the ticket was last closed |
| Visit pack `est_hours` | the repair work alone. `setup_minutes`, `travel_km`, `travel_minutes` (one way, depot to site; absent when a place has no position) complete the visit |
| Timeline event types | `ticket.created`, `status.<state>`, `offer.sent` (one per engineer asked), `offer.broadcast`, `offer.taken`, `ticket.product`, `job.on_hold`, ... Unknown types are shown humanised |

Display rules the screens follow (`src/features/shared/events.ts`, `src/lib/format.ts`, `src/features/shared/Party.tsx`):

- The person first, the company below it, the site address below that (`Party`).
- A lane or card for an offered ticket shows "Offered to ..." or "Waiting for an engineer", never an engineer's name.
- Times from hours read as people say them: 0.3 h is "18 min", 1.5 h is "1 h 30 min".
- The customer's Activity shows only Ticket created, Ticket allocation in progress, Status: Accepted, Status: Scheduled.
  The engineer's Activity hides `offer.broadcast` and `offer.taken` and shows one offered line.
- "Fixed before" (`GET /tickets/{id}/seen-before`) shows `engineer_name` of each earlier repair; an empty name reads
  "Engineer not detected".

## 6. Checklist after a change

- [ ] `npm run check:api; npm run lint; npm run typecheck; npm test; npm run build; CI=1 npm run test:e2e`
- [ ] Against a real backend ([TESTING.md](TESTING.md) section 2): customer, engineer and lead flows, wrong role gives `403`,
      an expired token refreshes once.
- [ ] No secret, token or personal data in the console, the URL or `localStorage`.

## 7. Known gaps

| Gap | Note |
|---|---|
| Passkeys on real devices | tested with the browser's test authenticator only |
| The three optional Azure adapters | see [CONNECTIVITY.md](CONNECTIVITY.md) section 17 |
| Real-embedding search over the full corpus | not re-run since the corpus changed |
