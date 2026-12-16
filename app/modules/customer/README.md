# customer

**Owner:** M5

## What it does
What a signed-in customer may read about their own account (task 303), their chat (tasks 311, 314) and the resume after
login (task 302).

## Routes
| Route | What |
|---|---|
| `GET /customer/assets`, `GET /customer/assets/{id}` | own machines |
| `GET /customer/contacts` | own contacts |
| `GET /customer/tickets/{id}` | one own ticket (the list is in the tickets module) |
| `GET /chat/resume` | call it right after login: the latest thread, whether a question is open, and the open tickets |

The chat routes `/chat/threads...` are in `app/modules/agents/router.py` and call `chat_service.py`.

## Rules
- The customer always comes from the token, never from the request.
- Somebody else's id answers 404, the same as an id that does not exist.
- A chat thread belongs to one user. A colleague on the same account cannot open it.
- The person who raised a ticket is the one who signs it off (`may_review`, task 304).

## Files
- `repository.py` reads: Postgres, or the fixtures without a database
- `service.py` the rules above
- `chat_repository.py` `app.chat_threads` and `app.chat_messages`, with row-level security
- `chat_service.py` saves messages and runs the Intake graph

## Before using it on Postgres
1. Run the migrations (`0007` adds `svc.tickets.created_by_user_id`).
2. Run `python scripts/setup_checkpointer.py` once with the admin login. Without its tables every answer is
   "Sorry, something went wrong".

## How to test
```
uv run pytest -q tests/intake tests/integration/test_intake_api.py tests/integration/test_intake_pg.py
```
