"""Customer chat: stores the thread, runs the Intake graph for each message and does what it decided.

The customer's own rows are read and written under row-level security with their identity; the ticket is created
through the Tool Gateway (tool create_ticket) and then queued for triage.
"""
import logging
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime

from sqlalchemy import Engine, text

from app.core.ids import sortable_id
from app.core.redaction import redact_contact
from app.core.security import Claims
from app.db.rls import RlsContext, rls_transaction
from app.jobs.runner import enqueue
from app.modules.agents import faq, limits, refusals, registry, scope
from app.modules.agents.graphs.assist.graph import RAISE
from app.modules.agents.graphs.intake import rules
from app.modules.agents.tracing import PostgresAgentTracer, run_graph
from app.modules.notifications import service as notifications
from app.modules.retrieval.service import search
from app.modules.tickets import service as tk
from app.modules.tool_gateway.service import execute_write
from app.providers import registry as providers

log = logging.getLogger(__name__)
_ASK: ContextVar[str | None] = ContextVar("chat_ask", default=None)  # what the reply being written asks for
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
    out = {"message_id": row.message_id, "thread_id": row.thread_id, "role": row.role, "text": row.text,
           "text_en": row.text_en, "created_at": _iso(row.created_at)}
    if getattr(row, "ask", None):
        out["ask"] = row.ask
    return out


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


def _add(conn, thread_id: str, role: str, body: str, ask: str | None = None) -> dict:
    return _message(conn.execute(text(
        "INSERT INTO app.chat_messages (message_id, thread_id, role, text, text_en, created_at, ask) "
        "VALUES (:m, :t, :r, :x, :x, :at, :k) RETURNING *"),
        {"m": sortable_id("m"), "t": thread_id, "r": role, "x": body, "at": datetime.now(UTC), "k": ask}).first())


def post_message(engine: Engine, claims: Claims, thread_id: str, body: str) -> dict:
    """Store the customer's message and the assistant's answer. Returns the customer's message."""
    ctx = RlsContext.from_claims(claims)
    stop = limits.stopped(engine, claims.sub)
    with rls_transaction(engine, ctx) as conn:
        thread = _find(conn, thread_id, claims.sub, lock=True)  # one answer at a time per thread
        mine = _add(conn, thread_id, "user", body)
        if stop:
            _add(conn, thread_id, "assistant", stop)
            return mine
        checked = providers.get_adapter("guard").check(body, direction="input")
        if not checked.allowed:
            if refusals.is_outage(checked.reasons):  # not judged: no attack, nobody is told, the customer asks again
                _add(conn, thread_id, "assistant", limits.busy_line())
                return mine
            refusals.tell_lead(claims.sub, "customer chat", body, checked.reasons)
            _add(conn, thread_id, "assistant", BLOCKED_REPLY)
            return mine
        _ASK.set(None)
        reply, ticket_id = _answer(engine, claims, thread, _messages(conn, thread_id)[-HISTORY:])
        asked = _ASK.get()
        if not providers.get_adapter("guard").check(reply, direction="output").allowed:
            reply, asked = UNSAFE_REPLY, None
        _add(conn, thread_id, "assistant", reply, asked)
        if ticket_id and ticket_id != thread.ticket_id:
            conn.execute(text("UPDATE app.chat_threads SET ticket_id = :k WHERE thread_id = :t"),
                         {"k": ticket_id, "t": thread_id})
    return mine


def _answer(engine: Engine, claims: Claims, thread, history: list[dict]) -> tuple[str, str | None]:
    said = history[-1]["text"]
    earlier = [m["text"] for m in history[:-1] if m["role"] == "user"]
    assets = tk.customer_assets(engine, claims.customer_id)
    if rules.intent(said) in ("report", "off_topic") or faq.asks(said, assets):  # a report or a question: may it be answered at all?
        mine = tk.list_tickets(engine, RlsContext.from_claims(claims), None, None, 50, 0)[0]
        if outside := scope.customer(engine, said, assets, [t["ticket_id"] for t in mine], earlier, thread.ticket_id):
            return scope.refusal("customer", outside), thread.ticket_id
    reporting = any(rules.intent(m) == "report" and not faq.asks(m, assets) for m in earlier)
    if not reporting and rules.intent(said) == "report" and faq.asks(said, assets) \
            and (explained := _explain(engine, claims, thread, history, assets)):
        return explained, thread.ticket_id
    if not thread.ticket_id and not reporting and (found := faq.answer(engine, RlsContext.from_claims(claims), said)):
        return found, None
    state = run_graph(registry.get_graph("intake"), "intake", {
        "messages": [{"role": m["role"], "text": m["text"]} for m in history],
        "assets": assets, "faults": tk.fault_catalogue(engine, [a["model_id"] for a in assets]),
        "tickets": tk.list_tickets(engine, RlsContext.from_claims(claims), None, None, 50, 0)[0],
        "thread_ticket_id": thread.ticket_id, "ticket_id": thread.ticket_id},
        tracer=PostgresAgentTracer(engine))
    action = state.get("action")
    _ASK.set(state.get("ask"))
    if not action:
        return state["output"], thread.ticket_id
    if action["type"] == "link_ticket":
        return state["output"], action["ticket_id"]
    if action["type"] == "call_person":
        _ask_for_a_person(claims, thread, history[-1]["text"])
        return state["output"], thread.ticket_id
    payload = {"customer_id": claims.customer_id, "asset_id": action["asset_id"], "summary": action["summary"]}
    try:
        ticket = execute_write(
            "create_ticket", payload, actor=RlsContext.system(),
            idempotency_key=f"intake:{thread.thread_id}:{action['asset_id']}",
            operation=lambda: tk.create_ticket(engine, **payload, priority=action["priority"],
                                               description=action.get("description"), fault_id=action.get("fault_id"),
                                               raised_by=claims.sub))
    except tk.OpenLimit as limit:  # the open-ticket limits (settings tickets.max_open_per_*)
        return str(limit), limit.ticket_id or thread.ticket_id
    enqueue(engine, "triage_ticket", {"ticket_id": ticket["ticket_id"]})
    note = f"{state['output']}\n\n" if state["output"] else ""  # the safety note, when there is one
    return (f"{note}Done. Your ticket is {ticket['ticket_id']} (priority {ticket['priority']}). "
            f"We will tell you when an engineer accepts it.\n\n{PHOTO_REQUEST}"), ticket["ticket_id"]


