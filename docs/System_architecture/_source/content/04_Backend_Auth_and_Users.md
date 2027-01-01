# 04 Backend Auth and Users
## 1. Purpose, in simple words
This module decides **who you are** and **what you may do**. Everyone signs in with an e-mail address or phone number plus a password. A second step (a passkey, which is a fingerprint or device unlock) can be added by a setting. After sign-in the browser holds a short **access token** and a longer **refresh token**. Code: `app/modules/auth/` (`router.py`, `service.py`, `pg_store.py`, `passkeys.py`, `rbac.py`, `admin_router.py`) and `app/core/security.py`, `app/core/passwords.py`.

There are three working roles: **customer** (raises and follows tickets), **engineer** (does the visits) and **lead** (approvals, board, people, settings). `fixtures/roles.json` lists their permissions; the database also knows `admin` and `system` (the backend's own jobs) in its row-level security rules.

## 2. Architecture diagram
```mermaid
flowchart TD
  W[Login screen] -->|POST /auth/login| L[login]
  L --> LK{locked?<br/>auth.lockout_*}
  LK -->|yes| X429[429]
  LK -->|no| A[authenticate<br/>app.users + scrypt]
  A -->|bad| X401[401 same message]
  A -->|ok| PK{passkey step?<br/>auth.passkey_mode}
  PK -->|off| T[access token in body<br/>refresh token in cookie]
  PK -->|on| M[mfa token]
  M --> O[/auth/passkey/options/] --> V[/auth/passkey/verify/] --> T
  T --> RT[(app.refresh_tokens<br/>hash only)]
```

## 3. Sub-modules and features
| Feature | Where | Notes |
|---|---|---|
| Login by e-mail or phone | `service.authenticate`, `router.login` | Optional `role` is the entry the person used; a customer cannot use the lead entry. Every refusal returns the same 401 so nobody can probe which contacts exist |
| Password hashing | `core/passwords.py` | scrypt (n=2^14, r=8, p=1); a missing user is checked against a dummy hash so timing does not reveal it |
| Lockout | `service.is_locked`, `record_login` | After `auth.lockout_attempts` (5) failures inside `auth.lockout_minutes` the answer is 429. Failures are kept **in process memory** (`_failures`), not in the database |
| Access token | `core/security.make_token` | JWT HS256, `typ=access`, lifetime `auth.access_token_minutes` (15) |
| Refresh token | `pg_store.PgTokenStore` | `typ=refresh`, stored as a hash with `jti`; each token works once; reuse inside `auth.refresh_reuse_grace_seconds` (10) is allowed, reuse later revokes all sessions of that user |
| One session per tab | `security.refresh_cookie_name`, `router.session_cookie` | Header `X-Session-Tab` selects cookie `refresh_token_<tab>`; a tab cookie is a session cookie |
| Passkeys (WebAuthn) | `passkeys.py` | `auth.passkey_mode`: off, optional, required. Step tokens (`mfa`, `step`) are signed, short lived and spent once (`app.passkey_steps`); credentials in `app.passkeys` |
| Passkey reset | `admin_router.reset_passkeys` | `DELETE /admin/users/{id}/passkeys` removes a lost device's passkeys and writes an audit entry |
| Role checks | `core/security.require_roles`, `core/contract.guard` | Roles come from `x-roles` in the OpenAPI contract |
| Permissions | `rbac.py` | `require_permission("approvals.decide")` checks the role data (`fixtures/roles.json` or `app.role_permissions`) |
| Users and certificates | `admin_router.py`, `pg_store.py` | Lead creates or edits users and engineer certifications; saving an engineer user also adds an engineer record |
| Dev login | `router.dev_login` (a `dev_router`) | Mounted only when the profile is not production |

## 4. Step by step: sign in and stay signed in
1. The browser sends `POST /api/v1/auth/login` with identifier, password and optional role.
2. The service checks the lockout, loads the user (`pg_store.user_by_identifier`), verifies the scrypt hash and the role.
3. If `auth.passkey_mode` asks for it, the answer is `{mfa_required, enroll, mfa_token}`; the passkey ceremony then returns the session.
4. `token_response` returns the access token in the body and sets the refresh token as an httpOnly cookie (path `/api/v1/auth`, `secure` in production, `samesite=lax`).
5. Every call sends `Authorization: Bearer <access>`. At 401 the frontend calls `POST /auth/refresh`, which spends the old refresh token and issues a new pair.
6. `POST /auth/logout` revokes the refresh token and clears the cookie.

## 5. Code walkthrough
- `router.py` lines for `login`, `passkey_options`, `passkey_verify`, `refresh_token`, `logout`, `get_me`, `dev_login`.
- `service.use_refresh` reads the refresh token, asks `PgTokenStore.use(...)` (row lock `FOR UPDATE`, hash compare, revoke) and refuses disabled users.
- Without a database the module falls back to `fixtures/users.json`, **never in production** (`authenticate` returns `None` when the profile is production and there is no engine).
- Data models: `app.users` (role, name, email, phone, `password_hash`, active), `app.refresh_tokens` (`token_id`, `user_id`, `token_hash`, `expires_at`, `revoked_at`), `app.passkeys`, `app.passkey_steps`, `svc.engineer_skills`, `app.certifications`, `app.engineer_certifications`.

## 6. Configuration and settings
| Key | Default | Purpose | If wrong |
|---|---|---|---|
| `auth.passkey_mode` | off | second step | `required` with no device: users cannot sign in |
| `auth.passkey_rp_id` | localhost | domain a passkey is tied to | passkeys made for another value fail |
| `auth.passkey_origins` | local dev addresses | exact web addresses the sign-in page opens from | passkey check refused |
| `auth.passkey_step_minutes` | 5 | time to finish the passkey step | step token expires |
| `auth.access_token_minutes` | 15 | access token life | too long weakens safety, too short causes refreshes |
| `auth.refresh_token_days` | 7 | refresh token life | users sign in again |
| `auth.refresh_reuse_grace_seconds` | 10 | second use of a spent token still works | 0 can sign out two tabs that refresh together |
| `auth.session_per_tab` | true | one login per tab | false: one shared cookie |
| `auth.lockout_attempts` | 5 | failures before lockout | |
| `auth.lockout_minutes` | none (demo sets 15) | lockout window | **unset: lockout is off** (`_lockout_rule` returns `None`) |
| `JWT_SECRET` (env) | random per process in dev | signs tokens | see platform PDF |

## 7. Edge cases
| Problem | How it is solved | Where |
|---|---|---|
| Probing which accounts exist | Same 401 text and equal timing for all refusals | `service.authenticate`, `passwords.verify_password` |
| Two tabs refresh at once | Reuse grace window of 10 s | `pg_store.use` |
| A stolen, spent refresh token | Use after the grace time revokes every token of that user | `pg_store.use` (`_revoke_all`) |
| Disabled user with a valid token | Refused at refresh | `service.use_refresh` |
| Lockout memory is lost on restart or differs per process | Not handled: counters are in memory (`_failures`) | `service.py` |
| Passkey step replayed | Step token spent once | `passkeys._spend` |
| Lost device | Admin reset, audited | `admin_router.reset_passkeys` |
| Fixture users in production | Refused | `service.authenticate` |
