# Backend: The Learning Loop and the 120-Day Refresh

## 1. What this part is, in simple words
When an engineer closes a job and the customer confirms the repair, the app can turn it into a **learned fix** that FIXORA offers next time. Learning is careful: personal data is removed, duplicates are merged, a service lead approves, and a new fix is on **probation** until it has really worked. A fix that keeps failing is demoted. Since the 120-day refresh, **recently confirmed fixes rank higher** and old unconfirmed ones are marked as replaced.

## 2. Architecture diagram
```mermaid
flowchart TD
  CL["Work order closed + customer confirms"] --> JOB["job learn_case"]
  JOB --> BS["build_summary: symptoms, cause, fix, parts, hours"]
  BS --> PII["pii.redact: emails, phones, urls, names"]
  PII --> DUP{"duplicate? cosine >= learning.duplicate_similarity_threshold or same fingerprint"}
  DUP -- "yes" --> LNK["link to the existing case"]
  DUP -- "no" --> CAND["new CANDIDATE (never searchable)"]
  CAND --> EG["gates.run: evidence gate + safety gate"]
  EG --> WAIT["waits for the lead: Pending fixes"]
  WAIT -- "approve" --> PROB["probation + published to kb.chunks"]
  WAIT -- "reject or unsafe" --> QUA["quarantined"]
  PROB --> OUT["followed outcomes: score_outcome"]
  OUT -- "enough successes or days" --> ACT["active"]
  OUT -- "repeated failures and bad share" --> DEM["demoted"]
  OUT -- "one failure" --> CAU["caution flag"]
  FAIL["followed fix failed"] --> LES["reflect_failure: lesson candidate"] --> LG["lesson gates + lead decides"]
  REF["daily job learning_refresh"] --> CAND
  REF --> SUP["mark older unconfirmed fixes superseded_by newest"]
```

