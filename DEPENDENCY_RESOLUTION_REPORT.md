# Dependency Resolution Report

## Source-of-truth documents

The finalized pack was inspected and its M1, M2, M3, M4, M5 guides, Master Plan, SSOT, DECISIONS and CONTRACT_LOG are included in this ZIP. The finalized SSOT is dated 6 Dec 2026 and moves the project deadline to 20 Dec 2026. It supersedes the older 27 Nov task-allocation PDF where ownership differs.

## M5 dependencies integrated

| M5 task | Supplied material | Integration result | Validation | Remaining boundary |
|---|---|---|---|---|
| 151 Product Catalogue | `1_FSA-151_catalogue` | Integrated; 8 models, 115 fault codes, 168 parts, 215 root causes and supporting links | JSON parse, configured counts, reference checks | No PostgreSQL seed run; M5 PR approval not claimed |
| 152 Installed Base | `2_FSA-152_installed_base` | Integrated; 28 customers, 30 sites, 120 assets, 120 contracts, 3 depots, 504 stock rows | Counts and fixture references | No database FK validation; M5 approval not claimed |
| 154 Work-Order History | `3_FSA-154_work_orders_history` | Integrated; 300 historical records | Counts and asset/engineer references | These are history rows, not 300 active `svc.work_orders` |
| 156 Labelled Tickets | `4_FSA-156_labelled_tickets` | Integrated; 60 tickets, 60 events, 10 upload metadata rows and 10 PNGs; labels held out under `eval/` | Counts and ticket/event/upload references | No blob service test; M5 approval not claimed |
| 153 Engineers / Demo Users | `5_FSA-153_engineers_users` | Integrated; 17 engineers, 84 skills, 357 availability rows, 61 users, 4 roles | Counts and role/engineer/depot references | Seed password hasher remains scrypt fallback; auth source needs C1 v2.0 alignment |

## M3 dependencies

- Task 171 is M3-owned. The supplied handoff is integrated into graph registry/shell: tracer/config injection, prompt version, per-node token/latency/cost records, and run ID propagation. A fresh run ID is generated at the first node of each invocation, even when a checkpoint restores an earlier ID.
- M3-owned graph business logic, state machine, estimate, safety, notifications and Settle workflows are not claimed complete. The handoff needs M3 review and graph/PostgreSQL tests.
- Task 331 requires M3-owned ticket/job route review even though the finalized M2 guide assigns the feature to M2.

## M1 dependencies

- Preserved M1-owned `app/core/security.py`, `app/core/audit/pg.py`, `app/core/idempotency/`, config-service internals, and migration 0001. No silent foundation rewrite.
- Task 722 is blocked on M1 Tasks 720/721 (pgvector/RLS schema and design).
- Task 552 depends on M1 Task 545; Task 626 depends on M1 Task 564; Task 635 depends on M1 Task 563. No upstream outputs were invented.
- Task 391 is M2-owned under the finalized SSOT/M2 guide; an earlier allocation PDF listed the MCP client under M1, but the finalized 6 Dec SSOT and Master Plan supersede it.

## M4 dependencies

- Task 726 depends on M4 Task 104; Task 143/144/331 consumers require M4 route/UI contract review. No M4 approval is claimed.

## Final architecture decisions affecting old code

- D-023 and C1 v2.0 remove OTP, SMS and email delivery. Customer login uses registered phone + email; staff login uses email + password; customer review is in-app with stars, text and fixed yes/no.
- Existing OTP routes and OTP sign-off implementation are legacy and do not match current C1. Task 331 must not add OTP back.
- D-019 supersedes the earlier no-vectors-in-Postgres decision: the finalized stack uses PostgreSQL + pgvector + full-text search.
- D-021: no containers; Task 102 Dockerfile is dropped.

## Materials inspected

- `FieldServe_M2_Verified_Test_Report_and_Updated_Source_9825 1.zip`
- `Field_Sink_AI_Backend-main 1.zip`
- `Field_Sink_AI_Backend-feature-FSA-171-agent-tracer 2.zip`
- `TASK171_HANDOFF_FOR_391(1).zip`
- `seed_prs_151-156 (1) 2(1).zip`
- `finalized pack(1).zip` (M1–M5 guides, Master Plan, SSOT, CHANGELOG, CONTRACT_LOG, DECISIONS)
- `FieldServe_AI_Task_Allocation.pdf`, `handoff docs(1).pdf`, `planning.pdf`, `presentation_pdf.pdf`

All five source ZIPs passed archive integrity checks. `finalized pack(1).zip` contained 10 markdown documents. PDFs were text-extracted and inspected for architecture, ownership and decisions.
