# Frontend: The Engineer Screens (jobs, board, calendar, FIXORA, finish, profile)

## 1. What this part is, in simple words
The field engineer's workspace in `src/features/engineer`: see offered and accepted jobs, accept or decline, start a visit, ask **FIXORA** for help, record the work, take an after photo, and ask the customer to review. It keeps working offline for notes and drafts.

## 2. Diagram
```mermaid
flowchart TD
  A["Engineer screens<br/>My jobs, Job board, Calendar,<br/>Job detail, FIXORA, Finish wizard"] --> API["API client<br/>engineer jobs, offers, visit pack<br/>start, hold, resume, hand-back<br/>copilot sessions and SSE stream<br/>notes, log, verify asset, review"]
  API --> B[("Backend /api/v1")]
  A -.->|"offline"| OB["drafts + outbox"] -->|"POST sync/batch"| B
```

## 3. Screens and features
| Screen | File | Route | API | What it does |
|---|---|---|---|---|
| My jobs | `jobs/JobsList.tsx` (`EngineerHome`) | `/engineer` | `GET /engineer/jobs` | Today, Upcoming, In review; closed jobs live in Solved tickets; cards (`JobCard`) with `SlaBadge` countdown (the due time is computed by the backend) |
| Offers | `OfferActions.tsx`, `ReasonDialog.tsx` | in lists | `POST /engineer/offers/{id}/accept`, `POST /engineer/offers/{id}/reject`, `GET /engineer/decline-categories` | accept, or decline with a reason category set by the lead; the row folds away when the ticket goes to someone else (first-come-first-served) |
| Job board | `board/JobBoard.tsx` | `/engineer/board` | `GET /engineer/jobs` | read-only Kanban: To-do, In progress, Review, Done from real job states. No drag: the backend state machine owns transitions |
| Job detail | `jobs/JobDetail.tsx` | `/engineer/jobs/:id` | `GET /engineer/jobs/{id}/visit-pack`, `GET /tickets/{id}/timeline`, `POST /engineer/jobs/{id}/start`, `/hold`, `/resume`, `/hand-back`, `GET /engineer/hold-categories` | visit pack (customer, machine, fault, parts, "seen before" proven fixes via `GET /tickets/{id}/seen-before`), start visit, put on hold, resume, hand back, reopened-job card (`ReopenedCard`: what did not work and what was done before) |
| Fix failed | `jobs/FixFailedDialog.tsx` | dialog | `POST /jobs/{id}/fix-failed` | tells the system the followed fix did not work (feeds the learning loop) |
| Reassignments | `jobs/MyReassignments.tsx` | in jobs | `GET /engineer/reassignments` | jobs that moved |
| FIXORA | `copilot/CopilotScreen.tsx`, `AnswerBlocks.tsx` | `/engineer/jobs/:id/copilot` | `POST /copilot/sessions`, `GET/POST /copilot/sessions/{id}/messages`, SSE `/copilot/sessions/{id}/stream`, `POST /copilot/actions/{id}/confirm` | chat about this ticket only; answer shown as parts (steps, warnings) when it has them; badge for the source: "Proven fix: same model and fault" (tier1), "Proven fix: a very similar problem" (tier2), "From the manuals" (tier3); citations open the section (`knowledge/SectionViewer` via `GET /kb/sections/{chunk_id}`); safety procedures shown word for word; follow-up buttons; photo attach; proposed actions (confirm button) are never run by the UI itself |
| Finish wizard | `finish/FinishWizard.tsx` | `/engineer/jobs/:id/finish` | `POST /jobs/{id}/notes`, `/draft-log`, `/confirm-log`, `/verify-asset`, `/request-review` | four steps: **Work notes**, **Review visit log** (AI draft edited and confirmed), **After photo** (camera only, asset label visible), **Finish job** (notify the customer) |
| Calendar | `calendar/CalendarPage.tsx` | `/engineer/calendar` | `GET /engineer/calendar` | accepted tickets on the day of the visit; "No visit time yet" list; offline "Saved copy" notice |
| Solved tickets | `history/SolvedTickets.tsx` | `/engineer/solved` | `GET /engineer/jobs?scope=solved`, timeline | closed tickets the engineer solved |
| Profile | `profile/Profile.tsx` | `/engineer/profile` | `GET /engineer/profile` | role, certificates (a valid one that ends within a set number of days shows "expiring soon"), assigned tickets, products they can service. Corrections are asked of the lead |
| Photos | `images/UploadWidget.tsx` | | `POST /uploads` | consent and kind |

## 4. Step by step: a job from offer to review
1. An offer arrives (notification bell, push over SSE). The engineer accepts (`accept`) or declines with a reason category.
2. Open the job: the visit pack shows what the backend knows (customer, asset, fault, estimate, "seen before").
3. **Start visit** (`/start`). Offline start or notes are queued if `flags.offline_sync` is on.
4. Ask FIXORA. The answer comes from the proven fix (tier 1 or 2) or the manuals (tier 3); if slow, the job facts only. Press a suggested action's confirm button only if it is right.
5. If the followed fix fails, press **Fix failed**.
6. **Finish**: type rough notes; the AI drafts a visit log (summary, hours, parts named in the notes, a root cause when exactly one fits); the engineer edits and confirms; take the after photo with the asset label (`verify-asset`); `request-review` notifies the customer.
7. A draft is saved locally at every step (`loadFinishDraft`), so a crash or reload restores it ("Draft restored").

## 5. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| runtime flag `offline_sync` | queue and replay writes offline | false in the registry (`flags.offline_sync`) | offline writes fail instead of queueing; already queued items are still replayed |
| `GET /engineer/decline-categories`, `hold-categories` | reasons list set by the lead | from the server | dialog empty |
| Backend `copilot.*`, `flags.fastpath_enabled` | FIXORA behaviour | see backend docs | |

## 6. Edge cases
| Problem | Handling | Where |
|---|---|---|
| No network | last copy shown as "Saved copy"; notes queued | `lib/offline/cache.ts`, `outbox.ts` |
| Another engineer took the offer | row folds away and list reloads | `OfferActions.tsx` |
| Browser killed during finish | draft restored | `lib/offline/drafts.ts` |
| Engineer opens another engineer's job | backend refuses | backend `facts.job_facts` |
| FIXORA cannot find a source | "No reliable source" text | backend fix path |
| Start before finish | wizard says "Start the visit first" | `FinishWizard.tsx` |
| After photo from the gallery | blocked, camera only | `UploadWidget.tsx` |
| Synced note rejected | kept in the outbox for the user to see | `outbox.ts` |
