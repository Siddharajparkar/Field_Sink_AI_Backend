# M2 Independent Technical Decisions

Date: 14 December 2026
Scope: decisions made to unblock implementation in the supplied working package.
These are M2 technical implementation decisions, not formal approvals issued on behalf of M1/M3/M4/M5.

## Decisions applied
1. Task 121 seed stage order: 151 → 152 → 154 → 156 → 153, following PROCESS.md.
2. Keep existing migration 0001 as the schema baseline; add only migration 0002 for Task 123 work-order version and approval reference.
3. Task 123 cost threshold: INR 50,000, based on the value previously present in the task allocation context. Work-order estimated cost >= threshold requires an approved approval row for the same ticket.
4. Missing threshold configuration fails closed (503); missing/invalid approval reference fails closed (409).
5. Optimistic concurrency uses an integer `svc.work_orders.version`, `If-Match` request header, and 409 on stale version.
6. Writes require an idempotency key; same key/same request replays; same key/different request conflicts.
7. Keep proposed Task 122/123 C1 operations separate from canonical C1 until the contract owner reviews the proposal.
8. Do not change M1-owned foundation modules (`app/core/security.py`, config service internals, audit writer or idempotency foundation) without explicit owner authorization. Implement M2 behavior through M2-owned modules and new additive migrations.

## Explicitly not approved by this document
- No formal M1, M3, M4 or M5 sign-off.
- No approval to merge changes into another team's branch or canonical contract.
- No live development database credentials or production data authorization.
- No invented values for M1/M3/M5-owned TODO registry keys.

## Environment decision
Use the repository's pinned Python 3.12 environment and `uv.lock`. Do not alter dependency pins to accommodate the analysis runtime. Run `scripts/dev/setup.ps1` on a developer machine with network access.

9. Fix ticket sign-off route import-time contract role lookup errors by binding the OTP-specific route dependencies to the existing canonical C1 role entries `requestReview` and `reviewJob`. The route paths/operation IDs remain a C1 alignment item; canonical C1 is not modified.
10. Integrate the supplied Task 171 handoff using tracer/config injection in the graph registry and graph shells. The first node creates a fresh run ID on every invocation so a reused checkpoint thread does not accidentally reuse the previous run ID.
11. Missing agent token-price keys produce `None` cost rather than failing a graph invocation. No token prices are invented.
12. Store HTTP 200 in idempotency metadata for work-order PATCH; create operations retain HTTP 201.

## Ownership clarification
The task-allocation PDF places FSA-123 in the M2 section. The earlier note in `M2_TASKS_121_122_123_DELIVERY_AND_DEPENDENCY_APPROVAL.md` suggesting the PDF labels FSA-123 M1-owned was incorrect. FSA-171 is M3-owned. FSA-391 is M2-owned under the finalized 6 Dec SSOT and M2/M3 guides; an older task-allocation PDF lists the MCP client under M1 but is superseded.