## 3. Sub-modules
| File | Role |
|---|---|
| `learning/service.py` | `on_work_order_closed`, `build_summary`, `learn_from_work_order` (duplicates, link or candidate), `set_status`, `promote_due`, `publish_case`, `unpublish_case`, `recent_cases` |
| `learning/summary.py` | `CaseSummary` (strict model) and `fingerprint(model, fault, root cause, fix)` |
| `learning/pii.py` | `redact` and `has_personal_data`: emails, phones (8+ digits), web addresses, titled names, plus names passed in. A name with no title that the database does not know cannot be recognised (limit logged in `team/DECISIONS.md`) |
| `learning/gates.py` | evidence gate (customer confirmed, log names cause and fix) and safety gate (content guard); `pending`, `decide`, lesson versions `run_lesson`, `publish_lesson`, `decide_lesson`; `must_be_a_person` stops a system actor approving |
| `feedback/outcomes.py` | `recommend` (stores what was recommended), `record` (worked or not), `repeat_of` (same fault on the same machine within `learning.repeat_fault_days`) |
| `feedback/service.py` | `score_outcome` (success count, attributed failures, caution, demotion), `confidence`, `reflect_failure` and `lesson_is_faithful` (the lesson may only use the engineer's own words and numbers) |
| `learning/recency.py` | `is_recent`, `rank_key`, `boost_hits`, `settings` |
| `learning/refresh.py` | `run(engine, config)` daily refresh |
| `learning/suggest.py`, `calibrate.py` | suggestions for the lead only: duplicate threshold and near-duplicate pairs; nothing changes a setting |
| `learning/image_cases.py` | photo cases: captions of consented, accepted photos become searchable text; the picture never enters the knowledge base |
| `learning/router.py` | `GET /learning/overview` (`getLearningOverview`), `GET /learning/cases` (`listLearnedCases`), `GET /learning/report` (`getLearningReport`), `GET /learning/approvals` (`listLearnedFixes`), `POST /learning/approvals/{id}/decide` (`decideLearnedFix`) |

## 4. Step by step: from closed job to active fix
1. Closing a work order queues `learn_case` (`on_work_order_closed`).
2. `build_summary` reads the visit log. **No root cause and no engineer-written fix: no case is made. Nothing is invented.**
3. Text is redacted of personal data and compared. Same fingerprint or cosine at or above the threshold (default 0.92): the ticket is **linked** to the existing case. Otherwise a **candidate** is created.
4. `gates.run`: evidence gate, then safety gate. Both pass: waits for the lead (shown as Pending fixes). Not enough evidence: stays a candidate.
5. Lead approves (`decide`, audit `learning.decide`): status becomes **probation**, `last_confirmed_at` is set, the fix is published as a `kb.chunks` passage. Reject or unsafe: **quarantined**.
6. Each time FIXORA recommends it and the engineer **follows** it, the outcome is recorded. A result counts only when the fix was followed (attribution rule). A success adds to `success_count` and sets `last_confirmed_at`, clearing `superseded_by`.
7. Promotion to **active**: at least `learning.min_successes_to_activate` (2) followed successes, or at least one success and no failure after `learning.probation_days` (14).
8. A failure counts only if attributed to the fix. One failure sets caution (the gate stops offering it). Demotion needs `learning.demote_after_failures` (3) and a failure share of at least `learning.demote_failure_rate` (0.5).
9. A followed failure also yields a **lesson** ("known pitfall") built only from the engineer's own words; the lead approves or rejects it.

## 5. The 120-day rolling refresh (`recency.py`, `refresh.py`)
- A fix is **recent** when the window and weight are above zero, it has at least one followed success, and `last_confirmed_at` is inside `learning.window_days` (120).
- Ranking: tier 1 sorts replaced fixes last, older next, recent first. Search score of a recent passage is multiplied by `1 + learning.recency_weight` (0.25). `retention` stays at 3 months, a different setting.
- Daily job `learning_refresh` (handler `jobs/handlers/learning_refresh.py`, enqueued by `jobs/background.py`), only if `learning.refresh_enabled` and `flags.learning_enabled`:
  1. queue `learn_case` for closed jobs in the window that have no case, link or `learn_case` job, newest first, up to `learning.refresh_batch` (50);
  2. clear `superseded_by` for fixes confirmed again;
  3. mark old unconfirmed active fixes `superseded_by` the newest recent active fix for the same fault and model. Both stay active and searchable;
  4. write audit `learning.refresh`. Running twice changes nothing (idempotent).
- Migration 0021 added `last_confirmed_at` and `superseded_by` to `app.resolved_cases` and `app.lessons`.
- The Self learning tab in the lead screen shows the "Staying up to date" card from `GET /learning/overview` (`refresh` block).

## 6. Configuration
| Setting | Default | Purpose |
|---|---|---|
| `flags.learning_enabled` | false | master switch of the loop |
| `learning.duplicate_similarity_threshold` | 0.92 | merge limit |
| `learning.repeat_fault_days` | 30 | repeat-fault window |
| `learning.probation_days` | 14 | day rule to active (0 switches it off) |
| `learning.min_successes_to_activate` | 2 | successes needed |
| `learning.demote_after_failures`, `learning.demote_failure_rate` | 3, 0.5 | demotion |
| `learning.refresh_enabled` | false | daily refresh |
| `learning.window_days` | 120 | rolling window |
| `learning.recency_weight` | 0.25 | search boost; 0 ignores age |
| `learning.refresh_batch` | 50 | cost limit per run |
| `learning.fastpath_*`, `learning.breaker_*` | see Retrieval PDF | fast path |

## 7. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Personal data in the log | redacted before storing | `pii.redact` |
| Same fix learned twice | fingerprint and cosine duplicate check | `learn_from_work_order` |
| Unsafe or unproven text | safety and evidence gates | `gates.run` |
| One bad outcome | caution, not demotion | `score_outcome` |
| Same outcome counted twice | refused | `score_outcome` |
| Model rewords a lesson with new facts | rejected, engineer's own words used | `lesson_is_faithful` |
| System tries to approve | blocked | `must_be_a_person` |
| Refresh runs twice | no change | `refresh.run` |
| Nobody names a person not in the database | **Partly handled** (documented limit) | `pii.py` |
