# learning

**Owner:** M1

## What it does
Case builder, duplicate check, automatic gates, publish. The read-only learning report.

## Routes
`/learning/report`

## Status
Learning loop built (tasks 560 to 564, 194b). The lead's Learning page reads `/learning/overview`; the approval buttons (`/learning/approvals`) are on the Knowledge page.

| Step | Function (`service.py`) | Who calls it |
|---|---|---|
| Work order closed | `on_work_order_closed(engine, wo_id)`: one `learn_case` job | `tickets/settle.py`, when a job is settled (wired) |
| Build the case, check duplicates | `learn_from_work_order` | job `learn_case` (only when `flags.learning_enabled`) |
| Gate result | `set_status(engine, case_id, "probation" or "active")` | `gates.py`: evidence and safety, then the lead decides (`/learning/approvals/{id}/decide`); a case becomes `active` after `learning.min_successes_to_activate` followed successes (`feedback/outcomes.py`) or `learning.probation_days` quiet days. The nightly regression is not built |
| Publish / withdraw | `publish_case`, `unpublish_case` (need the ingest login, `DATABASE_URL_INGEST`) | the gates, after `set_status`; withdraw after a demotion |

The visit log must hold, in `app.visit_logs.structured`: `symptoms`, `root_cause`, `fix_steps` (or `fix`), and optionally
`parts`, `hours`. Without a root cause and a fix no case is made. `pii.py` removes names, phones and e-mails.

Photo cases (643, `image_cases.py`): `publish_case` also indexes captions of photos with consent and status `accepted` or
`verified` as `doc_type=image_case`; `similar_photo_cases` returns earlier cases, with 5-minute photo links only for
photos the caller may see.

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q tests/unit/test_learning_rules.py tests/integration/test_learning_loop.py
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
