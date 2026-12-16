# agents

**Owner:** M3 (intake graph: M5)

## What it does
Customer chat and Copilot routes, the graph registry and the LangGraph checkpointer. Add a graph: a folder under `graphs/` plus one line in `registry.py`.

## Routes
`/chat/*`, `/copilot/*`

## Status
The intake graph is real: the chat routes run it through `app/modules/customer/chat_service.py`. Phase 0: graph shells (triage, copilot, finish_settle) run with the Fake LLM and Copilot answers are fixed.

## How to run
```
uv run uvicorn app.main:app --reload   (then open http://127.0.0.1:8000/docs)
```

## How to test
```
uv run pytest -q -k graphs
```

## Rules
- Other modules call this module's Python functions (`service.py`), never its tables.
- Agents never write SQL.
- Foundation code (`app/core`, `app/providers`, `app/db`) never imports this module.
