# Backend: The Agents (SERVA, FIXORA and the helpers)

## 1. What this part is, in simple words
The app has two chat assistants and four quiet helpers. All of them live in `app/modules/agents/`.
- **SERVA** is the customer chatbot. It listens, asks what is wrong, and raises a ticket after the customer says yes (`chat.py`, graphs `intake` and `assist`).
- **FIXORA** is the engineer assistant. It answers questions about one job from the job records, proven fixes and the manuals (`copilot.py`, graphs `copilot` and the cited fix path).
- **Triage** picks the fault and works out the cost (`triage.py`, graph `triage`).
- **Dispatch** picks which engineer gets a job (`dispatch.py`, graph `dispatch`).
- **Rework** writes the brief for a reopened ticket (`rework.py`, graph `rework`).
- **Scope** decides whether a chat message may be answered at all (`scope.py`, graph `scope`).
- **Finish and settle** turns engineer notes into a visit log and a plan for closing the job (graph `finish_settle`).

Golden rule used everywhere: **a graph only thinks, the service around it writes.** Graphs are "pure": they get facts in and give a decision out. Writes go through the Tool Gateway (see the MCP/Gateway document).

## 2. Architecture diagram
```mermaid
flowchart TD
  U["Customer (SERVA) or Engineer (FIXORA)"] --> LIM["limits: rate limit"]
  LIM --> GU["guard: safety check"]
  GU --> SC["scope: records, then model"]
  SC --> GR["graph: intake, assist, copilot"]
  GR --> OUT["reply stored in chat or copilot tables"]
  GR --> GW["Tool Gateway (create ticket)"]
  GR --> RET["retrieval and fast path"]
  GR -.-> TR["tracing: agent_runs, agent_steps"]
  BUD["budget"] -.-> TR
  JOB["Job queue"] --> HELP["triage, dispatch, rework services"]
```

## 3. Sub-modules and features (one by one)
| File | What it does |
|---|---|
| `chat.py` | Customer chat: threads and messages in `app.chat_threads` / `app.chat_messages`, runs SERVA, creates the ticket. |
| `copilot.py` | Engineer chat: sessions `app.copilot_sessions`, messages `app.copilot_messages`, the answer order (tier 1, 2, 3). |
| `copilot_support.py` | Photo reading for FIXORA, "on topic" check for the stand-in model, similar photo cases. |
| `facts.py` | Reads the job facts from the database (job, fault, causes, parts, advice, earlier work) for the engineer who owns the job. |
| `faq.py` | Answers plain customer questions from the public manuals without opening a ticket. |
| `scope.py` | What each assistant may talk about (section 5). |
| `limits.py` | Message rate limit and pause after repeated blocked messages. |
| `refusals.py` | Records a blocked message (`safety.refused` audit row) and tells the leads. |
| `budget.py` | Spending limit on the AI model per ticket, per day and per task. |
| `actions.py`, `blocks.py` | Suggested action buttons under a FIXORA answer, and the answer split into display blocks with follow-up questions. |
| `triage.py`, `dispatch.py`, `rework.py` | Services that gather facts, run the graph and apply the result. |
| `tracing.py`, `registry.py`, `state.py`, `checkpointer.py` | The LangGraph frame (see the LangGraph document). |

## 4. Step by step: customer message to ticket (SERVA)
1. `POST` a chat message. `chat.post_message` locks the thread row (`FOR UPDATE`), so only one answer runs per thread at a time.
2. `limits.stopped()` counts the user's messages (settings `bot.rate_limit`, `bot.block_pause`). Over the limit the user gets a one-line reply from `bot.limit_replies`.
3. The `guard` adapter checks the text. If the safety service is down (`guard unavailable...`), nobody is blamed: the customer is told to try again. If blocked, `refusals.tell_lead` writes an audit row and notifies leads.
4. `_answer` loads the customer's equipment and tickets. If the message is a fault report or a question, `scope.customer` may refuse it (other ticket, other product, unrelated).
5. A plain question may be answered by `faq.answer` or by the `assist` graph (real model only), which quotes only this customer's data and public manuals.
6. Otherwise the `intake` graph runs: node `understand` fills slots (problem, equipment, priority, fault), node `decide` picks the reply. It asks which equipment, asks follow-up questions, shows a summary and waits for "yes".
7. On "yes" the graph returns the action `create_ticket`. `chat._answer` calls `execute_write("create_ticket", ...)` with key `intake:<thread>:<asset>`. Open-ticket limits (`tickets.max_open_per_*`) may refuse it.
8. A `triage_ticket` job is queued. The customer sees the ticket number and a request for photos.
9. The reply passes the output guard. The message is stored and the thread is linked to the ticket.

