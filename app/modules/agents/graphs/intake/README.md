# intake graph

**Owner:** M5

## What it does
Turns a customer's chat into a ticket (tasks 311 and 314). English only.

```
route_intent -> ticket_status | other_request | identify_asset
identify_asset -> fill_slots -> classify_severity -> confirm_summary -> create_ticket
```
`ask_customer` stops the run with an interrupt when something is missing. The customer's next message resumes it.
At the summary the customer can confirm, correct any detail (`apply_change`) or cancel.

**Mandatory:** the machine, what is wrong, the error code (or "no code"), and whether anyone could be hurt.
**Optional:** a photo, added to the ticket afterwards with `POST /uploads`.

## Files
- `graph.py` the nodes, the edges and the texts the customer sees
- `understand.py` reads facts out of the customer's words: rules first, the model only for what the rules cannot see
- `rules.py` the priority. Fixed rules; the model never decides it
- `tools.py` the only tool it may use: `create_ticket` of sms-mcp
- `prompts/intake/*.v1.txt` the prompts

## Priority
| What | Level |
|---|---|
| A safety concern | P1, always |
| Fault severity Critical / Major / Minor / Info | P1 / P2 / P3 / P4 |
| No known severity | P2 (as Major), unless the model points at a fault in the catalogue; then that fault's severity |
| Contract response time of 4 h or less, or the machine completely out of use | one level higher, one step in total |

The numbers and words are in config key `intake.priority_rules`. Tickets store `critical`, `high`, `medium` or `low`.

## How it is used
The chat routes call `app/modules/customer/chat_service.py`, which builds the graph for the signed-in customer. With
the Fake LLM the whole conversation still works, because every missing detail is asked directly.

## How to test
```
uv run pytest -q tests/intake tests/integration/test_intake_api.py tests/integration/test_intake_pg.py
```

## Not here yet
- `create_ticket` writes to memory until M2 replaces the sms-mcp stub (tasks 122, 141).
- Language mirroring (312), duplicate check (313) and FAQ answers (381) are on hold.
