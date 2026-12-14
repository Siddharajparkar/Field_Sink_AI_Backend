# Guide for M4 Priyanshu

**Deadline:** Sun 20 Dec 2026, everything done. **Start:** Mon 7 Dec, 09:30, after Phase 0 (tag `phase0-v1`, built by M1 on Sun 6 Dec night). You work all 14 days, Mon 7 to Sun 20 Dec.
**Your work:** 46 tasks, 94 SP. All of it is planned by Day 14 (Sun 20 Dec).

## 1. Your scope
You own **the complete frontend**: customer chat, engineer screens (jobs, Copilot, Finish wizard, offers), lead screens (board, Ticket 360, approvals, audit, KB admin, exception queue), admin screens, the PWA, offline drafts and sync, accessibility and the frontend tests.

## Frontend changes in this version (M4 read first)
1. **New page: Knowledge upload** (task 728). Admin and lead only. Pick files, upload, see ingestion status and errors. Sits next to the KB admin page (task 168). Needs backend 727. Build in mock mode first.
2. **API prefix is `/api`.** The built app is served by the backend on the same address, so no CORS and no separate frontend host. Set the API base path to `/api`.
3. **No Static Web Apps.** Tasks 104 and 605 now only build, test and publish the `dist` folder. The backend CI copies it (task 726). Remove `staticwebapp.config.json`.
4. **Estimate screens show the working.** Line items, hours, parts, totals, priority. Show a **Needs review** badge when the checker could not fix the estimate (task 175).
5. **Approval screen (task 212)** shows the same working, so the lead can see why the cost is over the threshold.
6. **OTP is gone.** The Finish wizard sends an in-app review request. The customer proof screen (647) ends with stars, a written review and "Is the problem fixed?" plus Submit. Task 729 adds a notification bell and alert banner for all roles.
7. **Separate entry per role (task 730).** No role cards or role picker. The account decides which app opens. Customer login: registered phone number + email.
8. **No other change** to the other existing screens. Contract C1 gets the new upload and ingestion-run endpoints (additive).

## 2. What you own
**Folders:**
- frontend repo (everything)
- `contracts/` copies are read-only for you

**Tables:** none (the frontend never touches the database)

**Contracts:** You consume C1, C4, C5, C7. You approve any change to C1 and C4.

Only you change what you own. If someone else needs a change, they ask you or open a pull request that you review.

## 3. What you get from Phase 0
- Frontend repo with routes and guards for the four roles, the generated API client, mock mode from fixtures, login stub, layout components, runtime config loader, Vitest and Playwright set up, CI green.
- The API file (C1), states file (C4), config registry (C5) and fixtures (C7) in `contracts/`.
- **You can build every screen without the backend.** Switch to the real backend when your guide says so.

## 4. What you depend on, and who depends on you

**You need:**

