"""The customer's chat: saves the messages and runs the Intake graph (tasks 302, 311, 314).

One chat thread is one LangGraph thread. A message either answers the question the graph is waiting on (resume) or
starts a new run. The graph's progress is in the checkpointer, so a customer who logs in again, or a restarted
backend, continues at the same question.
"""
import logging
import threading
from collections.abc import Callable
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime, timedelta

from langgraph.types import Command

from app.db.rls import RlsContext
from app.modules.agents.checkpointer import memory_checkpointer, postgres_checkpointer
from app.modules.agents.graphs.intake import graph as intake
from app.modules.agents.graphs.intake.understand import PROMPT_VERSION
from app.modules.agents.tracing import default_tracer, run_graph
from app.modules.customer.chat_repository import MemoryChatRepository, PgChatRepository
from app.modules.customer.service import CustomerService, get_customer_service

log = logging.getLogger(__name__)

GREETING = "Hello! " + intake.HELP
BLOCKED = "I cannot use that message. Please describe the problem with your machine in other words."
FAILED = "Sorry, something went wrong on our side. Please send your last message again."

_locks = [threading.Lock() for _ in range(64)]  # two messages on one thread never run at the same time
_clock_lock = threading.Lock()
_last = datetime.min.replace(tzinfo=UTC)


def _now() -> datetime:
    """Always later than the call before, so messages keep their order even when the clock is coarse (Windows)."""
    global _last
    with _clock_lock:
        _last = max(datetime.now(UTC), _last + timedelta(microseconds=1))
        return _last


class ChatService:
    def __init__(self, repository, customers: CustomerService, llm, guard, config,
                 checkpointer: Callable[[], AbstractContextManager], tracer=None, tools=None):
        self.repository, self.customers, self.llm, self.guard = repository, customers, llm, guard
        self.config, self.checkpointer, self.tracer, self.tools = config, checkpointer, tracer, tools

    # ---- threads ----
    def create_thread(self, ctx: RlsContext) -> dict:
        thread = self.repository.create(ctx, _now())
        self.repository.add(ctx, thread["thread_id"], "assistant", GREETING, _now())
        return thread

    def thread(self, ctx: RlsContext, thread_id: str) -> dict | None:
        """The thread with its messages; None when it does not exist or is not the caller's."""
        found = self.repository.get(ctx, thread_id)
        return {**found, "messages": self.repository.messages(ctx, thread_id)} if found else None

    def resume(self, ctx: RlsContext) -> dict:
        """What the app shows right after login (task 302): the latest thread and the open tickets."""
        open_tickets = self.customers.open_tickets(ctx)
        latest = self.repository.latest(ctx)
        out = {"open_ticket_count": len(open_tickets), "open_tickets": open_tickets,
               "summary": intake.describe_open(open_tickets), "waiting_for_answer": False}
        if latest:
            out["thread"] = self.thread(ctx, latest["thread_id"])
            with self.checkpointer() as saver:
                out["waiting_for_answer"] = self._waiting(self._graph(ctx, saver), latest["thread_id"])
        return out

    # ---- messages ----
    def post(self, ctx: RlsContext, thread_id: str, text: str) -> dict | None:
        """Save the customer's message, let the graph answer, save the answer. Returns the customer's message."""
        if self.repository.get(ctx, thread_id) is None:
            return None
        with _locks[hash(thread_id) % len(_locks)]:
            message = self.repository.add(ctx, thread_id, "user", text, _now())
            try:
                answer = self._answer(ctx, thread_id, text)
            except Exception as exc:  # noqa: BLE001 - always answer; only the type is logged (personal data)
                log.error("intake run failed on %s: %s", thread_id, type(exc).__name__)
                answer = FAILED
            self.repository.add(ctx, thread_id, "assistant", answer, _now())
        return message

    def latest_answers(self, ctx: RlsContext, thread_id: str) -> list[dict] | None:
        """The assistant's messages since the customer's last one: what the stream sends."""
        if self.repository.get(ctx, thread_id) is None:
            return None
        out = []
        for message in self.repository.messages(ctx, thread_id):
            out = [] if message["role"] == "user" else [*out, message]
        return out

    # ---- the graph ----
    def _graph(self, ctx, saver):
        return intake.build(self.llm, saver, caller=ctx, customers=self.customers, tools=self.tools,
                            config=self.config)

    @staticmethod
    def _config(thread_id):
        return {"configurable": {"thread_id": thread_id}}

    def _waiting(self, graph, thread_id) -> bool:
        return bool(graph.get_state(self._config(thread_id)).interrupts)

    def _answer(self, ctx, thread_id, text) -> str:
        if not self.guard.check(text, direction="input").allowed:
            return BLOCKED  # the graph never sees it, and a question it is waiting on stays open
        with self.checkpointer() as saver:
            graph = self._graph(ctx, saver)
            payload = Command(resume=text) if self._waiting(graph, thread_id) else {"input": text}
            result = run_graph(graph, "intake", payload, tracer=self.tracer or default_tracer(),
                               config=self._config(thread_id), config_service=self.config,
                               prompt_version=PROMPT_VERSION)
        if waiting := result.get("__interrupt__"):
            return waiting[0].value["text"]
        if result.get("ticket_id"):
            self.repository.set_ticket(ctx, thread_id, result["ticket_id"])
        return result["output"]


# ---------- wiring: Postgres when DATABASE_URL is set, memory otherwise ----------
_memory_repository = MemoryChatRepository()
_memory_saver = memory_checkpointer()


@contextmanager
def _memory():
    yield _memory_saver


def get_chat_service() -> ChatService:
    """FastAPI dependency. Tests replace it with app.dependency_overrides."""
    from app.core.deps import get_config_service, get_engine
    from app.core.settings import get_settings
    from app.providers import registry

    engine = get_engine()
    url = get_settings().database_url
    return ChatService(PgChatRepository(engine) if engine else _memory_repository, get_customer_service(),
                       registry.get_adapter("llm"), registry.get_adapter("guard"), get_config_service(),
                       (lambda: postgres_checkpointer(url)) if engine else _memory)
