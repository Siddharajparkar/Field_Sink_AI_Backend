# feedback

**Owner:** M1

## What it does
Recommendations, outcomes, reflection and lessons.

## Routes
none yet

## Status
Scoring and lessons built (tasks 624, 625). The failure capture API is task 622 (M3).

- `score_outcome(engine, outcome_id, attributed=...)` counts one outcome once. The first attributed failure sets caution;
  demotion needs `learning.demote_after_failures` failures AND `learning.demote_failure_rate`. The caller decides
  `attributed` (tasks 610, 623), and after `demoted=True` calls `learning.service.unpublish_case`.
- `reflect_failure` (job `reflect_failure`) makes one candidate lesson per failed recommendation from the engineer's
  cause and fix. Without both it is held.

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q tests/integration/test_learning_loop.py
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
