# intake graph

Phase 0 shell: a straight line of nodes (collect, summarise), each asking the LLM port once. M5 replaces the nodes.

Run it in a test: `registry.get_graph("intake", llm=FakeLLM())` in `app/modules/agents/registry.py`.
Test: `uv run pytest -q tests/graphs`
