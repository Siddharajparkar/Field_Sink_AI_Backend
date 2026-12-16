"""Tasks 311 and 314 unit tests: the whole graph in memory, with a customer service and a ticket tool that we control."""
import json

import pytest
from langgraph.types import Command

from app.db.rls import RlsContext
from app.modules.agents import registry
from app.modules.agents.checkpointer import memory_checkpointer
from app.modules.agents.graphs.intake import graph as intake
from app.modules.agents.graphs.intake.tools import TicketTools, ToolNotAllowed
from app.modules.agents.tracing import MemoryAgentTracer, run_graph
from app.providers.llm.fake import FakeLLM
from tests.support import make_config

ME = RlsContext(role="customer", user_id="u-1", customer_id="c-1")
CHILLER = {"asset_id": "a-1", "serial_no": "SN-0001", "qr_code": None, "model_id": "m-1", "model_name": "Chiller X"}
PUMP = {"asset_id": "a-2", "serial_no": "SN-0002", "qr_code": None, "model_id": "m-2", "model_name": "Pump P"}
FAULTS = {"m-1": [{"fault_id": "f-1", "code": "E01", "title": "Low pressure", "severity": "Minor"},
                  {"fault_id": "f-2", "code": "E02", "title": "Compressor", "severity": "Critical"}],
          "m-2": [{"fault_id": "f-3", "code": "E01", "title": "Seal", "severity": "Major"}]}


class Customers:
    def __init__(self, assets=(CHILLER, PUMP), hours=None, tickets=()):
        self._assets, self.hours, self._tickets = list(assets), hours, list(tickets)

    def assets(self, ctx):
        return self._assets if ctx.customer_id == "c-1" else []

    def tickets(self, ctx):
        return self._tickets

    def open_tickets(self, ctx):
        return [t for t in self._tickets if t["status"] != "closed"]

    def fault_codes(self, model_id):
        return FAULTS[model_id]

    def response_hours(self, asset_id):
        return self.hours


class Tools:
    def __init__(self, failures=0):
        self.calls, self.failures = [], failures

    def create_ticket(self, **args):
        self.calls.append(args)
        if len(self.calls) <= self.failures:
            raise RuntimeError("gateway down")
        return {"ticket_id": "t-77", "status": "new"}


class Chat:
    """Sends messages the way the chat service does."""

    def __init__(self, llm=None, customers=None, tools=None, caller=ME):
        self.llm, self.tools = llm or FakeLLM(), tools or Tools()
        self.graph = intake.build(self.llm, memory_checkpointer(), caller=caller, customers=customers or Customers(),
                                  tools=self.tools, config=make_config()[0])
        self.config = {"configurable": {"thread_id": "th-1"}}

    def say(self, *texts):
        for text in texts:
            waiting = self.graph.get_state(self.config).interrupts
            result = self.graph.invoke(Command(resume=text) if waiting else {"input": text}, config=self.config)
        stop = result.get("__interrupt__")
        return stop[0].value["text"] if stop else result["output"]

    @property
    def slot(self):
        stops = self.graph.get_state(self.config).interrupts
        return stops[0].value["slot"] if stops else None

    @property
    def state(self):
        return self.graph.get_state(self.config).values


def test_every_mandatory_detail_is_asked_one_at_a_time():
    chat, slots = Chat(), []
    for text in ("I want to report a problem", "2", "it is rattling loudly", "no code", "no"):
        chat.say(text)
        slots.append(chat.slot)
    assert slots == ["asset", "description", "error_code", "safety_risk", "confirm"]
    assert chat.tools.calls == []  # nothing is created before the customer confirms
    assert "t-77" in chat.say("yes") and chat.slot is None
    (call,) = chat.tools.calls
    assert (call["asset_id"], call["priority"], call["fault_id"]) == ("a-2", "high", None)
    assert call["summary"] == "it is rattling loudly. Error code: none shown. Safety risk: no."
    assert call["idempotency_key"].startswith("intake-")


def test_what_the_first_message_already_says_is_not_asked_again():
    chat = Chat()
    text = chat.say("My Chiller X is leaking water, error E01")
    assert chat.slot == "safety_risk" and "hurt" in text
    summary = chat.say("no")
    assert "Chiller X, serial number SN-0001" in summary and "E01 (Low pressure)" in summary


def test_a_customer_with_one_machine_is_not_asked_which():
    chat = Chat(customers=Customers(assets=[CHILLER]))
    chat.say("it is leaking water everywhere")
    assert chat.slot == "error_code" and chat.state["asset"]["asset_id"] == "a-1"


