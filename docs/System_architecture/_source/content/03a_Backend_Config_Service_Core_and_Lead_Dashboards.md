# Backend: The Config Service, the Core Module and the Lead Dashboards

## 1. What this part is, in simple words
Three small but central pieces that other documents refer to:
1. The **config service** (`app/core/config_service`): the one place that answers "what is the value of this setting right now". Nothing in the code hard-codes a business number.
2. The **core module** (`app/modules/core`): the settings screen routes, runtime config for the frontend, customer contacts, and the product, fault code and safety tag catalogue.
3. The **lead dashboards**: read-only numbers for the service lead (`tickets/reports.py`, `tickets/analytics.py`, `tickets/service_level.py` and the `/lead/*` routes).

## 2. Diagram
```mermaid
flowchart TD
  REG["config/registry.yaml<br/>117 keys: type, default, range"] --> SVC["ConfigService.get(key)"]
  ENV["Server environment<br/>developer-only keys"] --> SVC
  DB[("app.config_values<br/>+ config_history")] --> SVC
  SVC --> CODE["Every module and agent"]
  UI["Lead Settings screen<br/>PUT /admin/config/key"] --> SET["ConfigService.set:<br/>validate, version, audit"]
  SET --> DB
  SET --> AUD[("app.audit_log: config.set")]
  SVC --> RT["GET /config/runtime<br/>flags, languages, limits"] --> FE["Frontend"]
```

## 3. The config service (`core/config_service`)
- `registry_file.py`: `load_registry` reads `config/registry.yaml` (contract C5) into `KeySpec` records (key, type, default, owner, min, max, `todo`, `developer_only`). `validate_value` checks type and range; `parse_env` turns an environment string into the right type. Errors: `UnknownKeyError`, `InvalidValueError`, `ConfigNotSetError`.
- `store.py`: `MemoryConfigStore` (tests) and `PgConfigStore` (tables `app.config_values` with a version per key and scope, and `app.config_history` with every old value, who changed it and why).
- `service.py` `ConfigService`:
  - `get(key)`: **order of truth** is (1) a developer-only key set in the server environment, (2) a value stored in the database, (3) the default in the registry. Unknown key raises.
  - **Hot reload:** the stored values are cached and re-read after `config.reload_seconds` (never more than 60), so a change made by one process is seen by all without a restart.
  - `require(key)`: like `get` but raises `ConfigNotSetError` when there is no value and no default (a key still marked `TODO-M1`).
  - `set(key, value, actor, reason)`: validates, bumps the version, saves, writes history and an audit entry `config.set` with the previous value, so the change can be undone.
  - `describe(key)` and `version(key)`.
- **Developer-only settings** (model names, AI prices, spending budgets, for example `agents.cost_per_1k_*`, `budget.*`, `vision.cost_per_call`) are read from the environment and can never be changed through the API (`_refuse_developer_setting` in the core router). The environment name comes from `KeySpec.env_name`.

## 4. The core module routes (`app/modules/core/router.py`)
| Route | Operation id | What it does |
|---|---|---|
| `GET /config/runtime` | `getRuntimeConfig` | `flags` (every `flags.*` key as true or false), `languages` (`languages.supported`), `limits` (only keys that have a value: `images.max_upload_mb`, `review.deadline_hours`, `learning.min_successes_to_activate`, `learning.probation_days`, `learning.demote_after_failures`, `learning.demote_failure_rate`) |
| `GET /admin/config/{key}` | `getConfigValue` | current value, version, and when it was last saved (only if someone changed it) |
| `PUT /admin/config/{key}` | `putConfigValue` | body `value` and `reason`; roles from the contract; bad value gives an error; developer-only keys refused |
| `GET /admin/contacts`, `POST /admin/contacts`, `PUT /admin/contacts/{id}` | `listContacts`, `createContact`, `updateContact` | customer contacts in `svc.customer_contacts` (fields: `customer_id`, `name`, `email`, `phone`, `is_signoff`) |

## 5. The catalogue (`core/catalogue.py`)
Products, fault codes and safety tags are **read from the database every time** (task 698): a new code is a new row, no code change and no restart. `products`, `fault_codes(model_id)`, `known_codes(codes, model_id)` (used to check codes read from photos or typed), `safety_tags`. `register(...)` only **adds** what is missing and never changes an existing row, so a document can never rename or re-grade a code the business already keeps. It runs with the app or worker login (the ingest login has no rights on these tables); the `ingest_run` job calls it with what the parser found.

## 6. The lead dashboards (all in `app/modules/tickets`, routes in `tickets/router.py`)
| Route | Operation id | Source | Content |
|---|---|---|---|
| `GET /lead/board` | `getLeadBoard` | ticket rows | tickets grouped by status for the board |
| `GET /lead/exceptions` | `listLeadExceptions` | records | low confidence, refused requests, SLA risk, failed fixes |
| `GET /lead/metrics` | `getLeadMetrics` | `reports.metrics` | counted from the database at the time of asking (for example closed tickets and times) |
| `GET /lead/reports/weekly` | `getWeeklyReport` | `reports.weekly(days=7)` | what the system did by itself in 7 days |
| `GET /lead/analytics` | `getLeadAnalytics` | `analytics.overview` | numbers about chat, speed, ratings and the new features, "counted, never estimated" |
| `GET /lead/reassignments`, `GET /lead/tickets/{id}/engineers`, `POST /lead/tickets/{id}/reassign` | `listReassignments`, `listEligibleEngineers`, `reassignTicket` | tickets service | who had a ticket and why they did not keep it; eligible engineers; move it |
`service_level.py`: `response_due(ticket)` gives the due time from the customer's contract; `pressure(ticket, est_cost, threshold)` turns due time and cost into a priority hint. Settings used include `sla.response_hours_by_priority` and `approval.cost_threshold`.
Not found in code: any caching of the dashboard numbers; each request counts again.

## 7. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| `config.reload_seconds` | how often stored values are re-read (max 60) | 60 | too long delays a settings change |
| Developer-only environment names | model, price, budget settings | unset | the feature uses its fallback (see Agents) |
| `languages.supported` | languages the app offers | see registry | empty list shown |
| `review.deadline_hours` | customer review wait | see registry | closes too early or late |
| `approval.cost_threshold` | work orders above need approval | null | no approval gate |

## 8. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Value out of range or wrong type | refused, nothing saved | `validate_value` |
| A key with no default is read | `ConfigNotSetError` instead of a silent guess | `require` |
| Lead tries to set a model price | refused | `_refuse_developer_setting` |
| Two processes, one change | seen within 60 s | hot reload |
| Document tries to rename a fault code | ignored: register only adds | `catalogue.register` |
| Wrong setting change | undo from the audit screen | `config.set` inverse operation |
