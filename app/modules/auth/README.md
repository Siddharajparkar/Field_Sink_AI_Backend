# auth

**Owner:** M2

## What it does
Login by phone number or email with a one-time code, refresh cookie, logout, `/me`, and dev-login (dev and test only). Roles come from data (`fixtures/roles.json` now, `app.roles` later).

## Routes
`/auth/login`, `/auth/refresh`, `/auth/logout`, `/me`, `/auth/otp/request`, `/auth/otp/verify`, `/auth/dev-login`

## Status
Phase 0: users come from `fixtures/users.json`. Password login answers 401 (no password store yet). The OTP flow is real and uses the OTP service and the OTP-delivery port.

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
