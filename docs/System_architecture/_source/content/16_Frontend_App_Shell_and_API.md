# Frontend: App Shell, Session, API Client, Offline and Mock Mode

## 1. What this part is, in simple words
The frontend is a React 19 + TypeScript web app (built with Vite 8). It has three kinds of user: customer, engineer and service lead (the old Admin functions now live under the lead). This document covers the shared "frame": how screens are registered, how sign-in works, how the app talks to the backend, how it keeps working with no network, and how it runs with no backend at all (mock mode).

## 2. Architecture diagram
```mermaid
flowchart TD
  M["main.tsx: apply theme, optional mock mode"] --> APP["App.tsx providers"]
  APP --> SES["providers/session.tsx: who is signed in"]
  APP --> RC["providers/runtimeConfig.tsx: GET /config/runtime flags, limits, languages"]
  APP --> RT["router.tsx built from routes.registry.ts"]
  RT --> G["guards/RequireRole.tsx"] --> SH["layout/Shell.tsx: nav from nav.registry.ts, bell, user menu"]
  SH --> F["features/*: screens"]
  F --> CL["api/client.ts openapi-fetch typed client"]
  CL -->|"Bearer token in memory, Idempotency-Key on writes, X-Session-Tab on /auth"| BE[("Backend /api/v1")]
  SH -->|"SSE /notifications/stream"| BE
  F --> OFF["lib/offline: cache, drafts, outbox"] -->|"POST /sync/batch"| BE
  MOCK["mocks/ (msw): handlers from contracts and fixtures"] -.->|"VITE_MOCK_MODE=true"| CL
```

## 3. Registries: add a screen or role with one line
- `src/app/routes.registry.ts`: `ROUTES` list; each entry has `role`, `path`, `screen` (lazy loaded) and optional `flag` (a key of runtime flags that must be on). Routes whose flag is off are not registered.
- `src/app/nav.registry.ts`: `NAV` (side bar on desktop, bottom bar on phone, max 4 `primary` per role), `ROLE_LABEL` (Customer, Field engineer, Service lead), `OFFLINE_ROLES` (engineer), and `notificationPath(role, notification)` that says where a clicked notification goes.
- `src/app/router.tsx`: `buildRoutes(entries, flags)`; `/` home, `/login`, a `Shell` with all guarded routes, and a fallback that sends a signed-in person to their own home.

| Role | Screens (path) |
|---|---|
| customer | `/customer` chat, `/customer/equipment`, `/customer/tickets`, `/customer/tickets/:id` |
| engineer | `/engineer` (My jobs), `/engineer/board`, `/engineer/calendar`, `/engineer/solved`, `/engineer/profile`, `/engineer/jobs/:id`, `/engineer/jobs/:id/copilot`, `/engineer/jobs/:id/finish` |
| lead | `/lead`, `/lead/board`, `/lead/tickets/:id`, `/lead/approvals`, `/lead/escalations`, `/lead/reassignments`, `/lead/analytics`, `/lead/knowledge`, `/lead/learning`, `/lead/team`, `/lead/contacts`, `/lead/settings` |

## 4. Session and sign-in (`src/api/*`, `providers/session.tsx`)
1. **One form for all**: email or phone plus password (`POST /auth/login`). The server decides the role. If `auth.passkey_mode` asks for it, the answer is a second step (passkey, `api/passkey.ts`: `POST /auth/passkey/options` and `/verify`). `POST /auth/dev-login` exists for development only.
2. The **access token lives in memory only** (`api/token.ts`); never in local or session storage or a cookie. The **refresh token is an httpOnly cookie** JavaScript cannot read. The client refreshes about 30 seconds before expiry (`POST /auth/refresh`).
3. **One session per browser tab** (`api/tabSession.ts`): a random tab id in session storage is sent as header `X-Session-Tab` on every `/auth/` call, and the backend names the refresh cookie `refresh_token_<tab id>`. So a customer, an engineer and a lead can be open side by side. If a renewal would turn a tab into another person (`isOtherAccount`), the tab ends the session.
4. `GET /me` gives the user and the `permissions` list (operation ids) the screens use for finer checks (`PermissionGate`, `useCan`). The UI never assumes a permission the API did not grant.
5. `RequireRole` sends anyone with the wrong role to `/login`.

