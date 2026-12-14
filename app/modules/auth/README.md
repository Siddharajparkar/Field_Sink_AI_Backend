# auth

**Owner:** M2

## What it does
Login (customer: registered phone and email together; staff: email and password), refresh cookie, logout, `/me`, and dev-login (dev and test only). Roles come from data (`fixtures/roles.json` now, `app.roles` later).

## Routes
`/auth/login`, `/auth/refresh`, `/auth/logout`, `/me`, `/auth/dev-login`

## Status
Phase 0: users come from `fixtures/users.json` (outside production only). Login has no code (decision D-023): a **customer** sends the registered phone **and** email; **staff** send email and password (scrypt, `app/core/passwords.py`; the dev password is `fieldserve-dev`). The optional `role` is the login entry used and must match the account. Every refusal gives the same 401.

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k auth_flows
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