def test_somebody_elses_serial_number_is_not_found_and_never_replaced_by_our_guess():
    chat = Chat(customers=Customers(assets=[CHILLER]))
    text = chat.say("SN-9999 is leaking water")
    assert chat.slot == "asset" and "could not find that machine on your account" in text
    chat.say("1")
    assert chat.state["asset"]["asset_id"] == "a-1"


def test_a_customer_without_machines_gets_a_clear_answer():
    chat = Chat(customers=Customers(assets=[]))
    assert chat.say("my machine is leaking water") == intake.NO_ASSETS and chat.slot is None


def test_an_unknown_code_is_checked_once_then_kept_as_written():
    chat = Chat()
    chat.say("Chiller X is leaking water, error code E55")
    assert chat.slot == "error_code"
    chat.say("E55")
    assert chat.slot == "safety_risk" and chat.state["error_code"] == "E55" and chat.state["fault_id"] is None
    assert "E55 (not in our list for this model)" in chat.say("no")


def test_an_unknown_code_can_be_corrected():
    chat = Chat()
    chat.say("Chiller X is leaking water, error code E55", "sorry, E02")
    assert chat.state["fault_id"] == "f-2"


def test_an_unclear_safety_answer_is_asked_again_and_not_sure_counts_as_yes():
    chat = Chat()
    chat.say("Chiller X is leaking water, error E01", "the belt")
    assert chat.slot == "safety_risk"
    assert intake.SAFETY_FIRST in chat.say("not sure")
    chat.say("yes")
    assert chat.tools.calls[0]["priority"] == "critical"


def test_a_hazard_in_the_description_answers_the_safety_question():
    chat = Chat()
    text = chat.say("Chiller X is smoking, error E01")
    assert chat.slot == "description" or chat.slot == "confirm"
    if chat.slot == "description":
        text = chat.say("smoke comes out of the top")
    assert chat.slot == "confirm" and "Safety risk: yes" in text


@pytest.mark.parametrize("code, hours, tail, wanted", [
    ("E01", None, "", "medium"), ("E02", None, "", "critical"), ("E01", 4, "", "high"), ("E01", 24, "", "medium"),
    ("E01", None, " and it is completely down", "high"),
])
def test_priority_follows_the_rules(code, hours, tail, wanted):
    chat = Chat(customers=Customers(hours=hours))
    chat.say(f"Chiller X is leaking water, error {code}{tail}", "no", "yes")
    assert chat.tools.calls[0]["priority"] == wanted


def test_the_model_can_suggest_a_fault_but_never_the_priority():
    llm = FakeLLM(['{"intent": "report_fault"}', '{"safety_risk": false, "priority": "P1"}',
                   '{"fault_id": "f-1", "priority": "P1", "severity": "Critical"}'])
    chat = Chat(llm=llm)
    chat.say("Chiller X is leaking water and shows no code", "no", "yes")
    assert chat.state["priority_level"] == "P3"  # f-1 is Minor in the catalogue, whatever else the model says
    assert chat.tools.calls[0]["fault_id"] is None  # a suggestion is not a confirmed fault


def test_the_models_reading_is_used_for_what_the_rules_do_not_see():
    seen = {"describes_problem": True, "error_code": None, "no_code_shown": False, "safety_risk": True,
            "full_outage": True}
    chat = Chat(llm=FakeLLM(['{"intent": "report_fault"}', json.dumps(seen)]))
    chat.say("Chiller X gave the operator a tingle and nobody uses it now")
    assert chat.slot == "error_code" and chat.state["safety_risk"] is True and chat.state["full_outage"] is True


# ---------------- corrections at the summary ----------------
@pytest.fixture
def at_summary():
    chat = Chat()
    chat.say("Chiller X is leaking water, error E01", "no")
    assert chat.slot == "confirm"
    return chat


def test_change_the_code(at_summary):
    assert "E02 (Compressor)" in at_summary.say("the code is E02")
    at_summary.say("yes")
    assert at_summary.tools.calls[0]["priority"] == "critical"


def test_change_the_safety_answer(at_summary):
    assert "Safety risk: yes" in at_summary.say("safety should be yes")
    assert "Safety risk: no" in at_summary.say("safety should be no")


def test_change_the_machine_and_the_code_is_read_again_for_the_new_model(at_summary):
    at_summary.say("it is the Pump P")
    assert at_summary.slot == "error_code" and at_summary.state["asset"]["asset_id"] == "a-2"
    assert "E01 (Seal)" in at_summary.say("E01")


