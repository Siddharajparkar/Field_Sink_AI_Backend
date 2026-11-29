# Guide for M4 Priyanshu

> Synced with `dev.md` (same folder): the task tables there are copied from this guide. If they differ, tell M1 the same day. Differences between this guide and what Phase 0 built are in `dev.md` section 12.

**Deadline:** Sun 6 Dec 2026. **Start:** Mon 30 Nov, 09:30, after Phase 0 (tag `phase0-v1`).
**Your work:** 41 tasks, 83 SP. **49 SP** are planned by 6 Dec. The rest follows by date (section 5).

## 1. Your scope
You own **the complete frontend**: customer chat, engineer screens (jobs, Copilot, Finish wizard, offers), lead screens (board, Ticket 360, approvals, audit, KB admin, exception queue), admin screens, the PWA, offline drafts and sync, accessibility and the frontend tests.

## 2. What you own
**Folders:**
- frontend repo (everything)
- `contracts/` copies are read-only for you

**Tables:** none (the frontend never touches the database)

**Contracts:** You consume C1, C4, C5, C7. You approve any change to C1 and C4.

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

> Ownership note: in the backend's `.github/CODEOWNERS` you are co-owner of every domain path (not the foundation paths), so you are asked to review most backend pull requests, and you approve changes to C1 and C4.

