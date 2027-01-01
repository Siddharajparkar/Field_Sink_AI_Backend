# Frontend: Service Lead and Admin Screens (all under the lead role)

## 1. What this part is, in simple words
There are three roles only: customer, engineer and **service lead**. The old Admin functions (team, contacts, settings) are now under the lead's "Administration" menu; there is no separate admin login. Code is in `src/features/lead`.

## 2. Diagram
```mermaid
flowchart TD
  A["Lead screens<br/>Overview, Ticket board, Ticket 360,<br/>Approvals, Escalations and audit,<br/>Reassignments, Analytics"] --> API["API client<br/>lead metrics, board, reassign<br/>approvals decide, audit undo<br/>dispatch"]
  K["Knowledge and Self learning<br/>Team, Contacts, Settings"] --> API2["API client<br/>kb uploads and documents<br/>learning overview and approvals<br/>admin users, contacts, config"]
  API --> B[("Backend /api/v1")]
  API2 --> B
```

## 3. Screens (route registry and nav)
| Screen | File | Route | API | What it does |
|---|---|---|---|---|
| Overview | `LeadHome.tsx` | `/lead` | `GET /lead/metrics`, `GET /lead/board` | cards: "Needs your decision" (work orders above the cost threshold and knowledge entries), "Waiting for customer review", "Escalations"; stat tiles; `reports/WeeklyReport.tsx` (`GET /lead/reports/weekly`, read only, what the system did by itself in 7 days) |
| Ticket board | `board/TicketBoard.tsx` | `/lead/board` | `GET /lead/board` | lanes group the statuses in the contract order (C4) |
| Ticket 360 | `ticket360/Ticket360.tsx`, `CustomerReview.tsx` | `/lead/tickets/:id` | `GET /tickets/{id}`, `GET /tickets/{id}/timeline`, `POST /tickets/{id}/dispatch` | everything about one ticket; an escalated ticket waiting for a person can be sent on to an engineer; customer review block |
| Approvals | `approvals/ApprovalsQueue.tsx` | `/lead/approvals` | `GET /approvals`, `POST /approvals/{id}/decide` | approve or reject work orders above `approval.cost_threshold`; the learned-fix approvals are in Knowledge |
| Escalations and audit | `escalations/Escalations.tsx` | `/lead/escalations` | `GET /lead/exceptions`, `GET /audit`, `POST /audit/{id}/undo` | two tabs: exceptions (low confidence, refused requests, SLA risk, failed fixes) and the audit log with **Undo** (409 when it can no longer be undone) |
| Reassignments | `reassignments/Reassignments.tsx`, `ReassignDialog.tsx` | `/lead/reassignments` | `GET /lead/reassignments`, `GET /lead/tickets/{id}/engineers`, `POST /lead/tickets/{id}/reassign` | reason board: every open ticket that changed hands, who had it and why; move a ticket in the states the server allows |
| Analytics | `analytics/Analytics.tsx` | `/lead/analytics` | `GET /lead/analytics` | chat, speed, rating and learning numbers counted in the database |
| Knowledge | `knowledge/KnowledgeAdmin.tsx` | `/lead/knowledge` | `GET /kb/documents`, `GET /kb/retrieval-logs`, `GET /learning/report`, `DELETE /kb/documents/{doc_id}`, `POST /kb/documents/{doc_id}/restore` | tab **Knowledge base**: documents, retrieval logs, remove and restore; only uploaded files can be replaced or removed here (learned cases and fault records belong to the learning loop) |
| Upload | `knowledge/UploadDocument.tsx` | in Knowledge | `POST /kb/uploads` | document type, title, product, access (public, engineer, restricted, lead) and certificates ("HV-1, RAD-2" becomes a list) |
| Ingestion runs | `knowledge/IngestionRuns.tsx` | in Knowledge | `GET /kb/ingestion-runs`, `POST /kb/ingestion-runs/{run_id}/retry` | waiting, loaded (passage count), unchanged, or failed with the step |
| Self learning | `knowledge/SelfLearning.tsx`, `PendingFixes.tsx`, `LearningPage.tsx` | `/lead/knowledge?view=self-learning` and `/lead/learning` | `GET /learning/overview`, `GET /learning/approvals`, `POST /learning/approvals/{id}/decide` | tab **Self learning**: how it learns (5 steps), 4 stat tiles, fast-path notice, **Pending fixes** (approve or reject), learned-fixes table with Recent, Older fix, Replaced by a newer fix labels, answer sources by tier, suggestions, state legend, and the "Staying up to date" card for the 120-day refresh |
| Team and users | `admin/TeamUsers.tsx` | `/lead/team` | `GET/POST /admin/users`, `PUT /admin/users/{id}`, `DELETE /admin/users/{id}/passkeys`, `GET/POST/PUT /admin/certifications` | create and edit users, certifications, reset passkeys |
| Customer contacts | `admin/CustomerContacts.tsx` | `/lead/contacts` | `GET/POST /admin/contacts`, `PUT /admin/contacts/{id}` | contacts of the customers |
| Settings | `admin/Settings.tsx` | `/lead/settings` | `GET /admin/config/{key}`, `PUT /admin/config/{key}`, `GET /config/runtime` | edit business rules and feature switches (for example `approval.cost_threshold`); the server validates the range, versions it and writes it to the audit log; a reason is required |
| Permission gate | `shared/PermissionGate.tsx` | | `GET /me` | hides a feature when `/me` does not list its operation id (`useCan`) |

## 4. Step by step: approving a learned fix
1. Knowledge, tab **Self learning**. Pending fixes lists fixes that passed the automatic evidence and safety checks.
2. The lead reads the fix, symptoms, cause and steps (personal data already removed).
3. Approve (`POST /learning/approvals/{id}/decide`): the fix goes on probation and becomes searchable; Reject: quarantined.
4. The table later shows its state, success counts and whether it is Recent, Older or Replaced.
Learning needs `flags.learning_enabled`; the refresh needs `learning.refresh_enabled` (both in Settings).

## 5. Step by step: undoing a change
1. Escalations, tab Audit. 2. Pick an entry marked undoable. 3. Undo calls `POST /audit/{id}/undo`. 4. If the record changed again, the server answers 409 and the screen explains it. A created ticket or work order is cancelled, not deleted.

## 6. Configuration
| Name | Purpose | If wrong |
|---|---|---|
| `approval.cost_threshold` | the number the lead edits in Settings | null: nothing needs approval |
| `flags.learning_enabled`, `learning.refresh_enabled` | learning switches | tab shows "off" state |
| `auth.passkey_mode` | passkey step | users cannot sign in if misused |
| `kb.max_upload_mb` | upload limit | upload refused with a message |
| Permissions list from `/me` | what each button shows | missing buttons |

## 7. Edge cases
| Problem | Handling | Where |
|---|---|---|
| A lead lacks a permission | feature hidden by `PermissionGate` | `shared/PermissionGate.tsx` |
| Undo after a newer change | 409 explained | `Escalations.tsx` |
| Bad setting value | server validates against registry bounds | `PUT /admin/config/{key}` |
| Upload fails in ingestion | run shows failed with step; Retry | `IngestionRuns.tsx` |
| Ingestion CLI mismatch | uploads may fail until the ingestion folder is restored | see Edge Cases master |
| Customer or engineer opens a lead URL | redirected to login | `RequireRole.tsx` |