## 5. The API client (`src/api/client.ts`)
- `openapi-fetch` typed by `src/api/generated/schema.d.ts`, generated from `contracts/openapi/fieldserve.v1.yaml` with `npm run gen:api`; `npm run check:api` fails when the copy and the generated file differ.
- Base URL `<VITE_API_URL>/api/v1`; empty `VITE_API_URL` means same origin through the Vite proxy (`VITE_DEV_PROXY_TARGET`, default `http://localhost:8000`).
- A request hook adds the bearer token, refreshes early, adds the tab header on `/auth/*`, and adds `Idempotency-Key` (a random UUID) to every write.
- `unwrap(result)` turns an error into an `ApiProblem` (RFC 7807: status, title, detail). `problem.ts` holds the class.
- **SSE** (`api/sse.ts`, `hooks/useSSE.ts`): `EventSource` cannot send a bearer token, so streams use `fetch` + `ReadableStream`. Event names: token, message, citation, status, notification, ping, error, done. `useSSE` reconnects with exponential backoff and jitter and resumes with `Last-Event-ID`.
- `hooks/useApi.ts` is the loading, error and reload helper; `useNow`, `useOnline` give time and connectivity.

## 6. The shell (`layout/Shell.tsx`)
Side or bottom navigation by role; the user menu and log out; the **notification bell**: pushed over `GET /notifications/stream`, falling back to polling `GET /notifications` (limit 20); marking read `POST /notifications/{id}/read`; clicking opens `notificationPath`. For engineers it starts the offline sync engine when `flags.offline_sync` is on or items are still queued, and shows a "to sync" badge. Theme (light or dark) in `lib/theme.ts`.

## 7. Offline (`src/lib/offline`)
- `storage.ts`: durable local storage with crash-safe writes (write to `<key>~tmp` first, recover a leftover on read), quota guard that evicts the oldest cache entries and retries once, a request for persistent storage; **never stores tokens or the role**.
- `cache.ts`: read-through cache for assigned jobs and visit packs. Online: store and return. Offline or network failure: return the last copy marked `stale`. Server errors (4xx, 5xx) are never hidden. Copies are kept per account.
- `drafts.ts`: the Finish wizard draft (`draft:finish:<wo_id>`) survives reload and app kill.
- `outbox.ts`: writes made offline are queued with a stable `op_id` and replayed through `POST /sync/batch`. Flushes on the browser `online` event and on a timer, with exponential backoff and jitter. Network, 5xx, 408 and 429 = retry later; other 4xx or outcome `rejected` = permanent, kept for the user to see; `applied`, `duplicate`, `superseded` remove the item. The same `op_id` is always resent.

## 8. Runtime config (`providers/runtimeConfig.tsx`)
`GET /config/runtime` returns `flags`, `languages` and `limits`. Nothing is a constant in the UI: a screen asks the config. Known flags used: `offline_sync`, plus any flag named by a route entry.

## 9. Mock mode (`src/mocks`)
`VITE_MOCK_MODE=true` (`npm run dev:mock`) starts msw in the browser: `handlers.ts` answers every endpoint from the contract and fixtures (`fixtures.ts`, `seed.ts`, `db.ts`), with `persist.ts` keeping changes. `demoAccounts.ts` has one demo account per role (mock layer only). `VITE_MOCK_PROPOSED_LEAD_ADMIN` simulates change CC-002 on or off. Unit tests use `server.ts` (msw node).

## 10. Other shared code
`src/components` (Button, Card, Table, Tabs, Toast, Overlay, Timeline, Odometer, Skeleton, Status, Badge, Toggle, FormField and so on, exported from `index.ts`), `src/styles` (`tokens.css`, `index.css`, Tailwind 4), `src/lib/format.ts` (dates, money, `humanize`), `status.ts`, `motion.ts`, `brand.ts`.

## 11. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| `VITE_DEV_PROXY_TARGET` | where `/api` is forwarded in dev | `http://localhost:8000` | blank pages with network errors |
| `VITE_API_URL` | direct API host (host only; the app adds `/api/v1`) | empty | tabs would share one cookie if set |
| `VITE_MOCK_MODE` | answer from fixtures, no backend | false | |
| `VITE_MOCK_PROPOSED_LEAD_ADMIN` | mock only: simulate CC-002 | true | |
| Node | `>=22 <23` (engines) | | install fails or warns |
| Scripts | `dev`, `dev:mock`, `build` (`tsc -b && vite build`), `typecheck`, `lint`, `test` (vitest), `test:e2e` (Playwright), `gen:api`, `check:api`, `check` | | |
| `staticwebapp.config.json` | SPA fallback, `nosniff`, `same-origin` referrer, no-cache for `sw.js` | | deep links 404 on static hosting |

## 12. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Token about to expire | refreshed 30 s early | `client.ts` |
| Two accounts in one browser | one session per tab | `tabSession.ts` |
| Network lost during a write | queued with the same `op_id`, replayed once | `outbox.ts` |
| Browser storage full | oldest cache evicted, one retry | `storage.ts` |
| Crash while saving | tmp key recovered | `storage.ts` |
| SSE drops | reconnect with backoff and resume | `useSSE.ts` |
| Stream unavailable | bell polls | `Shell.tsx` |
| API error | shown as problem title and detail | `unwrap.ts` |
| Route flag off | route not registered | `router.tsx` |
