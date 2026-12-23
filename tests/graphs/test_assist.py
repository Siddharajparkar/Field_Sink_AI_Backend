"""The Assist graph with the Fake model: what the model is given, and what it may hand back."""
from app.modules.agents import registry
from app.modules.agents.graphs.assist.graph import RAISE, context_text
from app.providers.llm.fake import FakeLLM

ASSETS = [{"asset_id": "a1", "serial_no": "SN-1", "model_name": "Chiller X", "address": "Pune plant"}]
TICKETS = [{"ticket_id": "t-1", "status": "offered", "summary": "Unit not cooling"}]
PASSAGES = [{"title": "Chiller manual", "text": "The condenser fan moves air over the coil."}]


def ask(llm, *words, passages=PASSAGES):
    graph = registry.get_graph("assist", llm=llm)
    return graph.invoke({"messages": [{"role": "user", "text": w} for w in words], "assets": ASSETS,
                         "tickets": TICKETS, "passages": passages})


def test_the_model_gets_only_the_customers_data_the_manuals_and_the_conversation():
    llm = FakeLLM(["A condenser fan blows air over the coil."])
    done = ask(llm, "Explain what a condenser fan does in simple words")
    system, user = llm.calls[0][0]["content"], llm.calls[0][1]
    assert "SN-1" in system and "t-1" in system and "condenser fan moves air" in system
    assert user == {"role": "user", "content": "Explain what a condenser fan does in simple words"}
    assert done["output"] == "A condenser fan blows air over the coil." and done["action"] is None


def test_the_rules_for_privacy_are_in_the_prompt():
    system = FakeLLM(["x"])
    ask(system, "hello?")
    prompt = system.calls[0][0]["content"]
    assert "another customer" in prompt and "internal costs" in prompt and "RAISE_TICKET" in prompt


def test_a_fault_report_is_handed_back_to_the_ticket_flow():
    done = ask(FakeLLM([RAISE]), "why is my chiller not cooling?")
    assert done["action"] == {"type": "raise_ticket"} and done["output"] == ""


def test_no_data_is_said_so_in_the_context():
    text = context_text([], [], [])
    assert "none registered" in text and "none found" in text
