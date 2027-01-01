# Backend: LangGraph Graphs and the Components We Use

## 1. What LangGraph is here, in simple words
LangGraph lets us write an AI task as a small flow chart: boxes (nodes) that each do one step, joined by arrows (edges), sharing one "state" dictionary. We use it for **8 graphs**. Every graph is **pure** (no database inside), every node is wrapped so its cost and time are recorded, and a graph is added to the app by one line in the registry.

## 2. LangGraph pieces we use
| LangGraph piece | Where used | Why |
|---|---|---|
| `StateGraph` | every `graphs/*/graph.py` | builds the flow chart |
| `START`, `END` | every graph | entry and exit |
| `add_node`, `add_edge` | every graph | straight-line flows |
| `add_conditional_edges` | `copilot/fix_path.py` (after `sufficiency`) | skip the answer when sources are not enough |
| `compile(checkpointer=...)` | every graph | optional saved progress |
| `GraphInterrupt` | `tracing.traced` | recorded as status "interrupted" (waiting for a human) |
| `PostgresSaver`, `MemorySaver` | `agents/checkpointer.py` | saved progress; tables in schema `app`, created by `scripts/setup_checkpointer.py` |
| `TypedDict` state, `BaseState` | `agents/state.py` | shared keys: `ticket_id`, `input`, `output`, `path` |
**Not found in code:** a normal request path that passes a checkpointer. The callers (`chat.py`, `copilot.py`, `triage.py`...) call `registry.get_graph(name)` without one, because each graph rebuilds what it needs from the database on every call. The checkpointer module and setup script exist for graphs that need to pause for a human.

## 3. Registry and build rule
`agents/registry.py` holds `GRAPHS`, a dictionary from name to module path:
`intake, triage, assist, copilot, finish_settle, dispatch, rework, scope`. `get_graph(name, llm=None, checkpointer=None, **kwargs)` imports the module and calls its `build(llm, checkpointer)`. Unknown name raises `UnknownGraphError`. If no LLM is given, the `llm` adapter is taken from the provider registry (Azure or Fake).

## 4. The diagrams
### 4.1 Intake (SERVA)
```mermaid
flowchart LR
  S(["START"]) --> U["understand"] --> D["decide"] --> E(["END"])
```
`understand` uses plain rules first, then one optional model call (prompt `intake/extract.md`) for severity and summary. `decide` returns `output`, `action` (`create_ticket`, `link_ticket`, `call_person`) and `ask` (for example "equipment" so the screen shows choices).

### 4.2 Triage
```mermaid
flowchart TD
  S(["START"]) --> A["diagnose"] --> B["estimate"] --> C["check"] --> E(["END"])
```
`diagnose`: rules (code in text, title words, knowledge record words), then the model may only choose an id from the machine's fault list; an invented id is refused and asked again. `estimate`: the model works the sum with the calculator MCP tools (`sum`, `multiply`, `divide`, `percent`); up to `max_rounds` rounds and `max_retries` retries. `check`: recomputes parts, labour, total from facts; the action is `route` (with cost, hours, parts) or `needs_review` (with a reason).

### 4.3 Copilot answer (FIXORA, facts path)
```mermaid
flowchart LR
  S(["START"]) --> A["compose"] --> B["verify"] --> E(["END"])
```

### 4.4 FIXORA cited fix path (real model)
```mermaid
flowchart TD
  S(["START"]) --> V["vision_extract: error codes from photo"]
  V --> SE["search: rewrite query, knowledge MCP search, drop canary leaks"]
  SE --> SU{"sufficiency: enough sources?"}
  SU -- "yes" --> CA["cited_answer: answer, verify, retry once"]
  SU -- "no or unavailable" --> E(["END"])
  CA --> E
```
Statuses: `answered`, `no_source`, `blocked`, `unavailable`. Everything fails closed: if it cannot be checked the engineer sees "No reliable source", never a guess.

### 4.5 One-node graphs
```mermaid
flowchart LR
  A(["START"]) --> B["dispatch: choose"] --> C(["END"])
  D(["START"]) --> F["rework: write"] --> G(["END"])
  H(["START"]) --> I["scope: check"] --> J(["END"])
  K(["START"]) --> L["assist: answer"] --> M(["END"])
```
- **dispatch/choose**: the model picks one engineer from an eligible list (eligibility by records is decided before). A reply naming nobody on the list is sent back; after `max_retries` the job goes to the lead.
- **rework/write**: brief with `what_was_done`, `still_wrong`, `suspected_causes` (max 3), `parts_to_check` (only part numbers in the machine's catalogue), `advice`. Falls back to a brief built from records.
- **scope/check**: classification only.
- **assist/answer**: plain-words answer, or the keyword `RAISE_TICKET` meaning "this is a fault report".

### 4.6 Finish and settle
```mermaid
flowchart LR
  S(["START"]) --> D["draft_log"] --> T["settle"] --> E(["END"])
```
`draft_log` finds hours by text pattern, catalogue parts named in the notes, and one root cause when exactly one description shares two words. `settle` matches the confirmed log's parts to the catalogue and lists unmatched ones. Nothing is invented.

## 5. Shared components around every graph (`tracing.py`)
- `run_graph(graph, name, payload, tracer, config)`: one call = one row in `app.agent_runs`; ends as `completed`, `waiting` (stopped at an interrupt) or `failed`.
- `traced(name, fn)`: wraps a node so each run writes one `app.agent_steps` row with tokens in/out, latency, status, model, cost and error type.
- `metered(llm)` returns `MeteredLLM`: counts tokens per node, applies the budget (`budget.over_limit`), the mini model fallback and `agents.max_output_tokens`.
- `TokenCostMeter`: cost = tokens × `agents.cost_per_1k_input_tokens` / `agents.cost_per_1k_output_tokens` (developer-only settings).
- `note(**facts)`: adds facts such as `verifier=passed` to the step row.
- Context variables hold the running run and the node counter, so parallel nodes keep separate counts and the run id never enters saved state.
- `MemoryAgentTracer` is used in tests or when there is no database.

## 6. Verifier rules for FIXORA answers (`copilot/verify.py`)
Plain Python, no model. Every statement line must end with `[S#]`; each `[S#]` must be a real source; every number and code on a line must appear in the cited source or the question. **Canary tokens** `FSA-CANARY-<ROLE>-<8 hex>` mark restricted documents. If one appears for a role not allowed to read it, the text is dropped (search) or the answer is blocked. Two failed attempts give "No reliable source".

## 7. Configuration
| Setting | Meaning |
|---|---|
| `ADAPTERS__LLM` (env) | `azure` real model, `fake` stand-in |
| `agents.copilot_tools` | narrows the knowledge tools FIXORA may call (it can only narrow, never widen) |
| `agents.cost_per_1k_input_tokens`, `agents.cost_per_1k_output_tokens` | prices for the cost column |
| `agents.max_output_tokens` | output cap per graph name |
| `agents.mini_model`, `agents.scope_model` | model names |
| `retrieval.top_k` | sources the search returns (8) |

## 8. Edge cases
| Problem | Handling | Where |
|---|---|---|
| Model invents a fault id or engineer | refused, asked again, then lead review | triage, dispatch graphs |
| Model gets arithmetic wrong | Python recheck; `needs_review` | `triage/graph.check_estimate` |
| Model returns bad JSON | retry, then records-only fallback | rework, scope, dispatch |
| Node fails | step row saved as failed, run marked failed | `tracing.traced`, `run_graph` |
| Hidden instructions or restricted text in sources | dropped or blocked | `fix_path.search`, `verify` |