def _explain(engine: Engine, claims: Claims, thread, history: list[dict], assets: list[dict]) -> str | None:
    """A plain-words answer to a question, from this customer's own equipment and tickets and the public manuals only.
    None when there is no answer (no model, budget used up) or the model says it is a fault report: the chat goes on."""
    if providers.is_fake("llm", providers.selected()["llm"]):
        return None  # a stand-in model cannot explain anything: the manual is quoted instead
    ctx = RlsContext.from_claims(claims)
    try:
        try:
            found = search(engine, ctx, history[-1]["text"], providers.get_adapter("embedder"), top_k=4)
        except Exception:
            log.warning("manual search failed", exc_info=True)
            found = []
        state = run_graph(registry.get_graph("assist"), "assist", {
            "messages": [{"role": m["role"], "text": m["text"]} for m in history], "assets": assets,
            "tickets": tk.list_tickets(engine, ctx, None, None, 50, 0)[0],
            "passages": [{"title": c.title, "text": c.text} for c in found], "ticket_id": thread.ticket_id},
            tracer=PostgresAgentTracer(engine))
    except Exception:
        log.warning("assistant answer failed", exc_info=True)
        return None
    reply = (state.get("output") or "").strip()
    return redact_contact(reply) if reply and reply != RAISE else None


def _ask_for_a_person(claims: Claims, thread, said: str) -> None:
    """The customer wants a person: tell the leads. A failed notice never stops the chat."""
    about = f" about ticket {thread.ticket_id}" if thread.ticket_id else ""
    try:
        notifications.get_service().notify_role(
            "lead", "escalation", f"A customer asked to speak to a person{about} (chat {thread.thread_id}): {said[:120]}",
            {"thread_id": thread.thread_id, **({"ticket_id": thread.ticket_id} if thread.ticket_id else {})})
    except Exception:
        log.exception("could not tell the leads that a customer wants a person")


def list_threads(engine: Engine, claims: Claims, limit: int, offset: int) -> tuple[list[dict], bool]:
    """The customer's earlier conversations, newest first. Only returned when the customer asks for their history."""
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        rows = conn.execute(text(
            "SELECT h.thread_id, h.ticket_id, h.created_at, count(m.message_id) AS messages, "
            "(SELECT x.text FROM app.chat_messages x WHERE x.thread_id = h.thread_id AND x.role = 'user' "
            " ORDER BY x.created_at, x.message_id LIMIT 1) AS first_message "
            "FROM app.chat_threads h LEFT JOIN app.chat_messages m ON m.thread_id = h.thread_id "
            "WHERE h.user_id = :u GROUP BY h.thread_id HAVING count(m.message_id) > 0 "
            "ORDER BY max(m.created_at) DESC LIMIT :n OFFSET :o"), {"u": claims.sub, "n": limit + 1, "o": offset}).all()
    return [{"thread_id": r.thread_id, "ticket_id": r.ticket_id, "created_at": r.created_at.isoformat(),
             "messages": r.messages, "first_message": (r.first_message or "")[:120]} for r in rows[:limit]], len(rows) > limit


def latest_open_thread(engine: Engine, claims: Claims) -> str | None:
    """The customer's last conversation that did not yet become a ticket, within a week (task 302)."""
    with rls_transaction(engine, RlsContext.from_claims(claims)) as conn:
        return conn.execute(text(
            "SELECT h.thread_id FROM app.chat_threads h JOIN app.chat_messages m ON m.thread_id = h.thread_id "
            "WHERE h.user_id = :u AND h.ticket_id IS NULL AND m.created_at >= now() - interval '7 days' "
            "ORDER BY m.created_at DESC LIMIT 1"), {"u": claims.sub}).scalar()
