# Technical Decisions

1. **Source baseline:** selected the verified M2 source ZIP as the leading source baseline (292 files), then reconciled it with the FSA-171 handoff and M5 seed PRs. Plain `main` had 241 files; FSA-171 feature branch had 275 files. The finalized pack supplies current team guides and governance docs.
2. **Task source:** use the finalized 6 Dec `GUIDE_M2_Gauri.md` (48 active tasks / 90 SP), finalized SSOT and Master Plan. Older guide (50 tasks / 94 SP) is superseded.
3. **M5 seed order:** 151 → 152 → 154 → 156 → 153, per M5 PROCESS.
4. **Migration ownership:** preserve migration 0001; keep existing additive migration 0002 for Task 123. Do not replace M1 migration from handoff archive.
5. **Task 123 threshold:** retain `approval.cost_threshold = 50000` INR, from M2 task allocation; costs >= threshold require an approved same-ticket approval row. Missing threshold fails closed.
6. **Task 123 concurrency:** writes use `If-Match` and `Idempotency-Key`; stale version conflicts remain 409. Empty/unsupported PATCH is 400.
7. **Idempotency metadata:** creates store 201; PATCH stores 200. M1 idempotency foundation unchanged.
8. **Canonical C1:** proposed Mock SMS operations remain in `contracts/proposals/C1_mock_sms_task122.yaml`; canonical C1 v2.0 was not edited without owner review.
9. **Contract-role regression:** ticket route dependencies use existing C1 role entries `requestReview` and `reviewJob`, removing import-time KeyErrors. OTP paths/operation IDs remain incompatible with C1 v2.0 and must be reconciled by M3/M1.
10. **Task 171 integration:** M3 handoff wired through graph registry and shells; first node creates a fresh run ID per invoke, even when a checkpoint restores old state.
11. **Token prices:** missing `agents.cost_per_1k_*` keys return no cost; no prices invented.
12. **M1 foundations:** no silent changes to `app/core/security.py`, `app/core/audit/pg.py`, `app/core/idempotency/`, config-service internals or migration 0001.
13. **Final architecture:** honor D-023 (no OTP/SMS/email; in-app review) and D-021 (no containers). The old OTP routes remain a documented code/contract gap, not a new feature.
14. **Ownership:** Task 391 is M2 per finalized SSOT/M2 guide; Task 171 is M3. M3 review required for graph files and tickets router changes.
