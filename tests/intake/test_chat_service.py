"""Tasks 302 and 303 unit tests: the chat service, the review rule and the customer reads, all in memory."""
from contextlib import contextmanager

import pytest

from app.db.rls import RlsContext
from app.modules.agents.checkpointer import memory_checkpointer
from app.modules.agents.tracing import MemoryAgentTracer
from app.modules.customer import chat_service
from app.modules.customer.chat_repository import MemoryChatRepository
from app.modules.customer.chat_service import ChatService
from app.modules.customer.repository import FixtureReader
from app.modules.customer.service import CustomerService, closed_states, may_review
from app.providers import registry
from app.providers.guard.fake import FakeGuard
from app.providers.llm.fake import FakeLLM
from tests.support import make_config

ME = RlsContext(role="customer", user_id="u-customer", customer_id="c-1")
OTHER = RlsContext(role="customer", user_id="u-customer-2", customer_id="c-2")


@pytest.fixture
def chat():
    registry.reset_instances()
    saver = memory_checkpointer()

    @contextmanager
    def saved():
        yield saver

    return ChatService(MemoryChatRepository(), CustomerService(FixtureReader()), FakeLLM(), FakeGuard(),
                       make_config()[0], saved, tracer=MemoryAgentTracer())


def last(chat, thread_id, ctx=ME):
    return chat.thread(ctx, thread_id)["messages"][-1]["text"]


def test_messages_are_saved_in_order_with_an_english_copy(chat):
    thread_id = chat.create_thread(ME)["thread_id"]
    sent = chat.post(ME, thread_id, "hello")
    messages = chat.thread(ME, thread_id)["messages"]
    assert [m["role"] for m in messages] == ["assistant", "user", "assistant"]
    assert messages[1] == sent and sent["text_en"] == "hello"
    assert [m["created_at"] for m in messages] == sorted({m["created_at"] for m in messages})


def test_another_customers_thread_does_not_exist(chat):
    thread_id = chat.create_thread(ME)["thread_id"]
    assert chat.thread(OTHER, thread_id) is None
    assert chat.post(OTHER, thread_id, "hello") is None and chat.latest_answers(OTHER, thread_id) is None
    assert len(chat.thread(ME, thread_id)["messages"]) == 1


def test_a_blocked_message_never_reaches_the_graph_and_the_question_stays_open(chat):
    thread_id = chat.create_thread(ME)["thread_id"]
    chat.post(ME, thread_id, "I want to report a problem")
    calls = len(chat.llm.calls)
    chat.post(ME, thread_id, "[[block]] 1")
    assert last(chat, thread_id) == chat_service.BLOCKED and len(chat.llm.calls) == calls
    chat.post(ME, thread_id, "1")
    assert "What is wrong" in last(chat, thread_id)


def test_the_customer_gets_an_answer_when_the_run_fails(chat, monkeypatch):
    def down(*args, **kwargs):
        raise ConnectionError("secret detail")

    thread_id = chat.create_thread(ME)["thread_id"]
    monkeypatch.setattr(chat_service, "run_graph", down)
    chat.post(ME, thread_id, "hello")
    assert last(chat, thread_id) == chat_service.FAILED


def test_resume_without_any_thread(chat):
    out = chat.resume(ME)
    assert "thread" not in out and out["waiting_for_answer"] is False
    assert out["open_ticket_count"] == len(out["open_tickets"]) == 1 and "t-1" in out["summary"]


def test_resume_gives_the_thread_used_last_and_the_open_question(chat):
    first = chat.create_thread(ME)["thread_id"]
    second = chat.create_thread(ME)["thread_id"]
    chat.create_thread(OTHER)
    assert chat.resume(ME)["thread"]["thread_id"] == second
    chat.post(ME, first, "I want to report a problem")  # older thread, newer message
    out = chat.resume(ME)
    assert out["thread"]["thread_id"] == first and out["waiting_for_answer"] is True
    assert "Which machine" in out["thread"]["messages"][-1]["text"]
    chat.post(ME, first, "cancel")
    assert chat.resume(ME)["waiting_for_answer"] is False


def test_a_created_ticket_is_linked_to_the_thread_and_in_the_summary(chat):
    thread_id = chat.create_thread(ME)["thread_id"]
    for text in ("The AquaChill X100 is leaking water, error E02", "no", "yes"):
        chat.post(ME, thread_id, text)
    ticket_id = chat.thread(ME, thread_id)["ticket_id"]
    out = chat.resume(ME)
    assert ticket_id in [t["ticket_id"] for t in out["open_tickets"]] and ticket_id in out["summary"]
    assert "created_by_user_id" not in out["open_tickets"][0]  # internal, never in an API answer


# ---------------- customer reads (303) ----------------
def test_reads_are_limited_to_the_callers_account():
    registry.reset_instances()
    service = CustomerService(FixtureReader())
    assert {a["asset_id"] for a in service.assets(ME)} == {"a-1", "a-4"}
    assert service.asset(ME, "a-2") is None and service.asset(OTHER, "a-2")["model_name"] == "PumpMaster P200"
    assert {c["customer_id"] for c in service.contacts(ME)} == {"c-1"}
    assert service.ticket(ME, "t-2") is None and service.ticket(ME, "t-1")["ticket_id"] == "t-1"
    nobody = RlsContext(role="customer", user_id="u-x")
    assert service.assets(nobody) == service.contacts(nobody) == service.tickets(nobody) == []


def test_closed_states_come_from_the_state_contract():
    assert closed_states() == {"closed", "cancelled"}


# ---------------- who may sign off (304) ----------------
@pytest.mark.parametrize("creator, user, customer, allowed", [
    ("u-1", "u-1", "c-1", True), ("u-1", "u-2", "c-1", False), (None, "u-2", "c-1", True),
    (None, "u-9", "c-2", False), ("u-1", "u-1", "c-2", False), (None, "u-1", None, False),
])
def test_only_the_person_who_raised_the_ticket_signs_off(creator, user, customer, allowed):
    assert may_review({"customer_id": "c-1", "created_by_user_id": creator}, user, customer) is allowed
