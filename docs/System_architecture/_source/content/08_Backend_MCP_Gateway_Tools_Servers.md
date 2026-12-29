# Backend: MCP Gateway, MCP Tools and MCP Servers (one document)

## 1. What this is, in simple words
Agents (the AI helpers) must never write SQL. They get two safe doors:
- **MCP servers**: small tool sets (`sms`, `knowledge`, `calculator`, `toolbox`) that an agent can call to **read** facts or do exact maths. MCP means Model Context Protocol, a standard way to describe tools.
- **Tool Gateway** (`app/modules/tool_gateway`): the single checkpoint every **write** goes through. It checks the data shape, checks the role, checks it is not a repeat, writes an audit record with before and after, and makes the change undoable.

**Fact from the code:** there is no network MCP client yet. `app/modules/mcp/client.py` is an empty file and `service.py` is a stub. Agents call the servers **inside the same process** (`asyncio.run(server.call_tool(...))`), after setting who they act for with `acting_as`.

## 2. Architecture diagram
```mermaid
flowchart TD
  AG["Agent graph"] --> TL["tools.py + acting_as"]
  TL --> K["knowledge server<br/>search, section, similar, propose"]
  TL --> CA["calculator server<br/>sum, multiply, divide, percent"]
  SM["sms server<br/>get_*, create_*, update_*"] --> GW
  SV["chat, settle, dispatch services"] --> GW
  subgraph GW["Tool Gateway execute_write"]
    direction TB
    V["1 schema"] --> R["2 role"] --> CT["3 cost gate"] --> ID["4 idempotency"] --> OP["5 write"] --> AU["6 audit"]
  end
  AU --> DB[("app.audit_log")]
  DB --> UN["POST /audit/id/undo"]
  K --> RE["retrieval + RLS database"]
```

## 3. The MCP registry and mounting
- `app/modules/mcp/registry.py`: `SERVERS = {sms, knowledge, calculator, toolbox}`. A new server is a folder under `servers/` plus ONE line here. `build_server(name)` imports the module and calls `build()`.
- `app/modules/mcp/router.py`: `setup(app, settings)` mounts every server at `/mcp/<name>/mcp` (streamable HTTP, stateless, JSON). **Skipped when `APP_PROFILE=production`**, so mock tools are never exposed in production. DNS-rebinding host checks are switched off because host names vary in dev and test.
- Contracts: `contracts/mcp/sms-mcp.json`, `knowledge-mcp.json`, `calculator-mcp.json`. `toolbox` has no contract (optional helper; no agent calls it).

## 4. The four servers and their tools
| Server | Tool | What it does | Writes? |
|---|---|---|---|
| knowledge | `search_documents(query, product_id, doc_types, top_k)` | hybrid search over active documents the caller's role may read | no |
| knowledge | `get_section(chunk_id)` | one section; a forbidden section looks like a missing one | no |
| knowledge | `similar_work_orders(fault_id, model_id, top_k)` | active resolved cases for a fault (never candidates) | no |
| knowledge | `propose_kb_entry(title, body, ticket_id)` | stores a **candidate**, never searchable until the learning gates pass; refused for `anonymous` | candidate only |
| calculator | `sum`, `multiply`, `divide`, `percent` | exact decimal arithmetic with optional `places` | no |
| calculator | `hours_to_sla(opened_at, sla_hours, now)` | hours left to the SLA | no |
| sms | `get_asset`, `get_contract`, `check_stock`, `get_ticket`, `get_work_order` | read the service system under the caller's rights | no |
| sms | `create_ticket`, `create_work_order`, `update_work_order_status` | writes, each through `execute_write` | yes, via gateway |
| toolbox | `get_server_time` | returns the server time | no |
Two modes: with `DATABASE_URL` the tools use the database; without it (tests) they read `fixtures/*.json` with the same access rule.

## 5. Who is acting: `acting_as.py`
A context variable holds an `RlsContext`. `current()` returns it or `ANONYMOUS` (role `anonymous`). Anonymous may read public knowledge only and write nothing, so **a forgotten context can never widen access**. Agents wrap each call: `with acting_as(ctx): ...`. An HTTP caller has no sign-in, so it acts as anonymous.

