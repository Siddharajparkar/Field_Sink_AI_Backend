# intake graph

Customer chat to ticket: `understand` (intent, asset, problem, severity) then `decide` (ask, confirm, or act).
Pure: the chat service (`app/modules/agents/chat.py`) gives it the data and does the writes through the Tool Gateway.

Not done yet: language mirroring (312, 669) needs a real model, photo uploads in chat are ignored,
the duplicate check looks at the same equipment only, not at meaning.
Test: `uv run pytest -q tests/graphs/test_intake.py`
