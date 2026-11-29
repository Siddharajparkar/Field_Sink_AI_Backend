# Change Log

**Every merged change by every teammate gets one row here.** Three repos, one log. Contract changes also go in `CONTRACT_LOG.md`. Decisions go in `DECISIONS.md`.

## How to write an entry
1. Write it when you merge the pull request, not later.
2. One row per pull request. Add it at the **end** of the table. If two people add at the same time, keep both rows.
3. Fill every column. Write `none` instead of leaving it empty.
4. In "Affects others", name the person and say what they must do.

| ID | Date and time (IST) | Who | Repo | Task | Files or folders changed | What changed | Why | Part affected | Affects others? (who, and what they must do) | Pull request | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CL-001 | 29 Nov 2026 | M1 Siddharaj | all | Phase 0 | whole repos | Phase 0 base created | Start of build | everything | Everyone: pull `main`, read your guide | (link) | Merged |
| CL-002 | 29 Nov 2026 | M1 Siddharaj (built with Claude) | backend | Phase 0 backend | whole backend repo | Folder structure, FastAPI app, contracts C1 to C5 C7 C9, fixtures, migration 0001 (58 tables), ports and Fake adapters, config service, OTP service, startup guard, endpoints from fixtures, dev-login, phone and email login by code, graph shells, MCP stubs, worker, CI, change drills | Phase 0 foundation | everything | M4: copy contracts into the frontend repo. M2, M3, M5: read your module README. Decisions D-019 to D-026 | (link) | Open until pushed |
| CL-003 | 30 Nov 2026 | M1 Siddharaj (built with Claude) | backend | Docs and onboarding | README.md, docs/plan/dev.md, docs/plan/GUIDE_M1 to GUIDE_M5, .github/CODEOWNERS, app/main.py (CORS), app/providers/otp_delivery/fake.py, config/registry.yaml | Root README as the start guide; dev.md; guides synced with Phase 0 (105 notes); CODEOWNERS handles; CORS for the frontend; dev one-time code shown in the backend window; token lifetimes and lockout from task 113 | Everyone must be able to start from their own computer | everything | Everyone: read README.md and docs/plan/dev.md. Decisions D-027 to D-035 | (link) | Open until pushed |