## 6. Which agent may call which tool
- FIXORA fix path -> `knowledge.search_documents` and `get_section` only (`ALLOWED_TOOLS` in `graphs/copilot/tools.py`). Setting `agents.copilot_tools` can narrow this list, never widen it; else `ToolNotAllowed`.
- Triage estimate -> `calculator.sum`, `multiply`, `divide`, `percent` only (`graphs/triage/tools.py`). Any other tool name returns `{"error": ...}` to the model so it can correct itself.
- Customer chat creates a ticket through `execute_write("create_ticket", ...)` directly (not through the sms server).

## 7. The Tool Gateway step by step (`tool_gateway/service.py`)
1. `execute_write(tool_name, payload, actor, idempotency_key, operation, snapshot=None, inverse_op=None)`.
2. Payload must be a dict and the key a non-empty string, else `ToolValidationError`.
3. `validate_payload`: JSON Schema (Draft 2020-12), `additionalProperties: false`. Unknown tool: `ToolGatewayError`.
4. Role policy, `POLICIES`:

| Tool | Allowed roles | Permission name |
|---|---|---|
| `create_ticket` | system, lead, admin | `tickets.write` |
| `create_work_order` | system, lead, admin | `work_orders.write` |
| `update_work_order_status` | system, lead, admin, engineer | `work_orders.update_status` |
Wrong role: `ToolAuthorizationError`.
5. `create_work_order` only: `enforce_cost_threshold(est_cost, approval.cost_threshold, approval_ref)`. An estimate at or above the threshold needs an approval reference.
6. `snapshot()` (optional) captures the "before" state.
7. The ledger runs the operation once for a key. With a database it is `PgWriteLedger` storing keys as `tool:<key>` in `app.idempotency_keys`; without one it is an in-memory ledger. The same key with a different payload raises `WorkOrderConflict`; the same key and payload returns the first result.
8. After the operation, an `AuditEntry` (`action = tool_gateway.<tool>`, `entity` = ticket or work order id, `before`, `after`, `inverse_op`) is written by `get_audit_writer()`.
9. If the operation fails, the reserved key is released so a retry is possible.

## 8. Audit view and undo (`tool_gateway/router.py`, `changes.py`)
- `GET /audit` (`listAudit`): newest 500 rows from `app.audit_log`, paged, each with `undoable`.
- `POST /audit/{id}/undo` (`undoAudit`, role from the contract): `409` if the entry is not undoable.
- Row changes (`inverse_op.op = row`): allowed only for tables `svc.tickets`, `svc.work_orders`, `svc.engineer_availability`, `svc.customer_contacts`. Undo locks the row and **refuses if the record changed again** ("undo the newer change first"). A created ticket or work order is **cancelled, not deleted** so history stays. Approval decisions are logged but not undoable. After undo the affected engineer and customer get a "Correction" notice.
- Settings (`inverse_op.op = config.set`): put back through the config service when a previous value existed.
- Undo itself writes an `undo` audit row (not undoable again).

## 9. Configuration
| Name | Purpose | Default | If wrong |
|---|---|---|---|
| `APP_PROFILE` | `production` removes the `/mcp/*` mounts | see Setup Guide | mock tools exposed in non-production only |
| `approval.cost_threshold` | work orders at or above need lead approval | null (off) | null means no approval gate |
| `agents.copilot_tools` | narrows FIXORA tools | null (all allowed two) | unknown tool name refused |
| `DATABASE_URL` | switches gateway ledger and MCP tools to the database | unset in tests | in-memory ledger is not durable |

## 10. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Agent retries a write | same key returns the first result, no duplicate | `PgWriteLedger` |
| Same key, different data | conflict error | `idempotency.KeyReused` |
| Agent reads restricted manual | filtered by role in SQL and RLS; canary check | `retrieval.service`, `copilot/verify.py` |
| Call with no sign-in | acts as anonymous, no writes | `acting_as.py` |
| Undo after the record changed | refused | `changes.undo` |
| Process restart with in-memory ledger | **Not handled** (dev only) | `service._gateway_ledger` |
| Network MCP client | **Not found in code** | `mcp/client.py` empty |
