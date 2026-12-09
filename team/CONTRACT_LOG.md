# Contract Log

**Every change to a contract file gets one row here.** Rule: master plan Part 6.4. Contract changes are their own pull request, labelled `contract`.

| ID | Date and time (IST) | Contract (C1 to C9) | Version before | Version after | Type (additive or breaking) | Changed by | What changed | Why | Who is affected | Approved by (owner, consumers, M1) | Code updated on (both sides) | Pull request |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CC-001 | 29 Nov 2026 | C1 to C9 | none | 1.0.0 | first version | M1 Siddharaj | All contracts created in Phase 0 | Start of build | Everyone | M1 | 29 Nov 2026 | (link) |
| CC-002 | 8 Dec 2026 12:31 IST | C2 | 1.0.0 | 2.0.0 | breaking | M1 Siddharaj | Replaced the Azure AI Search index schema with the PostgreSQL `kb.chunks` contract: 1,536-dimension pgvector, generated full-text column, HNSW and GIN indexes | Align C2 with D-019 and task 720 | Backend retrieval and ingestion consumers (M1, M2, M3, M5) | M1 approved; consumer approvals pending | Pending migration | Not opened |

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
