# Source Baseline Comparison

## Archive integrity and provenance

All supplied ZIP archives were opened and integrity-checked. SHA-256 values are recorded for provenance; the original archives were not modified.

| Archive | Entries | ZIP integrity | SHA-256 |
|---|---:|---|---|
| FieldServe_M2_Verified_Test_Report_and_Updated_Source_9825 1.zip | 292 | PASS | `e834d9b89c29815e5bcc0432981064afc67024798cd8035d20126721988bed64` |
| Field_Sink_AI_Backend-feature-FSA-171-agent-tracer 2.zip | 357 | PASS | `8381701677c2d303be6731d568ae5b72756ab5337600aec562ff78499d64aab5` |
| Field_Sink_AI_Backend-main 1.zip | 310 | PASS | `9c53ae45e9983fe84cc8d123b38cad915fd7533d24b80458ceac75b95b0e6068` |
| TASK171_HANDOFF_FOR_391(1).zip | 22 | PASS | `c3bc62eb48980d4e9f43d0046f65aa23b7d8aec438e91424189f853f7501005c` |
| finalized pack(1).zip | 10 | PASS | `c887aed27b8cbd1bfa0d48dc47126099d77b01916aef78ac8945645f5f097b2f` |
| seed_prs_151-156 (1) 2(1).zip | 83 | PASS | `a13dae9854e88682253978927c9fc268cce2811e3dd243cbf0fa72d99b3d16a3` |

## Backend source package comparison

| Source package | Python/source file count | Notes |
|---|---:|---|
| `Field_Sink_AI_Backend-main 1.zip` | 241 | Phase 0/main baseline. |
| `Field_Sink_AI_Backend-feature-FSA-171-agent-tracer 2.zip` | 275 | Contains feature branch additions, including agent tracing work. |
| `FieldServe_M2_Verified_Test_Report_and_Updated_Source_9825 1.zip` | 292 | Leading M2 baseline: seed loader, mock service and Task 123 work. |
| `TASK171_HANDOFF_FOR_391(1).zip` | Hand-off source subset | Selected current M3 Task 171 integration files; M1 migration 0001 was preserved from the M2 baseline. |
| `seed_prs_151-156 (1) 2(1).zip` | Five PR folders | M5 fixture stages 151, 152, 154, 156, 153 integrated. |
| `finalized pack(1).zip` | 10 Markdown documents | Used as the authoritative source for current M1–M5 guides, Master Plan and governance docs. |

## Baseline decision

The verified M2 ZIP is the source-code baseline because it contains the broadest M2 implementation among the three full backend archives (292 source files). The feature branch was not blindly overlaid: only compatible Task 171 handoff files were integrated. M5 seed fixtures were reconciled by table counts and relationships. The finalized pack supersedes older project guides; older Phase 0 guides and the earlier 50-task M2 guide are preserved under `docs/plan/legacy/`.

## Documents inspected and retained

- `docs/plan/GUIDE_M1_Siddharaj.md`, `GUIDE_M2_Gauri.md`, `GUIDE_M3_Fatema.md`, `GUIDE_M4_Priyanshu.md`, `GUIDE_M5_Deepali.md`, `FieldServe_Master_Plan.md` (finalized pack).
- `team/SSOT.md`, `team/CHANGELOG.md`, `team/CONTRACT_LOG.md`, `team/DECISIONS.md` (finalized governance docs, with M2 draft tracking kept separately).
- `PROCESS.md` from M5 seed PR package.
- `docs/plan/reference/architecture_handoff_v2.1_2026-12-06.pdf` (13 pages), `planning_v1.0_2026-11-25.pdf` (36 pages), `architecture_presentation_2026-11-30.pdf` (3 pages), and task allocation PDF (7 pages).
- `docs/plan/TASK171_HANDOFF_FOR_391.md` from the supplied handoff ZIP.