| Your task | Needs | From | Ready on | If late |
|---|---|---|---|---|
| 204 | 192 engineer_review interrupt + confirm API (edit... | M3 Fatema | Day 2 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 204 | 331 Customer review at job end: in-app notification +... | M2 Gauri | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 402 | 401 Upload API & service: POST /uploads, magic-byte... | M5 Deepali | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 104 | 101 Provision Azure resource group (India regions)... | M5 Deepali | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 212 | 144 Approvals: 144a create approval + due time (D3)... | M2 Gauri | Day 3 (Wed 9 Dec) | Build against the contract and fixtures until it is ready |
| 729 | 117 Notifications table + SSE stream + “ticket done /... | M3 Fatema | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 203 | 185 Engineer Copilot API: SSE endpoint, ticket scope... | M3 Fatema | Day 2 (Tue 8 Dec) | Build against the contract and fixtures until it is ready |
| 214 | 114 RBAC dependency (customer, engineer, lead, admin)... | M3 Fatema | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 316 | 117 Notifications table + SSE stream + “ticket done /... | M3 Fatema | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 697 | 690 Config service: typed schema with bounds... | M2 Gauri | Day 1 (Mon 7 Dec) | Build against the contract and fixtures until it is ready |
| 211 | 118 Ticket 360 timeline API: ticket_events +... | M3 Fatema | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 315 | 301 Customer login with the registered phone number +... | M3 Fatema | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 215 | 221 Eval harness: replay 60 tickets (40 dev / 20... | M5 Deepali | Day 6 (Sat 12 Dec) | Build against the contract and fixtures until it is ready |
| 645 | 641 Private Blob storage by ticket, SHA-256 +... | M5 Deepali | Day 10 (Wed 16 Dec) | Build against the contract and fixtures until it is ready |
| 712 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 8 (Mon 14 Dec) | Build against the contract and fixtures until it is ready |
| 334 | 331 Customer review at job end: in-app notification +... | M2 Gauri | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 728 | 727 Backend upload API (admin and lead only): store... | M1 Siddharaj | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 213 | 143 Undo endpoint with version-conflict detection... | M2 Gauri | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 648 | 622 Failure capture API: engineer "fix did not work"... | M3 Fatema | Day 10 (Wed 16 Dec) | Build against the contract and fixtures until it is ready |
| 657 | 655 Consent records and privacy notice versions... | M2 Gauri | Day 9 (Tue 15 Dec) | Build against the contract and fixtures until it is ready |
| 168 | 162 Hybrid retrieval in PostgreSQL: one SQL for... | M1 Siddharaj | Day 4 (Thu 10 Dec) | Build against the contract and fixtures until it is ready |
| 566 | 564 Duplicate outcome: do not ingest; link the work... | M1 Siddharaj | Day 9 (Tue 15 Dec) | Take the next task and raise a blocker |
| 572 | 565 Recurring-issue recommendation: Triage and... | M1 Siddharaj | Day 14 (Sun 20 Dec) | Build against the contract and fixtures until it is ready |
| 324 | 323 Offers: accept / reject with reason, 30-min... | M3 Fatema | Day 13 (Sat 19 Dec) | Build against the contract and fixtures until it is ready |
| 605 | 603 Release checklist, rollback steps and smoke tests... | M5 Deepali | Day 5 (Fri 11 Dec) | Build against the contract and fixtures until it is ready |
| 232 | 223 Tuning loop with agent owners; freeze prompts... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |
| 342 | 118 Ticket 360 timeline API: ticket_events +... | M3 Fatema | Day 7 (Sun 13 Dec) | Build against the contract and fixtures until it is ready |
| 710 | 711 Sync API: batch apply, state-machine validation... | M2 Gauri | Day 8 (Mon 14 Dec) | Build against the contract and fixtures until it is ready |
| 650 | 627 Weekly transparency report (read-only, no action... | M2 Gauri | Day 10 (Wed 16 Dec) | Build against the contract and fixtures until it is ready |
| 650 | 646 Proof enforcement in Finish: after photo... | M2 Gauri | Day 11 (Thu 17 Dec) | Build against the contract and fixtures until it is ready |
| 681 | 633 Shadow mode: run full RAG in the background for... | M1 Siddharaj | Day 12 (Fri 18 Dec) | Take the next task and raise a blocker |
| 681 | 632 Staleness: cases store source document versions... | M1 Siddharaj | Day 12 (Fri 18 Dec) | Take the next task and raise a blocker |
| 683 | 642 Reuse and anomaly detection: same photo on... | M5 Deepali | Day 10 (Wed 16 Dec) | Take the next task and raise a blocker |

**Others need from you:**

| Your task | Needed by | For | Ready on |
|---|---|---|---|
| 104 Frontend CI: lint, type-check, test, npm build... | M2 Gauri | 726 | Day 2 (Tue 8 Dec) |
| 713 Storage resilience: request persistent storage... | M5 Deepali | 714 | Day 6 (Sat 12 Dec) |
| 712 Sync engine: connectivity detection, exponential... | M5 Deepali | 714 | Day 7 (Sun 13 Dec) |
| 582 Frontend tests: component tests + Playwright... | M5 Deepali | 583 | Day 8 (Mon 14 Dec) |
| 566 Continuous-ingestion tests: same case twice... | M5 Deepali | 583 | Day 10 (Wed 16 Dec) |

## 5. What to do each day, and where
Each line is `task number (SP)`, the task, the folder, and **the check that proves it is done**. Do the tasks in order. Finish a task completely before the next one.

### Day 1: Mon 7 Dec (Phase 1), 7 SP
- **202** (3 SP, tier A) My jobs list + ticket detail with visit pack (procedure, parts, tools, hours, priority, SLA clock)
  - Where: frontend: src/features/engineer
  - Done when: Mobile-first, works at 375 px
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **204** (2 SP, tier A) One Finish job wizard: notes -> AI log review -> request customer review (in-app alert) / customer unavailable
  - Where: frontend: src/features/engineer/finish
  - Done when: Cannot reach IN_REVIEW without a confirmed visit log (API 409)
  - Why: Users need a clear screen for this step.
  - How (sub-tasks):
    1. Build against the API file in mock mode.
    2. Use the shared components.
    3. Check on a 360 px screen.
    4. Add a component test.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 192 (M3, Day 2); use fixtures until 331 (M2, Day 4)
- **402** (2 SP, tier A) Upload widget: camera / gallery / file / drag-drop / paste, client resize, progress, retry
  - Where: frontend: src/features/images
  - Done when: Camera opens directly on Android Chrome and iOS Safari
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 401 (M5, Day 4)

### Day 2: Tue 8 Dec (Phase 1), 7 SP
- **104** (2 SP, tier A) Frontend CI: lint, type-check, test, npm build; publish the dist folder as a build artifact for the backend CI (no Static Web Apps)
  - Where: frontend: .github/workflows (build + artifact)
  - Done when: CI runs lint, type-check, tests and npm build; the dist folder is published as a build artifact
  - Why: The frontend CI only builds and tests. The backend CI ships it.
  - How (sub-tasks):
    1. Add a workflow: install, lint, type-check, test, `npm run build`.
    2. Upload `dist` as a build artifact.
    3. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 101 (M5, Day 1)
- **205** (2 SP, tier A) Mobile-first design system: 360 px → desktop layouts, 44 px touch targets, bottom nav, PWA manifest
  - Where: frontend: src/components + src/styles
  - Done when: All screens pass the device checklist
  - Why: Users need a clear screen for this step.
  - How (sub-tasks):
    1. Build against the API file in mock mode.
    2. Use the shared components.
    3. Check on a 360 px screen.
    4. Add a component test.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **212** (2 SP, tier A) Approvals queue: draft work orders over the cost threshold (money only), cost breakdown, one-click decide
  - Where: frontend: src/features/lead (approvals)
  - Done when: Costly-ticket demo path works
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 144 (M2, Day 3)
- **730** (1 SP, tier A) Separate entry and app shell per role (customer, engineer, lead, admin). No role cards and no role picker; the account decides the app
  - Where: frontend: src/app (route and nav registries)
  - Done when: Each role sees only its own screens after login
  - Why: Users need a clear screen for this step.
  - How (sub-tasks):
    1. Build against the API file in mock mode.
    2. Use the shared components.
    3. Check on a 360 px screen.
    4. Add a component test.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.

### Day 3: Wed 9 Dec (Phase 1), 7 SP
- **528** (3 SP, tier A) UX wireframes: customer chat, engineer screen, lead dashboard, admin (360 px first)
  - Where: frontend: docs/ (wireframes)
  - Done when: Wireframes for all screens reviewed by team
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Publish the result in the repo.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **571** (2 SP, tier A) Streaming hook (SSE) for chat, notifications and ticket status with reconnect and resume
  - Where: frontend: src/api + src/hooks (useSSE)
  - Done when: Chat keeps streaming after a dropped connection
  - Why: People need to see change as it happens.
  - How (sub-tasks):
    1. Write the event.
    2. Push over SSE.
    3. Reconnect and resume on drop.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **729** (2 SP, tier A) Notification bell + in-app alert banner for all roles (review request, approval needed, offers, escalations); reads the notifications stream
  - Where: frontend: src/components + src/hooks (notifications)
  - Done when: Alert appears live and links to the right screen
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 117 (M3, Day 1)

### Day 4: Thu 10 Dec (Phase 2), 7 SP
- **203** (3 SP, tier A) Engineer Copilot chat UI: ticket context chip, streaming, photo via upload widget, record / citation / action cards
  - Where: frontend: src/features/engineer/copilot
  - Done when: Restricted citation never rendered for uncertified user
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 185 (M3, Day 2)
- **214** (2 SP, tier A) Admin: users, certifications, customer contacts, cost threshold
  - Where: frontend: src/features/admin
  - Done when: Threshold change is admin-only
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 114 (M3, Day 1)
- **316** (1 SP, tier A) Live ticket status in chat (SSE): triaged, engineer assigned, in progress, done
  - Where: frontend: src/features/customer-chat
  - Done when: Status changes appear within 3 s
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 117 (M3, Day 1)
- **697** (1 SP, tier B) Runtime config endpoint consumed by the app: feature flags, languages, limits; no constants in the UI
  - Where: frontend: src/api + src/lib (runtime config)
  - Done when: Flag change shows in the app without a build
  - Why: Business values change. Code must not.
  - How (sub-tasks):
    1. Add the keys to the config registry.
    2. Read them through the service.
    3. Add a test that fails on a hard-coded number.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 690 (M2, Day 1)

### Day 5: Fri 11 Dec (Phase 2), 7 SP
- **211** (3 SP, tier A) Lead ticket board (priority, status, SLA risk filters) + Ticket 360 timeline view
  - Where: frontend: src/features/lead
  - Done when: Lead can open any ticket’s full trace
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 118 (M3, Day 7)
- **315** (3 SP, tier A) Customer chat UI: phone + email login, streaming chat, quick-reply chips, photo, summary card, ticket cards
  - Where: frontend: src/features/customer-chat
  - Done when: Works on a phone browser end to end
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 301 (M3, Day 7)
- **403** (1 SP, tier B) Device test pass: Android Chrome, iOS Safari, laptop Chrome/Edge — login, chat, upload, Copilot, close-out
  - Where: docs/ (device test notes) + frontend tests
  - Done when: Checklist green on 3 devices
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 205, 402

### Day 6: Sat 12 Dec (Phase 2), 7 SP
- **660** (2 SP, tier B) PWA service worker: offline shell, prefetch assigned jobs and visit packs, offline banner
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Open job loads with no network
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 202
- **661** (3 SP, tier B) Local drafts for the Finish wizard + queued photo uploads and sends with background sync and retry
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Draft survives reload; queue syncs when back online
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 660, 204
- **713** (2 SP, tier B) Storage resilience: request persistent storage, quota guard, compression, crash-safe writes, automatic re-prefetch if the browser clears data
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Draft survives a forced app kill
  - Why: Engineers work where signal is poor. Work must not be lost.
  - How (sub-tasks):
    1. Save to local storage first.
    2. Queue sends.
    3. Retry with backoff.
    4. Make every send safe to repeat.
    5. Test with the network off.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 660

### Day 7: Sun 13 Dec (Phase 3), 7 SP
- **215** (1 SP, tier B) [Phase 2] Metric tiles read the latest eval-run JSON
  - Where: frontend: src/features/lead
  - Done when: Numbers match eval report
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 221 (M5, Day 6)
- **645** (3 SP, tier B) After-photo capture in the app only (no gallery) + QR / serial scan that must match the ticket asset + capture details sent with the photo
  - Where: frontend: src/features/engineer/finish
  - Done when: Gallery upload not offered for the after photo; wrong QR blocks submit
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 641 (M5, Day 10)
  - After your own: 402
- **712** (3 SP, tier B) Sync engine: connectivity detection, exponential backoff with jitter, resumable chunked uploads, failure classification (retry or reject), automatic replay
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Queue drains by itself after reconnect; permanent failures are classified
  - Why: Closing, reopening and syncing work must be safe to repeat and easy to reverse.
  - How (sub-tasks):
    1. Write the job or endpoint.
    2. Make every write idempotent.
    3. Write an audit entry with a before snapshot.
    4. Test the repeat call and the undo.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 711 (M2, Day 8)
  - After your own: 661

### Day 8: Mon 14 Dec (Phase 3), 7 SP
- **334** (1 SP, tier B) Review form data on Ticket 360: rating, remark, fixed yes/no (the form itself is FSA-647)
  - Where: frontend: src/features/customer-chat
  - Done when: Feedback stored with ticket
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 331 (M2, Day 4)
- **582** (3 SP, tier B) Frontend tests: component tests + Playwright end-to-end for customer chat, engineer Finish job and lead cost approval
  - Where: frontend: tests/ (unit and e2e)
  - Done when: Three end-to-end flows pass against the dev backend
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 204, 212
- **728** (3 SP, tier B) Knowledge upload page (admin and lead only): pick files, upload, see ingestion status and errors
  - Where: frontend: src/features/lead (knowledge upload)
  - Done when: Page hidden for other roles; upload and status work against mock and real API
  - Why: A simple page replaces command-line ingestion.
  - How (sub-tasks):
    1. Build one page under the lead and admin area.
    2. File picker, upload button, status list with errors.
    3. Hide it from other roles.
    4. Build in mock mode first.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 727 (M1, Day 7)

### Day 9: Tue 15 Dec (Phase 3), 7 SP
- **213** (2 SP, tier B) Escalations inbox + audit log view with Undo
  - Where: frontend: src/features/lead
  - Done when: Undo visible and audited
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 143 (M2, Day 7)
- **363** (2 SP, tier B) Customer phone + email registered by admin (this is the login identity), contact management by admin
  - Where: frontend: src/features/admin
  - Done when: Customer can log in by either
  - Why: Access and privacy must be right from the start.
  - How (sub-tasks):
    1. Check the role in a dependency.
    2. Store only hashes.
    3. Write tests for the wrong role and for expired codes.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **648** (2 SP, tier B) Finish wizard step: "fix did not work" form with the required fields
  - Where: frontend: src/features/engineer/finish
  - Done when: Form maps one to one to the failure API
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 622 (M3, Day 10)
  - After your own: 204
- **657** (1 SP, tier B) Consent line and privacy notice in upload and location permission flow
  - Where: frontend: src/features/images
  - Done when: Consent captured before the first photo
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 655 (M2, Day 9)

### Day 10: Wed 16 Dec (Phase 3), 7 SP
- **168** (2 SP, tier B) retrieval_logs + KB admin page (documents, status, re-ingest button); the upload page is FSA-728
  - Where: frontend: src/features/images
  - Done when: Lead sees which chunks the AI used for any answer
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 162 (M1, Day 4)
- **382** (2 SP, tier B) Bot analytics: drop-off per slot, completion time, CSAT trend
  - Where: frontend: src/features/lead (analytics) + backend: app/api/v1
  - Done when: Tiles on lead dashboard
  - Why: Agents carry the business thinking (brief rule 4).
  - How (sub-tasks):
    1. Build the node.
    2. Read prompts and rules from config.
    3. Use tools through the MCP client.
    4. Add a Fake-LLM test for a good path and a failure path.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **566** (2 SP, tier C) Continuous-ingestion tests: same case twice ingests once, reworded case is not ingested, new case ingests only after it passes the automatic gates
  - Where: backend: tests/ (continuous ingestion)
  - Done when: All three cases pass in CI
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 564 (M1, Day 9)
- **572** (1 SP, tier B) Recommendation card on ticket detail: earlier fix, parts and how many times the same issue came again
  - Where: frontend: src/features/engineer (ticket detail) + src/features/learning
  - Done when: Second ticket with the same fault shows the earlier fix
  - Why: The system must learn from closed jobs with no human step, and must not learn wrong things.
  - How (sub-tasks):
    1. Write the job or check in the learning module.
    2. Put every threshold in config.
    3. Log each decision.
    4. Add a test for the good case and the bad case.
    5. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 565 (M1, Day 14)
  - After your own: 202

### Day 11: Thu 17 Dec (Phase 4), 7 SP
- **324** (3 SP, tier B) Engineer UI: offers inbox + Kanban (To-do, In progress, Review, Done)
  - Where: frontend: src/features/engineer
  - Done when: Reject requires reason
  - Why: Money, safety and priority decisions need clear rules.
  - How (sub-tasks):
    1. Put rules in config or data.
    2. Write the rule evaluator.
    3. Test the edge cases.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 323 (M3, Day 13)
- **605** (1 SP, tier B) Frontend smoke test on the single server: open customer, engineer, lead and admin screens from the served build on phone and laptop
  - Where: frontend: tests/ (smoke on the served build)
  - Done when: Customer, engineer and lead screens load on the deployed URL
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 603 (M5, Day 5)
  - After your own: 104
- **647** (2 SP, tier B) Customer proof and review screen: before and after photos, parts used, engineer name, then stars + review + "Is the problem fixed?" + Submit
  - Where: frontend: src/features/engineer/finish
  - Done when: Customer cannot submit a review before seeing the before and after photos
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 645, 204
- **682** (1 SP, tier C) Offline tests: draft survives reload, queue syncs, duplicate send does not duplicate
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Three offline scenarios pass
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 661

### Day 12: Fri 18 Dec (Phase 4), 7 SP
- **232** (2 SP, tier C) Demo script (starts in the customer chat), 3 scenarios, two rehearsals
  - Where: docs/ (one-page note in the repo)
  - Done when: Demo runs in < 12 min without edits
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Publish the result in the repo.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 223 (M5, Day 10)
- **342** (3 SP, tier B) Admin panel: users/roles, customer session trace (bot → agent → engineer)
  - Where: frontend: src/features/admin
  - Done when: One screen tells the whole story
  - Why: People need to see change as it happens.
  - How (sub-tasks):
    1. Write the event.
    2. Push over SSE.
    3. Reconnect and resume on drop.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 118 (M3, Day 7)
- **710** (2 SP, tier B) Deterministic conflict rules: notes, photos, chats and failure reports are append-only; drafts merge by field clock; state changes are server-authoritative; superseded...
  - Where: frontend: src/hooks/useOffline + src/lib (offline)
  - Done when: Same input always gives the same result
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 711 (M2, Day 8)
  - After your own: 661

### Day 13: Sat 19 Dec (Phase 4), 6 SP
- **354** (2 SP, tier C) Phase 2 deploy to the app server, demo, retro
  - Where: backend: .github/workflows + infra/
  - Done when: Demo: offer accept/reject + customer review
  - Why: The team must ship safely and the same way each time.
  - How (sub-tasks):
    1. Write the workflow or document.
    2. Run it once end to end.
    3. Record the result in SSOT.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
- **573** (1 SP, tier C) Accessibility + performance pass on mobile (Lighthouse mobile score at least 90, 44 px targets, contrast)
  - Where: frontend: src/components + src/styles
  - Done when: Report attached; blockers fixed
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - After your own: 582
- **650** (3 SP, tier B) Lead exception queue (money, safety, legal, proof flags only) + read-only learning report; location visible here only
  - Where: frontend: src/features/lead (exception queue, learning report)
  - Done when: Queue shows only exceptions; digest opens from the queue
  - Why: Images are evidence for the job and for learning. They must be safe and private.
  - How (sub-tasks):
    1. Check file type by content.
    2. Strip EXIF.
    3. Store in private Blob by ticket.
    4. Save hashes.
    5. Return short-lived links only.
    6. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: use fixtures until 627 (M2, Day 10); use fixtures until 646 (M2, Day 11)

### Day 14: Sun 20 Dec (Phase 4), 4 SP
- **681** (2 SP, tier C) Fast-path tests: wrong-fault-code case, stale case, failed case blocked, shadow disagreement
  - Where: backend: tests/ (fast path)
  - Done when: All four cases pass
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 633 (M1, Day 12); needs 632 (M1, Day 12)
- **683** (2 SP, tier C) Proof tests: blurry photo, reused photo, wrong QR, far-away location
  - Where: tests/ in backend + frontend
  - Done when: Each case is flagged or blocked as designed
  - Why: Proof that it works is part of the product.
  - How (sub-tasks):
    1. Write the test or run.
    2. Use the shared fixtures.
    3. Record the result and fix or log every failure in SSOT section 11.
    4. Open a pull request. Get one review. Merge. Post HANDOVER if someone needs it.
  - Depends: needs 642 (M5, Day 10)
  - After your own: 645

## 6. Who to coordinate with, for what, and how

| With | For what | How and when |
|---|---|---|
| M5 Deepali | they need 566, they need 582, they need 712, they need 713, you need 101, you need 221 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M3 Fatema | you need 114, you need 117, you need 118, you need 185, you need 192, you need 301 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M2 Gauri | they need 104, you need 143, you need 144, you need 331, you need 627, you need 646 and more | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
| M1 Siddharaj | you need 162, you need 564, you need 565, you need 632, you need 633, you need 727 | Channel message `HANDOVER` / `GOT IT`. Voice call if blocked more than 1 hour. |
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

**Phase gates for you:** at the end of each phase every task listed above for those days is Done. At Integration Day 1 (Sat 12 Dec) and 2 (Wed 16 Dec) you fix any failed step in your area the same day. See Part 5 of the master file.

## 8. First-run check (do it first on Day 1, 10 minutes)
1. Pull `main` of the frontend repo.
2. Follow README steps 1 to 5.
3. Start the app in **mock mode**. Open each of the four role shells.
4. Run the unit tests and the Playwright smoke test.
5. Point the app at the real backend (ask M1 for the URL). Log in with the dev login.
6. Post `READY` or `BLOCKED <why>` in the channel.

## 9. Daily routine
Stand-up 09:30. Pull `main` 09:40 and 13:30. Merge window closes 18:00. End-of-day update 18:30. Full rules: Part 7. Blockers: post within 30 minutes. Never wait idle: use fixtures or take the next task.

## Stretch tasks (not scheduled; do them only if you finish early)
- 588 (1 SP) Bug triage and fixes before Phase 1 demo (own area)

## 10. Rules to remember
- No shell scripts. Python or Node programs only.
- Knowledge vectors live in PostgreSQL (pgvector, `kb.chunks`). No separate vector database. Row level security is on: every database call sets the user context. No hard-coded business numbers or messages: use config and templates.
- Mocks only in dev. The production profile refuses them.
- Contracts change only by Part 6.4.
- Never commit secrets.