## 3. What you get from Phase 0
- Frontend repo (tag `phase0-v1`): routes and guards for the four roles, the generated API client, mock mode from fixtures, login stub (dev-login buttons and a phone or email OTP form), layout components, runtime config loader, Vitest and Playwright set up, CI green.
- The API file (C1), states file (C4, a DRAFT of 12 states), config registry (C5) and fixtures (C7) in `contracts/`, copied read-only from the backend. The API base is `/api/v1`.
- **You can build every screen without the backend.** Switch to the real backend when your guide says so. Your exact starting points are in `dev.md` (same folder), section for your name.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 204 | 192 engineer_review interrupt + confirm API (edit... | M3 Fatema | Day 2 (Tue 1 Dec) | Build against the contract and fixtures until it is ready |
| 204 | 331 Sign-off OTP: on work done, generate a random... | M2 Gauri | Day 4 (Thu 3 Dec) | Build against the contract and fixtures until it is ready |
| 212 | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 2 Dec) | Build against the contract and fixtures until it is ready |
| 104 | 101 Provision Azure RG (India regions): PG Flex 16... | M5 Deepali | Day 1 (Mon 30 Nov) | Build against the contract and fixtures until it is ready |
| 316 | 117 Notifications table + SSE stream + “ticket done /... | M3 Fatema | Day 2 (Tue 1 Dec) | Build against the contract and fixtures until it is ready |
| 402 | 401 Upload API & service: POST /uploads, magic-byte... | M5 Deepali | Day 7 (Sun 6 Dec) | Build against the contract and fixtures until it is ready |
| 203 | 185 Engineer Copilot API: SSE endpoint, ticket scope... | M3 Fatema | Day 2 (Tue 1 Dec) | Build against the contract and fixtures until it is ready |
| 697 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 3 (Wed 2 Dec) | Build against the contract and fixtures until it is ready |
| 214 | 114 RBAC dependency (customer, engineer, lead, admin)... | M3 Fatema | Day 2 (Tue 1 Dec) | Build against the contract and fixtures until it is ready |
| 315 | 301 Customer sign-up + phone or email OTP login (allow-listed... | M3 Fatema | Day 6 (Sat 5 Dec) | Build against the contract and fixtures until it is ready |
| 211 | 118 Ticket 360 timeline API: ticket_events +... | M3 Fatema | Day 6 (Sat 5 Dec) | Build against the contract and fixtures until it is ready |
| 215 | 221 Eval harness: replay 60 tickets (40 dev / 20... | M5 Deepali | Day 7 (Sun 6 Dec) | Build against the contract and fixtures until it is ready |
| 645 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 9 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 712 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 9 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 213 | 143 Undo endpoint with version-conflict detection... | M2 Gauri | Day 7 (Sun 6 Dec) | Build against the contract and fixtures until it is ready |
| 334 | 331 Sign-off OTP: on work done, generate a random... | M2 Gauri | Day 4 (Thu 3 Dec) | Build against the contract and fixtures until it is ready |
| 363 | 361 SMS OTP for phone login + Happy OTP over SMS... | M2 Gauri | Day 9 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 648 | 622 Failure capture API: engineer "fix did not work"... | M3 Fatema | Day 9 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 168 | 162 Hybrid retrieval via Azure AI Search: one request... | M1 Siddharaj | Day 4 (Thu 3 Dec) | Build against the contract and fixtures until it is ready |
| 572 | 565 Recurring-issue recommendation: Triage and... | M1 Siddharaj | Day 13 (Sat 12 Dec) | Build against the contract and fixtures until it is ready |
| 605 | 603 Release checklist, rollback steps and smoke tests... | M5 Deepali | Day 5 (Fri 4 Dec) | Build against the contract and fixtures until it is ready |
| 657 | 655 Consent records and privacy notice versions... | M2 Gauri | Day 8 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 324 | 323 Offers: accept / reject with reason, 30-min... | M3 Fatema | Day 11 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 710 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 9 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 342 | 118 Ticket 360 timeline API: ticket_events +... | M3 Fatema | Day 6 (Sat 5 Dec) | Build against the contract and fixtures until it is ready |
| 650 | 627 Weekly transparency report (read-only, no action... | M2 Gauri | Day 14 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 650 | 646 Proof enforcement in Finish: after photo... | M2 Gauri | Day 10 (Wed 9 Dec) | Build against the contract and fixtures until it is ready |
| 588 | 583 End-to-end scenario tests across all three repos... | M5 Deepali | Day 15 (Mon 14 Dec) | Build against the contract and fixtures until it is ready |
| 683 | 642 Reuse and anomaly detection: same photo on... | M5 Deepali | Day 9 (Tue 8 Dec) | Take the next task and raise a blocker |
| 232 | 223 Tuning loop with agent owners; freeze prompts... | M5 Deepali | Day 14 (Sun 13 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 713 Storage resilience: request persistent storage... | M5 Deepali | 714 | Day 5 (Fri 4 Dec) |
| 582 Frontend tests: component tests + Playwright... | M5 Deepali | 583 | Day 6 (Sat 5 Dec) |
| 712 Sync engine: connectivity detection, exponential... | M5 Deepali | 714 | Day 7 (Sun 6 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 30 Nov (Phase 1), 7 SP
- **202** (3 SP, tier A) My jobs list + ticket detail with visit pack (procedure, parts, tools, hours, priority, SLA clock)
  - Where: frontend: src/features/engineer
  - Done when: Mobile-first, works at 375 px
  - Phase 0 built: use `GET /api/v1/engineer/jobs` and `/engineer/jobs/{id}/visit-pack`; the fixture job is `wo-1`.
- **204** (2 SP, tier A) One Finish job wizard: notes → AI log review → request sign-off → OTP / customer unavailable
  - Where: frontend: src/features/engineer/finish
  - Done when: Cannot reach IN_REVIEW without a confirmed visit log (API 409)
  - Depends: use fixtures until 192 (M3, Day 2); use fixtures until 331 (M2, Day 4)
  - Phase 0 built: the Finish endpoints answer: `/jobs/{id}/notes`, `/draft-log`, `/confirm-log`, `/request-signoff`, `/signoff`. Sign-off is real: the code goes to the customer's contact and the backend prints it in its window in dev.
- **212** (2 SP, tier A) Approvals queue: draft work orders over the cost threshold (money only), cost breakdown, one-click decide
  - Where: frontend: src/features/lead (approvals)
  - Done when: Costly-ticket demo path works
  - Depends: use fixtures until 144 (M2, Day 3)
  - Phase 0 built: `GET /approvals` and `POST /approvals/{id}/decide` answer fixed data (lead role).

### Day 2: Tue 1 Dec (Phase 1), 7 SP
- **104** (2 SP, tier A) Frontend CI/CD: lint, type-check, build, deploy to Static Web Apps; env config
  - Where: frontend: .github/workflows + staticwebapp.config.json
  - Done when: PR preview URL + main deploys SWA
  - Depends: use fixtures until 101 (M5, Day 1)
  - Phase 0 built: the frontend base and its CI are Phase 0 work done in the frontend repo; this task adds the deploy to Static Web Apps (`staticwebapp.config.json` is prepared, nothing is deployed).
- **205** (2 SP, tier A) Mobile-first design system: 360 px → desktop layouts, 44 px touch targets, bottom nav, PWA manifest
  - Where: frontend: src/components + src/styles
  - Done when: All screens pass the device checklist
- **316** (1 SP, tier A) Live ticket status in chat (SSE): triaged, engineer assigned, in progress, done
  - Where: frontend: src/features/customer-chat
  - Done when: Status changes appear within 3 s
  - Depends: use fixtures until 117 (M3, Day 2)
  - Phase 0 built: `GET /chat/threads/{id}/stream` is a short finite SSE stream with the events `token`, `message`, `done`.
- **402** (2 SP, tier A) Upload widget: camera / gallery / file / drag-drop / paste, client resize, progress, retry
  - Where: frontend: src/features/images
  - Done when: Camera opens directly on Android Chrome and iOS Safari
  - Depends: use fixtures until 401 (M5, Day 7)
  - Phase 0 built: `POST /uploads` takes JSON metadata (kind, content type, size) and returns the upload record; `GET /uploads/{id}/link` returns a short-lived link. Bytes go to Blob later (M5, task 401).

### Day 3: Wed 2 Dec (Phase 2), 7 SP
- **203** (3 SP, tier A) Engineer Copilot chat UI: ticket context chip, streaming, photo via upload widget, record / citation / action cards
  - Where: frontend: src/features/engineer/copilot
  - Done when: Restricted citation never rendered for uncertified user
  - Depends: use fixtures until 185 (M3, Day 2)
  - Phase 0 built: `/copilot/sessions`, `/messages` and `/stream` answer fixed data with one citation.
- **528** (3 SP, tier A) UX wireframes: customer chat, engineer screen, lead dashboard, admin (360 px first)
  - Where: frontend: docs/ (wireframes)
  - Done when: Wireframes for all screens reviewed by team
- **697** (1 SP, tier B) Runtime config endpoint consumed by the app: feature flags, languages, limits; no constants in the UI
  - Where: frontend: src/api + src/lib (runtime config)
  - Done when: Flag change shows in the app without a build
  - Depends: use fixtures until 690 (M2, Day 3)
  - Phase 0 built: `GET /api/v1/config/runtime` returns `{flags, languages, limits}`; the language list is still `TODO-M1`.

### Day 4: Thu 3 Dec (Phase 2), 7 SP
- **214** (2 SP, tier A) Admin: users, certifications, customer contacts, cost threshold
  - Where: frontend: src/features/admin
  - Done when: Threshold change is admin-only
  - Depends: use fixtures until 114 (M3, Day 2)
  - Phase 0 built: `/admin/users`, `/admin/certifications`, `/admin/contacts` and `GET`/`PUT /admin/config/{key}` answer (config is real, the rest is fixture data).
- **315** (3 SP, tier A) Customer chat UI: OTP login, streaming chat, quick-reply chips, photo, summary card, ticket cards
  - Where: frontend: src/features/customer-chat
  - Done when: Works on a phone browser end to end
  - Depends: use fixtures until 301 (M3, Day 6)
  - Phase 0 built: login with a one-time code: `POST /auth/otp/request` then `/auth/otp/verify` (phone or email). In dev the code is printed in the backend window. The refresh token is an httpOnly cookie; call `POST /auth/refresh` with credentials.
- **571** (2 SP, tier A) Streaming hook (SSE) for chat, notifications and ticket status with reconnect and resume
  - Where: frontend: src/api + src/hooks (useSSE)
  - Done when: Chat keeps streaming after a dropped connection
  - Phase 0 built: all three streams (`/chat/threads/{id}/stream`, `/copilot/sessions/{id}/stream`, `/notifications/stream`) send `id`, `event` and JSON `data`, then end with `done`. Build reconnect and resume on top.

### Day 5: Fri 4 Dec (Phase 3), 7 SP
- **211** (3 SP, tier A) Lead ticket board (priority, status, SLA risk filters) + Ticket 360 timeline view
  - Where: frontend: src/features/lead
  - Done when: Lead can open any ticket’s full trace
  - Depends: use fixtures until 118 (M3, Day 6)
  - Phase 0 built: `GET /lead/board` and `/lead/exceptions` answer fixed data; `GET /tickets/{id}/timeline` gives two events.
- **660** (2 SP, tier B) PWA service worker: offline shell, prefetch assigned jobs and visit packs, offline banner
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Open job loads with no network
  - After your own: 202
  - Phase 0 built: `POST /sync/batch` answers every operation as applied.
- **713** (2 SP, tier B) Storage resilience: request persistent storage, quota guard, compression, crash-safe writes, automatic re-prefetch if the browser clears data
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Draft survives a forced app kill
  - After your own: 660

### Day 6: Sat 5 Dec (Phase 3), 7 SP
- **403** (1 SP, tier B) Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge — login, chat, upload, Copilot, close-out
  - Where: docs/ (device test notes) + frontend tests
  - Done when: Checklist green on 3 devices
  - After your own: 205, 402
- **582** (3 SP, tier B) Frontend tests: component tests + Playwright end-to-end for customer chat, engineer Finish job and lead cost approval
  - Where: frontend: tests/ (unit and e2e)
  - Done when: Three end-to-end flows pass against the dev backend
  - After your own: 204, 212
- **661** (3 SP, tier B) Local drafts for the Finish wizard + queued photo uploads and sends with background sync and retry
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Draft survives reload; queue syncs when back online
  - After your own: 660, 204
  - Phase 0 built: `POST /sync/batch` answers every operation as applied.

### Day 7: Sun 6 Dec (Phase 4), 7 SP
- **215** (1 SP, tier B) [Phase 2] Metric tiles read the latest eval-run JSON
  - Where: frontend: src/features/lead
  - Done when: Numbers match eval report
  - Depends: use fixtures until 221 (M5, Day 7)
- **645** (3 SP, tier B) After-photo capture in the app only (no gallery) + QR / serial scan that must match the ticket asset + capture details sent with the photo
  - Where: frontend: src/features/engineer/finish
  - Done when: Gallery upload not offered for the after photo; wrong QR blocks submit
  - Depends: use fixtures until 641 (M5, Day 9)
  - After your own: 402
- **712** (3 SP, tier B) Sync engine: connectivity detection, exponential backoff with jitter, resumable chunked uploads, failure classification (retry or reject), automatic replay
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Queue drains by itself after reconnect; permanent failures are classified
  - Depends: use fixtures until 711 (M2, Day 9)
  - After your own: 661
  - Phase 0 built: `POST /sync/batch` answers every operation as applied.

### After 6 Dec (rest of the scope)

**Mon 7 Dec** (Day 8), 7 SP
- **213** (2 SP, tier B) Escalations inbox + audit log view with Undo
  - Where: frontend: src/features/lead
  - Done when: Undo visible and audited
  - Depends: use fixtures until 143 (M2, Day 7)
  - Phase 0 built: `GET /audit` and `POST /audit/{id}/undo` answer fixed data.
- **334** (1 SP, tier B) Feedback capture (rating + remark) in chat; shown on Ticket 360
  - Where: frontend: src/features/customer-chat
  - Done when: Feedback stored with ticket
  - Depends: use fixtures until 331 (M2, Day 4)
  - Phase 0 built: `POST /tickets/{id}/feedback` accepts a rating and a comment.
- **363** (2 SP, tier B) Customer phone + email linking, contact management by admin
  - Where: frontend: src/features/admin
  - Done when: Customer can log in by either
  - Depends: use fixtures until 361 (M2, Day 9)
  - Phase 0 built: phone and email already work as login identifiers; contact management is the admin endpoints above.
- **648** (2 SP, tier B) Finish wizard step: "fix did not work" form with the required fields
  - Where: frontend: src/features/engineer/finish
  - Done when: Form maps one to one to the failure API
  - Depends: use fixtures until 622 (M3, Day 9)
  - After your own: 204

**Tue 8 Dec** (Day 9), 7 SP
- **168** (2 SP, tier B) retrieval_logs + KB admin page (documents, status, re-ingest button)
  - Where: frontend: src/features/lead
  - Done when: Lead sees which chunks the AI used for any answer
  - Depends: use fixtures until 162 (M1, Day 4)
  - Phase 0 built: `/kb/documents`, `/kb/sections/{chunk_id}` and `/kb/retrieval-logs` answer from fixtures.
- **382** (2 SP, tier B) Bot analytics: drop-off per slot, completion time, CSAT trend
  - Where: frontend: src/features/lead (analytics) + backend: the module's `router.py`
  - Done when: Tiles on lead dashboard
- **572** (1 SP, tier B) Recommendation card on ticket detail: earlier fix, parts and how many times the same issue came again
  - Where: frontend: src/features/engineer (ticket detail) + src/features/learning
  - Done when: Second ticket with the same fault shows the earlier fix
  - Depends: use fixtures until 565 (M1, Day 13)
  - After your own: 202
- **605** (1 SP, tier B) Deploy frontend to Static Web Apps with environment config; smoke test on phone and laptop
  - Where: frontend: .github/workflows + staticwebapp.config.json
  - Done when: Customer, engineer and lead screens load on the deployed URL
  - Depends: use fixtures until 603 (M5, Day 5)
  - After your own: 104
- **657** (1 SP, tier B) Consent line and privacy notice in upload and location permission flow
  - Where: frontend: src/features/images
  - Done when: Consent captured before the first photo
  - Depends: use fixtures until 655 (M2, Day 8)

**Wed 9 Dec** (Day 10), 7 SP
- **324** (3 SP, tier B) Engineer UI: offers inbox + Kanban (To-do, In progress, Review, Done)
  - Where: frontend: src/features/engineer
  - Done when: Reject requires reason
  - Depends: use fixtures until 323 (M3, Day 11)
- **647** (2 SP, tier B) Customer proof screen at sign-off: before and after photos, parts used, engineer name, then the OTP
  - Where: frontend: src/features/engineer/finish
  - Done when: Customer cannot enter the OTP before seeing the evidence
  - After your own: 645, 204
- **710** (2 SP, tier B) Deterministic conflict rules: notes, photos, chats and failure reports are append-only; drafts merge by field clock; state changes are server-authoritative; superseded...
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Same input always gives the same result
  - Depends: use fixtures until 711 (M2, Day 9)
  - After your own: 661

**Thu 10 Dec** (Day 11), 7 SP
- **342** (3 SP, tier B) Admin panel: users/roles, customer session trace (bot → agent → engineer)
  - Where: frontend: src/features/admin
  - Done when: One screen tells the whole story
  - Depends: use fixtures until 118 (M3, Day 6)
- **650** (3 SP, tier B) Lead exception queue (money, safety, legal, proof flags only) + read-only learning report; location visible here only
  - Where: frontend: src/features/lead (exception queue, learning report)
  - Done when: Queue shows only exceptions; digest opens from the queue
  - Depends: use fixtures until 627 (M2, Day 14); use fixtures until 646 (M2, Day 10)
  - Phase 0 built: `GET /lead/exceptions` and `GET /learning/report` answer fixed data.
- **682** (1 SP, tier C) Offline tests: draft survives reload, queue syncs, duplicate send does not duplicate
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Three offline scenarios pass
  - After your own: 661

**Fri 11 Dec** (Day 12), 4 SP
- **573** (1 SP, tier C) Accessibility + performance pass on mobile (Lighthouse mobile score at least 90, 44 px targets, contrast)
  - Where: frontend: src/components + src/styles
  - Done when: Report attached; blockers fixed
  - After your own: 582
- **588** (1 SP, tier C) Bug triage and fixes before Phase 1 demo (own area)
  - Where: frontend: your own area
  - Done when: No open blocker in own area
  - Depends: use fixtures until 583 (M5, Day 15)
- **683** (2 SP, tier C) Proof tests: blurry photo, reused photo, wrong QR, far-away location
  - Where: tests/ in backend + frontend
  - Done when: Each case is flagged or blocked as designed
  - Depends: needs 642 (M5, Day 9)
  - After your own: 645

**Mon 14 Dec** (Day 15), 2 SP
- **232** (2 SP, tier C) Demo script (starts in the customer chat), 3 scenarios, two rehearsals
  - Where: docs/ (one-page note in the repo)
  - Done when: Demo runs in < 12 min without edits
  - Depends: needs 223 (M5, Day 14)

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 582, they need 712, they need 713, you need 101, you need 221, you need 223 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | you need 114, you need 117, you need 118, you need 185, you need 192, you need 301 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | you need 143, you need 144, you need 331, you need 361, you need 627, you need 646 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | you need 162, you need 565 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | Contract changes, migrations, blockers, new packages, reviews of contract and migration pull requests | Channel. M1 answers within 2 hours. |

## 7. How to check your work is done
A task is Done when **all** are true:
1. Its **Done when** check above passes.
2. You wrote or updated a test. Tests pass locally and in CI.
3. Your pull request is approved by a teammate and merged to `main`.
4. README or docs are updated if you changed how something is used.
5. You added your row to `CHANGELOG.md`.
6. You set the task to Done in SSOT section 6.
7. You posted `HANDOVER` if anyone depends on it.

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Thu 3 Dec) and 2 (Sat 5 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

## 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the frontend repo.
2. Follow README steps 1 to 5.
3. Start the app in **mock mode**. Open each of the four role shells.
4. Run the unit tests and the Playwright smoke test.
5. Point the app at the real backend: set `VITE_API_URL` to the backend host (ask M1 for it; the API base is `/api/v1`). Log in with the dev login, and with a phone number or email plus the one-time code.
6. Post `READY` or `BLOCKED <why>` in the channel.

## 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- No vectors in Postgres. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
