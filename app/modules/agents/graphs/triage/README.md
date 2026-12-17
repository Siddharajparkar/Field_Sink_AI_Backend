# triage graph

`diagnose` -> `estimate` -> `check`. Pure: `app/modules/agents/triage.py` gives it the ticket, the fault table and the
knowledge passages, then routes by cost and does the writes.

Diagnose: the code in the text, else the title sharing most words, else the fault whose knowledge record matches, else
the model (given the passages). The model may only choose a known fault. Every number comes from the database.
Test: `uv run pytest -q tests/graphs tests/integration/test_availability_repeat_knowledge.py`
