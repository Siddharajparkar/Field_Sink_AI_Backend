"""The graph registry, and the Finish-and-Settle graph. Intake, triage and copilot have their own tests."""
import pytest

from app.modules.agents import registry
from app.modules.agents.checkpointer import memory_checkpointer
from app.providers.llm.fake import FakeLLM

CATALOGUE = [{"part_id": "p-1", "part_no": "HV-100", "name": "High voltage cable, 3 m"},
             {"part_id": "p-2", "part_no": "FAN-7", "name": "Cooling fan assembly"}]
CAUSES = [{"root_cause_id": "rc-1", "description": "Damaged high voltage cable insulation"},
          {"root_cause_id": "rc-2", "description": "Blocked cooling fan"}]


def test_notes_become_a_log_with_only_what_they_say():
    llm = FakeLLM()
    state = registry.get_graph("finish_settle", llm=llm).invoke({
        "notes": "Damaged insulation, replaced 2 x high voltage cable. 1.5 hours.",
        "catalogue": CATALOGUE, "causes": CAUSES})
    draft = state["draft"]
    assert [(p["part_id"], p["qty"]) for p in draft["parts_used"]] == [("p-1", 2)]
    assert draft["hours"] == 1.5 and draft["root_cause_id"] == "rc-1"
    assert draft["summary"].startswith("Damaged insulation")
    assert llm.calls == []  # without a real model the notes are kept as written


def test_a_confirmed_log_becomes_the_plan_and_unknown_parts_are_reported():
    state = registry.get_graph("finish_settle", llm=FakeLLM()).invoke({
        "log": {"summary": "Fan cleared", "hours": 1,
                "parts_used": [{"part_id": "FAN-7", "qty": 1}, {"part_id": "tape", "qty": 1}]},
        "catalogue": CATALOGUE})
    assert state["plan"]["parts"] == {"p-2": 1}
    assert state["plan"]["unmatched"] == ["tape"] and state["plan"]["fix"] == "Fan cleared"


def test_checkpointer_remembers_the_run():
    graph = registry.get_graph("finish_settle", llm=FakeLLM(), checkpointer=memory_checkpointer())
    config = {"configurable": {"thread_id": "remember"}}
    graph.invoke({"notes": "x"}, config=config)
    assert graph.get_state(config).values["path"] == ["draft_log", "settle"]


def test_unknown_graph():
    with pytest.raises(registry.UnknownGraphError):
        registry.get_graph("nope", llm=FakeLLM())


def test_default_llm_comes_from_the_port_registry():
    assert registry.get_graph("finish_settle").invoke({"notes": "hi"})["path"] == ["draft_log", "settle"]
