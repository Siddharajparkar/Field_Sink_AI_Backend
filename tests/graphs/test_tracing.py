"""Task 171: every node writes a step row with tokens and latency; every invoke writes one run row."""
import uuid
from itertools import pairwise
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from sqlalchemy import text

from app.db.session import make_engine
from app.modules.agents.checkpointer import memory_checkpointer
from app.modules.agents.nodes.shell import build_shell
from app.modules.agents.state import BaseState
from app.modules.agents.tracing import (
    MemoryAgentTracer,
    PostgresAgentTracer,
    TokenCostMeter,
    metered,
    run_graph,
    traced,
)
from app.providers.llm.fake import FakeLLM
from tests.support import make_config


def sample(llm=None, checkpointer=None):
    """Two nodes that each call the model once: what the tracer is measured on."""
    return build_shell("finish_settle", ["draft_log", "settle"], llm or FakeLLM(), checkpointer)


class Prices:
    """Stands in for the config service until the C5 price keys exist."""

    def __init__(self, input_rate, output_rate):
        self.values = {"agents.cost_per_1k_input_tokens": input_rate, "agents.cost_per_1k_output_tokens": output_rate}

    def get(self, key):
        return self.values[key]


def cfg(thread: str) -> dict:
    return {"configurable": {"thread_id": thread}}


def no_prices():
    return make_config()[0]  # the real registry: price keys not there yet, so cost stays empty


@pytest.mark.parametrize("name", ["sample"])  # the real graphs do not call a model in every node; they have their own tests
def test_each_graph_writes_one_run_and_one_step_per_node(name):
    tracer = MemoryAgentTracer()
    graph = sample(checkpointer=memory_checkpointer())
    result = run_graph(graph, "finish_settle", {"ticket_id": "t-1", "input": "chiller not cooling"}, tracer=tracer,
                       config=cfg(f"trace-{name}"), config_service=no_prices())
    ((run_id, run),) = tracer.runs.items()
    assert (run["graph"], run["ticket_id"], run["status"], run["cost"]) == ("finish_settle", "t-1", "completed", None)
    assert [s["node"] for s in tracer.steps] == result["path"]
    for step in tracer.steps:
        assert step["run_id"] == run_id and step["status"] == "completed"
        assert step["tokens_in"] > 0 and step["tokens_out"] > 0
        assert step["tokens"] == step["tokens_in"] + step["tokens_out"]
        assert step["latency_ms"] >= 0


def test_cost_comes_from_config_prices():
    tracer = MemoryAgentTracer()
    graph = sample()
    run_graph(graph, "finish_settle", {"input": "not cooling"}, tracer=tracer, config_service=Prices(2, 5))
    (run,) = tracer.runs.values()
    assert run["cost"] > 0 and run["cost"] == sum(s["cost"] for s in tracer.steps)


def test_meter_gives_no_cost_when_a_price_is_missing():
    assert TokenCostMeter(no_prices()).cost(100, 100) is None
    assert TokenCostMeter(Prices(None, 5)).cost(100, 100) is None


def test_each_message_on_the_same_thread_is_a_new_run():
    tracer = MemoryAgentTracer()
    graph = sample(checkpointer=memory_checkpointer())
    for text_in in ("first message", "second message"):
        run_graph(graph, "finish_settle", {"input": text_in}, tracer=tracer, config=cfg("chat-1"), config_service=no_prices())
    assert [r["status"] for r in tracer.runs.values()] == ["completed", "completed"]
    assert len(tracer.steps) == 4 and len({s["run_id"] for s in tracer.steps}) == 2


def test_graph_without_run_graph_still_works_and_writes_nothing():
    graph = sample()
    assert graph.invoke({"input": "x"})["path"] == ["draft_log", "settle"]


def test_failed_model_call_is_traced_and_run_marked_failed():
    class FailingLLM:
        def complete(self, messages, *, model=None):
            raise RuntimeError("provider unavailable")

    tracer = MemoryAgentTracer()
    graph = sample(FailingLLM())
    with pytest.raises(RuntimeError, match="provider unavailable"):
        run_graph(graph, "finish_settle", {"ticket_id": "t-1", "input": "x"}, tracer=tracer, config_service=no_prices())
    (run,) = tracer.runs.values()
    assert run["status"] == "failed"
    assert [(s["node"], s["status"], s["error_type"]) for s in tracer.steps] == [("draft_log", "failed", "RuntimeError")]


