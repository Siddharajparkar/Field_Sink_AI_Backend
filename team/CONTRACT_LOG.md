# Contract Log

**Every change to a contract file gets one row here.** Rule: master plan Part 6.4. Contract changes are their own pull request, labelled `contract`.

| ID | Date and time (IST) | Contract (C1 to C9) | Version before | Version after | Type (additive or breaking) | Changed by | What changed | Why | Who is affected | Approved by (owner, consumers, M1) | Code updated on (both sides) | Pull request |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CC-001 | 29 Nov 2026 | C1 to C9 | none | 1.0.0 | first version | M1 Siddharaj | All contracts created in Phase 0 | Start of build | Everyone | M1 | 29 Nov 2026 | (link) |
| CC-002 | 10 Dec 2026 | C1, C2, C3, C4, C5, C8, C9 | 1.0.0 | 2.0.0 | breaking | M1 Siddharaj | C2 is now `contracts/kb_chunks.md` (PostgreSQL `kb.chunks`, 1536-dimension vector, full-text column, HNSW and GIN). C1: login (customer phone AND email, staff email and password), `request-review` and `review` (stars, text, fixed), `/auth/otp/*` removed, `POST /kb/uploads` and `GET /kb/ingestion-runs` added, KB admin pages for lead and admin. C3: calculator tool set contract added. C4: `awaiting_review` closes on yes or after 48 h and reopens on no. C5: OTP keys removed, `review.deadline_hours` 48 and `estimate.max_retries` 2 added. C8: OTP-delivery port removed (7 ports), VectorStore gains `search_keyword`. C9: jobs `review_deadline` and `ingest_run` added | D-019, D-022, D-023, D-024, D-051, D-052 (task 720) | Backend (all), frontend M4, ingestion M1, M5 | M1 approved; consumer approvals pending | Not merged yet. Code and tests for all of it are in the working tree | Not opened |

## Approval table (from the master plan)
| Contract | Approves a change |
|---|---|
| C1 API | Owner + M4 + M1 |
| C2 Index schema | M1 + any backend consumer |
| C3 MCP tools | Owner + M3 + M1 |
| C4 Ticket states | M3 + M2 + M4 + M1 |
| C5 Config registry | Key owner + M2 (new key: M2 only) |
| C6 DB tables | Table owner + M1 |
| C7 Fixtures | M5 + M1 |
| C8 Ports | M1 + adapter owner |
| C9 Jobs and webhooks | M3 + M1 |
Breaking change: every consumer must approve. Emergency: M1 alone, then log within 1 hour.
| CC-003 | 13 Dec 2026 | C1, C9 | 2.0.0 | 2.0.0 (proposed, not merged) | additive | M1 Siddharaj | C1: `KbUploadRequest` gets optional `file_name`, `content_base64` and `acl_role` (public, engineer, lead); C9: the `ingest_run` payload gets optional `doc_type`, `title`, `product_id`, `acl_role`, `version`, `blob_path`, `file_name`, `content_hash`, `uploaded_by`; `IngestionRun` rows may carry `doc_id`. In this branch only `contracts/jobs.yaml` is edited; the OpenAPI file is not edited yet. | The 2.0.0 upload request has no way to carry the file | M4 (upload page, task 728), M3 (job contract), M2 | Not yet: needs owner M2, consumers M4 and M3, and M1 | not yet | (not opened) |
| CC-004 | 13 Dec 2026 | C5, C6 | 2.0.0 | 2.0.0 (proposed, not merged) | additive | M1 Siddharaj | C5: new keys `learning.fastpath_symptom_overlap`, `learning.demote_after_failures`, `learning.demote_failure_rate`; default 0.9 set for `learning.fastpath_gate_threshold`. C6: migration `0005` adds learning columns to `app.resolved_cases`, `case_links`, `lessons`, `recommendation_outcomes` and the table `app.shadow_runs`. | Thresholds belong in config; the learning tables could not hold what tasks 560 to 633 need | M2 (new config keys; task 620 migration), M3, M5 | Not yet: needs M2 | not yet | (not opened) |
| CC-005 | 16 Dec 2026 | C1 | 2.1.0 | 2.1.0 (additive, not versioned) | additive | M1 Siddharaj | C1: the notification `kind` list now holds all 8 kinds the backend sends: ticket_done, approval_needed, escalation, ticket_created, ticket_resolved, job_assigned, job_done, review.requested. The frontend must show an unknown kind with a default icon. | The contract listed 3 kinds; the backend already sent 7 and `review.requested` | M4 (regenerate the client) | Not yet: needs M4 | not yet | (not opened) |
| CC-006 | 16 Dec 2026 | C9 | 2.1.0 | 2.1.0 (additive, not versioned) | additive | M1 Siddharaj | C9: new job type `ticket_timers` (empty payload) with handler `app/jobs/handlers/ticket_timers.py`. | Approval, offer and review timers need one repeatable sweep | M3 | Not yet | not yet | (not opened) |
| CC-007 | 16 Dec 2026 | C1, C9 | 2.1.0 | 2.1.0 (additive, not versioned) | additive | M1 Siddharaj | C1: new path `POST /webhooks/ticket-created` (operation `receiveTicketCreated`, no login, HMAC signature checked, answer 202 with `job_id`) for the C9 webhook; new setting name `TICKET_WEBHOOK_SECRET`. | The webhook had no URL; the service system needs one | M2 (point the mock SMS webhook at it), M4 (none) | Not yet | not yet | (not opened) |
| CC-008 | 16 Dec 2026 | C1 | 2.1.0 | 2.1.0 (additive, not versioned) | additive | M1 Siddharaj | C1: `WorkOrder` gets optional `offer_id` and `offer_expires_at`; `GET /engineer/jobs` now also lists jobs offered to the engineer and not yet answered, with these two fields set. | The engineer had no way to find an offer id to accept or reject | M4 (offer screen), M3 | Not yet | not yet | (not opened) |
| CC-009 | 16 Dec 2026 | C4, C5 | states and registry | additive, not versioned | additive | M1 Siddharaj | C4: new move `triaged` to `escalated` by system. C5: new key `estimate.labour_rate_per_hour` (no default, set by the admin). | Triage needs a way to hand an unclear ticket to the lead, and a labour price for estimates. |
| CC-010 | 16 Dec 2026 | C1, C7 | 2.1.0 | not versioned | BREAKING for admin users of the API | M1 Siddharaj | C1: role `admin` removed from every `x-roles`; admin-only operations are now `lead`. C7: seed data has 3 roles and 60 users. | The product has three roles. |
| CC-011 | 17 Dec 2026 | C1 | 2.2.0 | not versioned | No (one optional field) | M1 Siddharaj | `Ticket.description` added: what the customer told the Intake agent. | Shown to the engineer and the lead. |
| CC-012 | 17 Dec 2026 | C1 | 2.2.0 | not versioned | No | M1 Siddharajparkar | No schema change. The `status.awaiting_review` timeline event now carries `engineer_name`, `summary` and `parts_used`; `GET /lead/exceptions` returns real rows. | Customer review screen and lead escalations. |
| CC-013 | 17 Dec 2026 | C1 | 2.2.0 | not versioned | No (additive) | M1 Siddharaj | New `GET /lead/metrics` (LeadMetrics) and `POST /tickets/{id}/dispatch` (lead); `KbUploadRequest` now lists `file_name`, `content_base64`, `acl_role`, which the route already accepted. | Lead quality numbers, a way out of `escalated`, and upload from the screen. |
