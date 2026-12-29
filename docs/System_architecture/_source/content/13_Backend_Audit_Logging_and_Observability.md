# Backend: Audit Logs, Agent Traces and Observability

## 1. What this is, in simple words
The app keeps four different kinds of record so you can answer "who did what, when, and why did the AI say that".
| Record | Where | Answers |
|---|---|---|
| **Audit log** | table `app.audit_log` | who changed or decided what (before and after, and how to undo) |
| **Agent trace** | tables `app.agent_runs`, `app.agent_steps` | what each AI graph did, node by node, with tokens, time and cost |
| **Config history** | table `app.config_history` | every settings change and who made it |
| **Application log** | JSON lines on standard output | errors and warnings of the running server |

## 2. Architecture diagram
```mermaid
flowchart TD
  W["Writers: Tool Gateway, learning gates,<br/>config service, safety refusals, admin"] --> AW["AuditWriter port"]
  AW --> PG[("app.audit_log")]
  TRG["DB trigger app.log_change"] --> PG
  PG --> API["GET /audit, POST /audit/id/undo<br/>(lead audit screen)"]
  RUN["run_graph + traced nodes"] --> TR[("agent_runs, agent_steps")]
  CF["Config service"] --> CH[("config_history")]
```

## 3. The audit log
**Table** `app.audit_log` (migration 0001): `audit_id`, `actor`, `action`, `entity`, `before` (JSON), `after` (JSON), `inverse_op` (JSON), `at`.
**Writer port** `app/core/audit/__init__.py`: `AuditEntry(actor, action, entity, before, after, inverse_op)` and the `AuditWriter` protocol. `MemoryAuditWriter` is used in tests and when there is no database. `app/core/audit/pg.py` `PgAuditWriter.write` inserts one row in its own transaction. `get_audit_writer()` in `app/core/deps.py` returns the right one.

**Actions found in the code**
| Action | Written by | Meaning |
|---|---|---|
| `tool_gateway.<tool>` | `tool_gateway/service.py` | an agent or service write (create ticket, work order, status) |
| `change.<table>.<insert/update/delete>` | trigger `app.log_change` (migration 0012) | any change to tickets, work_orders, engineer_availability, customer_contacts, approvals, whichever code did it |
| `config.set` | config service | a setting changed (with previous value for undo) |
| `learning.decide`, `learning.decide_lesson` | `learning/gates.py` | lead approved or rejected a fix or lesson |
| `learning.refresh` | `learning/refresh.py` | the 120-day refresh ran (counts) |
| `safety.refused` | `agents/refusals.py` | a message was blocked by the safety check; also drives the pause rule |
| `triage.approval_requested` | `agents/triage.py` | a costly job was sent for approval |
| `auth.passkeys_reset` | `auth/admin_router.py` | admin cleared a user's passkeys |
| `kb.document_removed` | `kb_admin/service.py` | a document was removed from the knowledge base |
| `undo` | `tool_gateway/changes.py` | an undo was applied |
The database trigger takes the actor from the session variables `app.user_id`, then `app.role`, else `system`. This is why it records even changes made by code that forgot to log.

## 4. How agents are audited
1. **Every graph run** is one row in `app.agent_runs` (`run_id`, `ticket_id`, `graph`, `status`, `prompt_version`, `cost`, `started_at`, `finished_at`). Status: `running`, then `completed`, `waiting` or `failed`.
2. **Every node run** is one row in `app.agent_steps` (`step_id`, `run_id`, `node`, `tokens`, `detail`). `detail` JSON holds `tokens_in`, `tokens_out`, `latency_ms`, `status` (`completed`, `failed`, `interrupted`), `model`, `cost`, `error_type` and optional `notes` (for example `verifier=passed`, `calculator_calls`).
3. Each trace write is its **own short transaction**, so a step stays saved even when a later node fails.
4. **Writes by agents** also leave an audit row with before and after through the Tool Gateway.
5. **Spend** is the sum of `agent_runs.cost`; `budget.py` reads it to enforce limits.
6. **Refused messages** leave `safety.refused` rows and a lead notification.
Not found in code: a screen that lists `agent_runs` and `agent_steps`; they are read with SQL.

## 5. How the whole application is audited
- **Settings**: `app.config_values` holds the current value with a version; `app.config_history` keeps every old value with `changed_by` and `reason`. Admin changes are audited and undoable.
- **Idempotency**: `app.idempotency_keys` keeps request keys and stored responses so repeats are safe.
- **Learning decisions**: each fix has a state (candidate, active, retired and so on) and decisions are logged (see the Learning PDF).
- **Notifications** to leads record escalations (`kind = escalation`).
- **Redaction**: log messages pass `redact_contact`, so phone numbers and emails are hidden.

## 6. Application logs (`app/core/logging.py`)
`setup_logging(level)` replaces handlers with one stream handler. `JsonFormatter` writes `{"time","level","logger","message"}` and `exception` when present, both redacted. Level comes from settings (`LOG_LEVEL`). Log lines may contain the demo password in local demo runs only; do not copy them into tickets.

## 7. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| `LOG_LEVEL` | log detail | INFO | too low hides warnings |
| `agents.cost_per_1k_input_tokens`, `agents.cost_per_1k_output_tokens` | cost per step | unset | cost column stays empty |
| `budget.*` | spend limits | unset | no limit |
| `bot.block_pause` | uses `safety.refused` rows | see registry | |
| `DATABASE_URL` | without it audit and traces stay in memory | | lost on restart |

## 8. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Audit table write fails during a refusal | error logged, refusal still happens | `refusals.tell_lead` |
| A node crashes | step row saved as failed, run marked failed | `tracing.traced`, `run_graph` |
| Code changes a row without logging | trigger logs it anyway | migration 0012 |
| Undo of newer change | refused with conflict | `changes.undo` |
| No database | in-memory writers, nothing durable | `MemoryAuditWriter`, `MemoryAgentTracer` |
| Audit list is limited | only newest 500 rows are returned by `/audit` | `tool_gateway/router.py` |
