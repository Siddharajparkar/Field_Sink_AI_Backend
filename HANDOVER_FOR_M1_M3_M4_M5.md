# Handover for M1, M3, M4 and M5

## M1 — platform and contract review

- Finalized SSOT and Master Plan are included under `team/` and `docs/plan/`. Please use D-019 (PostgreSQL + pgvector) and D-023 (no OTP/SMS/email) as current decisions.
- Review C1 proposal `contracts/proposals/C1_mock_sms_task122.yaml`; canonical C1 v2.0 remains unchanged.
- Task 722 needs M1 Tasks 720/721; Task 552 needs 545; Task 626 needs 564; Task 635 needs 563.
- M2 owns Task 391 under latest SSOT/M2 guide; Task 171 is M3-owned.

## M3 — graph and lifecycle integration

- Supplied Task 171 handoff is integrated in graph registry/shell: tracer/config injection, prompt version, per-node token/latency/cost, run ID in state, fresh run ID per invocation. Please review and run LangGraph/PostgreSQL tests.
- `tickets/` and `jobs/` are M3-owned per SSOT. The route role-lookup compatibility patch in `tickets/router.py` requires your review.
- Current OTP sign-off routes do not match D-023/C1 v2.0; Task 331 must be in-app review, no OTP.
- M2 Task 391 MCP client wrapper is still empty; please confirm the Task 171 tracer/run ID contract and graph context propagation.

## M4 — API consumer review

- Review proposed Mock SMS routes/schemas and C1 v2.0 alignment.
- Task 726 depends on frontend build artifact Task 104. Tasks 143/144/331/627/646/655 need UI/API consumer review.

## M5 — data/platform handover

- M5 tasks 151/152/154/156/153 fixtures integrated in `fixtures/seed/`; order is 151 → 152 → 154 → 156 → 153.
- Static validation: 19 configured counts and 26 fixture-reference checks passed. No PostgreSQL seed was run.
- The 300 Task 154 records are `svc.work_orders_history`; Task 121 asks for 300 WOs. Confirm whether active work orders must also be supplied.
- Task 103/604 need M5 environment/release checklist; Task 646/656 need private Blob/proof/retention dependencies.

## Verification commands (Python 3.12)

```powershell
uv sync --frozen -p 3.12
uv run ruff check .
uv run alembic upgrade head
uv run pytest -q tests/seed tests/mock_sms tests/contract tests/graphs
uv run pytest -q
uv run python -m scripts.seed --list
uv run python -m scripts.seed --dry-run
```

No owner approval, PR, push or merge is claimed.
