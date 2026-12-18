# finish_settle graph

`draft_log`: engineer notes become a visit log. `settle`: a confirmed log becomes the list of changes (parts used,
history record). The graph only decides; `app/modules/tickets/settle.py` applies it through the Tool Gateway.
Test: `uv run pytest -q tests/graphs`
