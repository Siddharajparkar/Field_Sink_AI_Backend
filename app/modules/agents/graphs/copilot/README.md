# copilot graph

Phase 0 shell: a straight line of nodes (answer), each asking the LLM port once. M3 replaces the nodes.

Run it in a test: `registry.get_graph("copilot", llm=FakeLLM())` in `app/modules/agents/registry.py`.
Test: `uv run pytest -q tests/graphs`

## Fix path (tasks 182 to 184, M1)
`fix_path.py` is a separate LangGraph sub-graph. `graph.py` (the shell, M3) does not call it yet.

photo (`vision.py`) -> search query -> `search_documents` (`tools.py`) -> enough sources? -> cited answer -> checks (`verify.py`)

```python
graph = build_fix_graph(llm, KnowledgeTools(ctx), ctx, load_photo=blob_loader(blob))   # one graph per request
out = graph.invoke({"input": question, "ticket_id": "t-1", "upload_id": "up-1"})
```
| `status` | Meaning |
|---|---|
| `answered` | `output` has [S#] labels; `citations[0]` is S1 |
| `no_source` | nothing found, not enough, or the answer failed the checks twice |
| `blocked` | the answer held a restricted canary token |
| `unavailable` | the search or the model is down |

For M3: put the safety guard (181) before it and intents (186) around it. The API (185) must check that the engineer may
see the ticket BEFORE it passes `ticket_id` and `upload_id`. Prompts: `prompts/copilot/`. Canary format:
`FSA-CANARY-<ROLE>-<8 hex>`, where ROLE is the lowest role allowed to read the text.

Test: `uv run pytest -q tests/graphs/test_copilot_fix_path.py tests/integration/test_copilot_fix_path_db.py`