def test_change_the_problem(at_summary):
    assert "- Problem: it drips from the front" in at_summary.say("the problem is it drips from the front")


def test_no_asks_what_to_change_and_extra_details_are_added(at_summary):
    at_summary.say("no")
    assert at_summary.slot == "change"
    assert "error E01. Only in the morning" in at_summary.say("Only in the morning")


def test_yes_with_a_correction_is_a_correction(at_summary):
    at_summary.say("yes but the code is E02")
    assert at_summary.slot == "confirm" and at_summary.tools.calls == []


@pytest.mark.parametrize("before", [("I want to report a problem",), ("Chiller X leaks water, error E01", "no")])
def test_cancel_at_any_question(before):
    chat = Chat()
    chat.say(*before)
    assert chat.say("cancel") == intake.CANCELLED and chat.tools.calls == [] and chat.slot is None


# ---------------- creating ----------------
def test_a_failed_creation_keeps_the_answers_and_retries_with_the_same_key():
    chat = Chat(tools=Tools(failures=1))
    chat.say("Chiller X is leaking water, error E01", "no")
    assert chat.say("yes") == intake.CREATE_FAILED and chat.slot == "confirm"
    assert "t-77" in chat.say("yes")
    first, second = chat.tools.calls
    assert first == second


def test_a_second_report_on_the_same_thread_starts_clean():
    chat = Chat()
    chat.say("Chiller X is leaking water, error E02", "yes", "yes")
    chat.say("I want to report another problem")
    assert chat.slot == "asset" and chat.state["description"] is None and chat.state["ticket_id"] is None
    chat.say("Pump P", "rattling loudly", "no code", "no", "yes")
    assert len({c["idempotency_key"] for c in chat.tools.calls}) == 2


def test_ticket_status_and_other_requests_create_nothing():
    tickets = [{"ticket_id": "t-1", "status": "in_progress", "summary": "Noise"},
               {"ticket_id": "t-2", "status": "closed", "summary": "Old"}]
    chat = Chat(customers=Customers(tickets=tickets))
    assert chat.say("status of my ticket") == "You have 1 open ticket:\n- t-1: in progress. Noise"
    assert chat.say("status of t-2") == "- t-2: closed. Old"
    assert chat.say("hello") == intake.HELP
    assert chat.tools.calls == []


# ---------------- tools, tracing, the shared build() shape ----------------
def test_intake_may_call_only_create_ticket():
    with pytest.raises(ToolNotAllowed):
        TicketTools(ME)._call("update_work_order_status", {"wo_id": "wo-1", "status": "closed"})


def test_the_ticket_tool_records_the_signed_in_person_as_the_creator():
    from app.providers import registry as providers

    providers.reset_instances()
    ticket = TicketTools(ME).create_ticket(asset_id="a-1", summary="x", priority="high", fault_id="f-01",
                                           idempotency_key="k")
    assert (ticket["created_by_user_id"], ticket["customer_id"], ticket["priority"], ticket["fault_id"]) == \
        ("u-1", "c-1", "high", "f-01")


def test_each_message_is_one_traced_run():
    tracer, service = MemoryAgentTracer(), make_config()[0]
    graph = intake.build(FakeLLM(), memory_checkpointer(), caller=ME, customers=Customers(), tools=Tools(),
                         config=service)
    config = {"configurable": {"thread_id": "traced"}}
    run_graph(graph, "intake", {"input": "I want to report a problem"}, tracer=tracer, config=config,
              config_service=service)
    run_graph(graph, "intake", Command(resume="cancel"), tracer=tracer, config=config, config_service=service)
    assert [r["status"] for r in tracer.runs.values()] == ["waiting", "completed"]
    assert [(s["node"], s["status"]) for s in tracer.steps] == [
        ("route_intent", "completed"), ("identify_asset", "completed"), ("ask_customer", "interrupted"),
        ("ask_customer", "completed"), ("cancelled", "completed")]
    assert tracer.steps[0]["tokens_in"] > 0


def test_the_registry_builds_it_and_without_a_caller_it_can_do_nothing():
    graph = registry.get_graph("intake", llm=FakeLLM(), checkpointer=memory_checkpointer())
    result = graph.invoke({"input": "the chiller is leaking water"}, config={"configurable": {"thread_id": "x"}})
    assert result["output"] == intake.NO_ASSETS and result["path"] == ["route_intent", "identify_asset"]
