# finish_settle graph

Phase 0 shell: a straight line of nodes (draft_log, settle), each asking the LLM port once. M3 replaces the nodes.

Run it in a test: `registry.get_graph("finish_settle", llm=FakeLLM())` in `app/modules/agents/registry.py`.
Test: `uv run pytest -q tests/graphs`
