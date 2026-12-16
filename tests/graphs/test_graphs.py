"""One run per graph with the Fake LLM, in memory."""
import pytest

from app.modules.agents import registry
from app.modules.agents.checkpointer import memory_checkpointer
from app.providers.llm.fake import FakeLLM

SHELLS = sorted(set(registry.GRAPHS) - {"intake", "triage"})  # real graphs have their own tests (test_intake.py)


@pytest.mark.parametrize("name", SHELLS)
def test_each_graph_runs_once_with_the_fake_llm(name):
    llm = FakeLLM()
    graph = registry.get_graph(name, llm=llm, checkpointer=memory_checkpointer())
    result = graph.invoke({"ticket_id": "t-1", "input": "chiller not cooling"},
                          config={"configurable": {"thread_id": f"test-{name}"}})
    assert result["output"].startswith("FAKE-LLM")
    assert len(result["path"]) == len(llm.calls) >= 1


def test_checkpointer_remembers_the_run():
    graph = registry.get_graph("finish_settle", llm=FakeLLM(), checkpointer=memory_checkpointer())
    config = {"configurable": {"thread_id": "remember"}}
    graph.invoke({"input": "x"}, config=config)
    assert graph.get_state(config).values["path"] == ["draft_log", "settle"]


def test_unknown_graph():
    with pytest.raises(registry.UnknownGraphError):
        registry.get_graph("nope", llm=FakeLLM())


def test_default_llm_comes_from_the_port_registry():
    graph = registry.get_graph("copilot")
    assert graph.invoke({"input": "hi"})["output"].startswith("FAKE-LLM")
