# assist graph

Answers a customer's question in plain words, like a general assistant, from three sources only: the customer's own
equipment, the customer's own tickets and the public manual excerpts found for the question. One node, `answer`.
Pure: the chat service (`app/modules/agents/chat.py`) gathers the data under the customer's identity and decides
what to do with the reply. The reply `RAISE_TICKET` means the customer was really reporting a fault.
It runs only when a real model is selected; with the stand-in model the chat quotes the manual as before.
Test: `uv run pytest -q tests/graphs/test_assist.py`
