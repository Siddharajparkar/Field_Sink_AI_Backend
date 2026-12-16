"""Customer chat: stores the thread, runs the Intake graph for each message and does what it decided.

The customer's own rows are read and written under row-level security with their identity; the ticket is created
through the Tool Gateway (tool create_ticket) and then queued for triage.
"""
import uuid
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from app.core.ids import sortable_id
from app.core.security import Claims
from app.db.rls import RlsContext, rls_transaction
from app.jobs.runner import enqueue
from app.modules.agents import registry
from app.modules.agents.tracing import PostgresAgentTracer, run_graph
from app.modules.tickets import service as tk
from app.modules.tool_gateway.service import execute_write
from app.providers import registry as providers

HISTORY = 40  # messages given to the graph
PHOTO_REQUEST = ("Please add photos now if you can: the fault, the error screen and the serial number plate. "
                 "Use the camera button below. It is fine to skip this.")
UNSAFE_REPLY = "I cannot show that answer. Please call your service desk."
BLOCKED_REPLY = "I cannot help with that message. Please describe the equipment problem."


class NotFound(LookupError):
    pass


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _thread(row) -> dict:
    return {"thread_id": row.thread_id, "ticket_id": row.ticket_id, "language": row.language or "en",
            "created_at": _iso(row.created_at)}


def _message(row) -> dict:
    return {"message_id": row.message_id, "thread_id": row.thread_id, "role": row.role, "text": row.text,
            "text_en": row.text_en, "created_at": _iso(row.created_at)}


def create_thread(engine: Engine, claims: Claims, language: str | None) -> dict:
    thread_id = f"th-{uuid.uuid4().hex[:12]}"
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        row = conn.execute(text("INSERT INTO app.chat_threads (thread_id, user_id, language) VALUES (:t, :u, :l) "
                                "RETURNING *"), {"t": thread_id, "u": claims.sub, "l": language or "en"}).first()
    return _thread(row)


def _find(conn, thread_id: str, user_id: str, lock: bool = False):
    row = conn.execute(text("SELECT * FROM app.chat_threads WHERE thread_id = :t AND user_id = :u"
                            + (" FOR UPDATE" if lock else "")), {"t": thread_id, "u": user_id}).first()
    if row is None:
        raise NotFound(f"Chat thread not found: {thread_id}")
    return row


def _messages(conn, thread_id: str) -> list[dict]:
    return [_message(r) for r in conn.execute(text(
        "SELECT * FROM app.chat_messages WHERE thread_id = :t ORDER BY created_at, message_id"), {"t": thread_id})]


def get_thread(engine: Engine, claims: Claims, thread_id: str) -> dict:
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        row = _find(conn, thread_id, claims.sub)
        return {**_thread(row), "messages": _messages(conn, thread_id)}


def _add(conn, thread_id: str, role: str, body: str) -> dict:
    return _message(conn.execute(text(
        "INSERT INTO app.chat_messages (message_id, thread_id, role, text, text_en, created_at) "
        "VALUES (:m, :t, :r, :x, :x, :at) RETURNING *"),
        {"m": sortable_id("m"), "t": thread_id, "r": role, "x": body, "at": datetime.now(UTC)}).first())


def post_message(engine: Engine, claims: Claims, thread_id: str, body: str) -> dict:
    """Store the customer's message and the assistant's answer. Returns the customer's message."""
    ctx = RlsContext.from_claims(claims)
    with rls_transaction(engine, ctx) as conn:
        thread = _find(conn, thread_id, claims.sub, lock=True)  # one answer at a time per thread
        mine = _add(conn, thread_id, "user", body)
        if not providers.get_adapter("guard").check(body, direction="input").allowed:
            _add(conn, thread_id, "assistant", BLOCKED_REPLY)
            return mine
        reply, ticket_id = _answer(engine, claims, thread, _messages(conn, thread_id)[-HISTORY:])
        if not providers.get_adapter("guard").check(reply, direction="output").allowed:
            reply = UNSAFE_REPLY
        _add(conn, thread_id, "assistant", reply)
        if ticket_id and ticket_id != thread.ticket_id:
            conn.execute(text("UPDATE app.chat_threads SET ticket_id = :k WHERE thread_id = :t"),
                         {"k": ticket_id, "t": thread_id})
    return mine


def _answer(engine: Engine, claims: Claims, thread, history: list[dict]) -> tuple[str, str | None]:
    state = run_graph(registry.get_graph("intake"), "intake", {
        "messages": [{"role": m["role"], "text": m["text"]} for m in history],
        "assets": tk.customer_assets(engine, claims.customer_id),
        "tickets": tk.list_tickets(engine, RlsContext.from_claims(claims), None, None, 50, 0)[0],
        "thread_ticket_id": thread.ticket_id, "ticket_id": thread.ticket_id},
        tracer=PostgresAgentTracer(engine))
    action = state.get("action")
    if not action:
        return state["output"], thread.ticket_id
    if action["type"] == "link_ticket":
        return state["output"], action["ticket_id"]
    payload = {"customer_id": claims.customer_id, "asset_id": action["asset_id"], "summary": action["summary"]}
    ticket = execute_write(
        "create_ticket", payload, actor=RlsContext.system(),
        idempotency_key=f"intake:{thread.thread_id}:{action['asset_id']}",
        operation=lambda: tk.create_ticket(engine, **payload, priority=action["priority"],
                                           description=action.get("description")))
    enqueue(engine, "triage_ticket", {"ticket_id": ticket["ticket_id"]})
    note = f"{state['output']}\n\n" if state["output"] else ""  # the safety note, when there is one
    return (f"{note}Done. Your ticket is {ticket['ticket_id']} (priority {ticket['priority']}). "
            f"We will tell you when an engineer accepts it.\n\n{PHOTO_REQUEST}"), ticket["ticket_id"]
