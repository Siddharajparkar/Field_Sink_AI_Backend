# tickets

**Owner:** M3

## What it does
Tickets, approvals, the engineer's jobs and offers, the Finish steps (notes, log, customer review) and the lead board.

## Routes
`/tickets*`, `/customer/tickets`, `/approvals*`, `/engineer/*`, `/jobs/{id}/*`, `/lead/board`, `/lead/exceptions`

## Status
With `DATABASE_URL` the routes run the real lifecycle in `service.py` (state engine in `states.py`, rules from `spec/states.yaml`): create, triage, cost routing and approvals, engineer choice, offers (accept, reject, expire, escalate after three), start, notes, draft and confirm log, request review (queues the `review_deadline` job), customer review (yes closes, no reopens), fix-failed, timeline and board. Without a database the routes answer from the fixtures (development and contract tests).

`webhook.py` checks the `ticket.created` signature and queues `triage_ticket`; it is not mounted on a URL yet (the path is not in the contract).

Needs config values set by the admin: `approval.cost_threshold`, `approval.timer_minutes_by_priority`, (no defaults; D-102). How long an offer stays open is `offer.expiry_minutes_by_priority`.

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
