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
| CC-003 | 13 Dec 2026 | C1, C9 | 2.0.0 | 2.0.0 (proposed, not merged) | additive | M1 Siddharaj (built with Claude) | C1: `KbUploadRequest` gets optional `file_name`, `content_base64` and `acl_role` (public, engineer, lead); C9: the `ingest_run` payload gets optional `doc_type`, `title`, `product_id`, `acl_role`, `version`, `blob_path`, `file_name`, `content_hash`, `uploaded_by`; `IngestionRun` rows may carry `doc_id`. In this branch only `contracts/jobs.yaml` is edited; the OpenAPI file is not edited yet. | The 2.0.0 upload request has no way to carry the file | M4 (upload page, task 728), M3 (job contract), M2 | Not yet: needs owner M2, consumers M4 and M3, and M1 | not yet | (not opened) |
| CC-004 | 13 Dec 2026 | C5, C6 | 2.0.0 | 2.0.0 (proposed, not merged) | additive | M1 Siddharaj (built with Claude) | C5: new keys `learning.fastpath_symptom_overlap`, `learning.demote_after_failures`, `learning.demote_failure_rate`; default 0.9 set for `learning.fastpath_gate_threshold`. C6: migration `0005` adds learning columns to `app.resolved_cases`, `case_links`, `lessons`, `recommendation_outcomes` and the table `app.shadow_runs`. | Thresholds belong in config; the learning tables could not hold what tasks 560 to 633 need | M2 (new config keys; task 620 migration), M3, M5 | Not yet: needs M2 | not yet | (not opened) |
| CC-005 | 16 Dec 2026 IST | C1, C3, C5, C6 | 2.1.0 | 2.1.0 (proposed, not merged) | additive | M5 Deepali (built with Claude) | C1: new `GET /customer/assets`, `/customer/assets/{id}`, `/customer/contacts`, `/customer/tickets/{id}`, `/chat/resume`; schemas `AssetPage`, `ChatResume`; optional `Asset.model_name`; 404 on chat messages and stream; notification kind `review.requested`. C3: `create_ticket` gets optional `priority` and `fault_id`. C5: new key `intake.priority_rules`. C6: migration `0007` adds `svc.tickets.created_by_user_id`. | Tasks 302, 303, 304, 311, 314 | M4 (new endpoints and notification kind), M2 (sms-mcp, config), M3 (tickets, notifications) | Not yet: C1 needs M1 and M4; C3 and C5 need M2; migration needs M1 | not yet | (not opened) |
