# tickets

**Owner:** M3

## What it does
Tickets, approvals, the engineer's jobs and offers, the Finish steps (notes, log, customer review) and the lead board.

## Routes
`/tickets*`, `/customer/tickets`, `/approvals*`, `/engineer/*`, `/jobs/{id}/*`, `/lead/board`, `/lead/exceptions`

## Status
Phase 0: answers come from fixtures. The customer review is built with the real rules: `request-review` sends an in-app notice and a 48-hour deadline, `review` takes stars, text and fixed yes or no (yes closes, no reopens).

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k contract
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