## 5. Step by step: engineer question to answer (FIXORA)
1. `copilot.post_message`: rate limit, then guard, then `scope.engineer` (records first, model second).
2. A photo, when attached, is read for error codes (`copilot_support.read_photo`).
3. `facts.job_facts` loads the job. If the question matches `FIX_QUESTION` (fix, repair, cause, why...) the **proven fix** is tried first: tier 1 (same model and fault code) then tier 2 (same meaning). Gated by `flags.fastpath_enabled`.
4. If none: the knowledge search gives passages (`_sections`; a passage that looks like a hidden instruction is dropped).
5. `_from_the_manuals` runs with a time limit `copilot.time_limit_seconds`. A real model uses the strict cited path (graph `fix_path`); otherwise graph `copilot` composes the answer from facts.
6. Slow or failed: the engineer gets the job facts only, with a notice (tier `facts_only`).
7. Similar earlier photo cases are added. The output guard runs. If blocked the reply is "I cannot show that answer".
8. The answer is stored with its citations, tier and `safety_verbatim`. `actions.propose` adds suggested buttons.

## 6. Code walkthrough
- **Scope (`scope.py`)**: `_records` is plain code. It finds ticket or work order or serial numbers in the message that are not the user's own, product names of other models, and fault codes that look right but do not exist for this machine. Only then `_judged` runs the `scope` graph (prompt `prompts/scope/check.md`, model `agents.scope_model`). Result is one of `other_ticket`, `other_product`, `restricted`, `unrelated`; the refusal line comes from `bot.refusals_customer` / `bot.refusals_engineer`.
- **Limits**: `_paused` looks at audit rows `safety.refused`; `blocked` refusals inside `window_minutes` pause the assistant for `pause_minutes`.
- **Budget**: `over_limit(ticket_id, graph)` sums `app.agent_runs.cost`. Over limit: the call goes to `agents.mini_model`, or no call is made and the rule-based answer is used. Leads are told once a day (`tell_leads`).
- **Prompts** (`prompts/`): `intake/extract.md`, `assist/answer.md`, `copilot/answer.md`, `copilot/cited_answer.v1.txt`, `copilot/sufficiency.v1.txt`, `copilot/vision_extract.v1.txt`, `triage/diagnose.md`, `triage/estimate.md`, `dispatch/choose.md`, `rework/brief.md`, `scope/check.md`, `retrieval/query_rewrite.v1.txt`, `retrieval/rerank.v1.txt`, `eval/faithfulness.v1.txt`. They are text files loaded by `app/core/prompts.py`, so wording changes need no code change.
- **Data**: `app.chat_threads`, `app.chat_messages`, `app.copilot_sessions`, `app.copilot_messages` (with `tier`, `citations`, `safety_verbatim`), `app.agent_runs`, `app.agent_steps`, `app.audit_log`.

## 7. Configuration used by the agents
| Setting | Purpose | What goes wrong if wrong |
|---|---|---|
| `bot.rate_limit` | messages per minute and per day | too low blocks real users |
| `bot.block_pause` | blocked count, window and pause minutes | too strict pauses honest users |
| `bot.limit_replies`, `bot.refusals_customer`, `bot.refusals_engineer` | the one-line replies | missing key stops the reply (`require`) |
| `agents.scope_model`, `agents.mini_model` | model names for scope and over-budget calls | empty means the default model |
| `agents.max_output_tokens` | cap per graph | too small cuts answers |
| `budget.per_ticket`, `budget.per_day`, `budget.per_day_by_task` | spend limits (developer-only) | reached: rules answer instead of the model |
| `copilot.time_limit_seconds`, `copilot.history_messages`, `copilot.history_chars`, `copilot.embed_retries`, `copilot.follow_ups` | FIXORA behaviour | too short a limit means facts-only answers |
| `flags.fastpath_enabled`, `learning.fastpath_symptom_overlap`, `learning.fastpath_gate_threshold` | proven-fix path | off: always manuals |
| `assist.history_messages` | messages given to the assist graph | |
| `tickets.max_open_per_*` | open-ticket limits | customer told the limit text |
The full list with defaults is in the Config Registry PDFs.

## 8. Edge cases
| Problem | How the code handles it | Where |
|---|---|---|
| Model down or slow | rules still raise the ticket; FIXORA returns job facts | `intake/graph.py` (H-6), `copilot._within_time` |
| Safety service down | not treated as an attack, user asked to retry | `refusals.is_outage` |
| Attack text hidden inside a manual passage | passage dropped | `copilot._sections` |
| Customer asks about another ticket or machine | refused by records check | `scope._records` |
| Same ticket raised twice | idempotency key plus "already open ticket" link | `chat._answer`, `intake.decide` |
| Customer asks for a person | leads notified | `chat._ask_for_a_person` |
| Spending limit hit | smaller model or rules, leads told once a day | `budget.py`, `tracing.MeteredLLM` |
| Engineer asks about someone else's job | refused | `facts.job_facts` (engineer id) |