def _graph(nodes: dict, checkpointer=None, branch=None):
    """A small real graph (not the shell) built the way M3 and M5 build theirs."""
    g = StateGraph(BaseState)
    for name, fn in nodes.items():
        g.add_node(name, traced(name, fn))
    names = list(nodes)
    g.add_edge(START, names[0])
    if branch:
        g.add_conditional_edges(names[0], branch)
    else:
        for a, b in pairwise(names):
            g.add_edge(a, b)
    g.add_edge(names[-1], END)
    return g.compile(checkpointer=checkpointer)


def test_a_node_failing_outside_the_model_call_is_traced():
    def boom(state):
        raise ValueError("bad data")

    tracer = MemoryAgentTracer()
    graph = _graph({"ok": lambda s: {"path": ["ok"]}, "boom": boom})
    with pytest.raises(ValueError):
        run_graph(graph, "test", {"input": "x"}, tracer=tracer, config_service=no_prices())
    assert [(s["node"], s["status"]) for s in tracer.steps] == [("ok", "completed"), ("boom", "failed")]
    assert next(iter(tracer.runs.values()))["status"] == "failed"


def test_a_run_that_ends_on_an_early_branch_is_closed():
    tracer = MemoryAgentTracer()
    graph = _graph({"route": lambda s: {"path": ["route"]}, "never": lambda s: {"path": ["never"]}},
                   branch=lambda s: END)
    run_graph(graph, "test", {"input": "x"}, tracer=tracer, config_service=no_prices())
    assert next(iter(tracer.runs.values()))["status"] == "completed"
    assert [s["node"] for s in tracer.steps] == ["route"]


def test_an_interrupt_leaves_the_run_waiting_and_resume_opens_a_new_run():
    llm = metered(FakeLLM(replies=["which serial?", "thanks"]))

    def ask(state):
        llm.complete([{"role": "user", "content": "need serial"}])
        answer = interrupt("serial?")  # stops here; resumes with the customer's answer
        return {"output": answer}

    tracer = MemoryAgentTracer()
    graph = _graph({"ask": ask}, checkpointer=memory_checkpointer())
    run_graph(graph, "test", {"input": "broken"}, tracer=tracer, config=cfg("int-1"), config_service=no_prices())
    assert next(iter(tracer.runs.values()))["status"] == "waiting"
    assert tracer.steps[0]["status"] == "interrupted" and tracer.steps[0]["tokens"] > 0
    result = run_graph(graph, "test", Command(resume="SN-123"), tracer=tracer, config=cfg("int-1"),
                       config_service=no_prices())
    assert result["output"] == "SN-123"
    assert [r["status"] for r in tracer.runs.values()] == ["waiting", "completed"]


# ---- the same rows in the real tables (throwaway Postgres from tests/conftest.py) ----
@pytest.fixture
def engine(admin_url):
    from tests.integration.test_database import init_roles
    from tests.support import run_alembic

    name = f"test_trace_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'CREATE DATABASE "{name}"')
    url = urlunsplit(urlsplit(admin_url)._replace(path=f"/{name}"))  # keeps ?host=... (Linux socket) intact
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS app")
    init_roles(url)  # migration 0004 names the database logins
    assert run_alembic(url, "upgrade", "head").returncode == 0
    eng = make_engine(url)
    yield eng
    eng.dispose()
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def test_postgres_tracer_persists_runs_steps_tokens_latency_and_cost(engine):
    graph = sample(checkpointer=memory_checkpointer())
    run_graph(graph, "finish_settle", {"ticket_id": "t-trace", "input": "not cooling"}, tracer=PostgresAgentTracer(engine),
              config=cfg("sql-1"), config_service=Prices(2, 5), prompt_version="1")
    with engine.connect() as conn:
        run = conn.execute(text("SELECT run_id, graph, ticket_id, status, prompt_version, cost, finished_at "
                                "FROM app.agent_runs")).one()
        steps = conn.execute(text("SELECT node, tokens, detail FROM app.agent_steps WHERE run_id = :r "
                                  "ORDER BY created_at, node"), {"r": run.run_id}).all()
    assert (run.graph, run.ticket_id, run.status, run.prompt_version) == ("finish_settle", "t-trace", "completed", "1")
    assert run.cost > 0 and run.finished_at is not None
    assert sorted(s.node for s in steps) == ["draft_log", "settle"]
    for s in steps:
        assert s.tokens == s.detail["tokens_in"] + s.detail["tokens_out"] > 0
        assert s.detail["latency_ms"] >= 0 and s.detail["status"] == "completed"