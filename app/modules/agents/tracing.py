"""Run tracer, step tracer and token cost meter for every graph (task 171).

How to use it in any graph (shell or real):
    llm = metered(llm)                          # counts tokens for the node that calls the model
    graph.add_node(name, traced(name, fn))      # one app.agent_steps row per node run
    run_graph(graph, "triage", payload, tracer=..., config={"configurable": {"thread_id": ...}})

- run_graph() writes ONE app.agent_runs row per invoke and closes it: completed, waiting (stopped at
  an interrupt, resumes later as a new run on the same thread), or failed.
- traced() records tokens_in, tokens_out, latency_ms, status, model, cost and error_type for each node
  run, whatever the node does (no model call, one call, several calls).
- TokenCostMeter turns tokens into money from config keys agents.cost_per_1k_input_tokens and
  agents.cost_per_1k_output_tokens. Until those keys exist (contract PR to C5) cost stays empty.
- Outside run_graph() the graph runs as before and writes nothing.

Why context variables: every graph keeps build(llm, checkpointer) (drill F), the run id is never saved
in graph state (so a new message on the same thread gets a new run), and parallel nodes get their own
token counter. Latency and the rest go in agent_steps.detail (migration 0001 has no column for them).
"""
from __future__ import annotations

import time
from contextvars import ContextVar
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Protocol
from uuid import uuid4

from langgraph.errors import GraphInterrupt
from sqlalchemy import Engine, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from app.core.deps import get_config_service
from app.core.llm_limits import output_cap
from app.modules.agents import budget
from app.providers.llm.interface import LLMResult

PRICE_KEYS = ("agents.cost_per_1k_input_tokens", "agents.cost_per_1k_output_tokens")


# ---------------- where traces go ----------------
class AgentTracer(Protocol):
    def start_run(self, run_id: str, graph: str, ticket_id: str | None, prompt_version: str | None) -> None: ...

    def record_step(self, run_id: str, node: str, tokens_in: int, tokens_out: int, latency_ms: float,
                    status: str, model: str | None, cost: Decimal | None, error_type: str | None = None,
                    notes: dict | None = None) -> None: ...

    def finish_run(self, run_id: str, status: str) -> None: ...


def _detail(tokens_in, tokens_out, latency_ms, status, model, cost, error_type, notes=None) -> dict[str, Any]:
    detail: dict[str, Any] = {"tokens_in": tokens_in, "tokens_out": tokens_out, "latency_ms": round(latency_ms, 1),
                              "status": status, "model": model, "cost": str(cost) if cost is not None else None}
    if error_type is not None:
        detail["error_type"] = error_type
    if notes:
        detail["notes"] = notes
    return detail


class PostgresAgentTracer:
    """Writes app.agent_runs and app.agent_steps. Each write is its own short transaction,
    so a step row stays saved even when a later node fails."""

    def __init__(self, engine: Engine):
        self.engine = engine

    def start_run(self, run_id, graph, ticket_id, prompt_version):
        with self.engine.begin() as conn:
            conn.execute(text("INSERT INTO app.agent_runs (run_id, ticket_id, graph, status, prompt_version) "
                              "VALUES (:run_id, :ticket_id, :graph, 'running', :prompt_version)"),
                         {"run_id": run_id, "ticket_id": ticket_id, "graph": graph, "prompt_version": prompt_version})

    def record_step(self, run_id, node, tokens_in, tokens_out, latency_ms, status, model, cost, error_type=None,
                    notes=None):
        stmt = text("INSERT INTO app.agent_steps (step_id, run_id, node, tokens, detail) "
                    "VALUES (:step_id, :run_id, :node, :tokens, :detail)").bindparams(bindparam("detail", type_=JSONB))
        with self.engine.begin() as conn:
            conn.execute(stmt, {"step_id": str(uuid4()), "run_id": run_id, "node": node,
                                "tokens": tokens_in + tokens_out,
                                "detail": _detail(tokens_in, tokens_out, latency_ms, status, model, cost, error_type,
                                                  notes)})
            if cost is not None:
                conn.execute(text("UPDATE app.agent_runs SET cost = COALESCE(cost, 0) + :cost WHERE run_id = :run_id"),
                             {"run_id": run_id, "cost": cost})

    def finish_run(self, run_id, status):
        with self.engine.begin() as conn:
            conn.execute(text("UPDATE app.agent_runs SET status = :status, finished_at = now() WHERE run_id = :run_id"),
                         {"run_id": run_id, "status": status})


class MemoryAgentTracer:
    """Keeps rows in memory. For tests and for runs with no database."""

    def __init__(self):
        self.runs: dict[str, dict[str, Any]] = {}
        self.steps: list[dict[str, Any]] = []

    def start_run(self, run_id, graph, ticket_id, prompt_version):
        self.runs[run_id] = {"graph": graph, "ticket_id": ticket_id, "prompt_version": prompt_version,
                             "status": "running", "cost": None}

    def record_step(self, run_id, node, tokens_in, tokens_out, latency_ms, status, model, cost, error_type=None,
                    notes=None):
        self.steps.append({"run_id": run_id, "node": node, "tokens": tokens_in + tokens_out,
                           **_detail(tokens_in, tokens_out, latency_ms, status, model, cost, error_type, notes),
                           "cost": cost})  # a Decimal here, so tests can add it up
        if cost is not None:
            self.runs[run_id]["cost"] = (self.runs[run_id]["cost"] or Decimal(0)) + cost

    def finish_run(self, run_id, status):
        self.runs[run_id]["status"] = status


def default_tracer() -> AgentTracer:
    """Postgres when DATABASE_URL is set, memory otherwise (dev without a database, tests)."""
    from app.core.deps import get_engine

    engine = get_engine()
    return PostgresAgentTracer(engine) if engine is not None else MemoryAgentTracer()


# ---------------- tokens to money ----------------
class TokenCostMeter:
    """Prices come from config (no number in code). Missing key or no value: cost is None."""

    def __init__(self, config: Any):
        self.config = config

    def cost(self, tokens_in: int, tokens_out: int) -> Decimal | None:
        try:
            input_rate, output_rate = (self.config.get(key) for key in PRICE_KEYS)
        except LookupError:  # keys not in config/registry.yaml yet (C5 contract PR)
            return None
        if input_rate is None or output_rate is None:
            return None
        return (Decimal(tokens_in) * Decimal(str(input_rate)) + Decimal(tokens_out) * Decimal(str(output_rate))) / 1000


# ---------------- the running run, and the running node's counter ----------------
@dataclass
class _Run:
    tracer: AgentTracer
    run_id: str
    meter: TokenCostMeter | None
    ticket_id: str | None = None
    graph: str | None = None


@dataclass
class _NodeUsage:
    tokens_in: int = 0
    tokens_out: int = 0
    model: str | None = None
    notes: dict = field(default_factory=dict)


_run: ContextVar[_Run | None] = ContextVar("agent_run", default=None)
_usage: ContextVar[_NodeUsage | None] = ContextVar("agent_node_usage", default=None)


class MeteredLLM:
    """Same shape as the LLM port (C8). Adds each call's tokens and model to the running node."""

    def __init__(self, llm):
        self.llm = llm

    def complete(self, messages: list[dict], *, model: str | None = None) -> LLMResult:
        run = _run.get()
        if run is not None and (which := budget.over_limit(run.ticket_id, run.graph)):
            budget.tell_leads(which)
            mini = get_config_service().get("agents.mini_model")
            if not mini or model == mini:
                return LLMResult(text="", tokens_in=0, tokens_out=0)  # the agents' rules answer instead
            model = mini
        cap = (get_config_service().get("agents.max_output_tokens") or {}).get(run.graph) if run else None
        held = output_cap.set(int(cap) if cap else None)
        try:
            result = self.llm.complete(messages, model=model)
        finally:
            output_cap.reset(held)
        usage = _usage.get()
        if usage is not None:
            usage.tokens_in += result.tokens_in
            usage.tokens_out += result.tokens_out
            usage.model = model or getattr(self.llm, "deployment", None)
        return result


def note(**facts) -> None:
    """Adds facts to the running node's trace row (for example what the answer verifier decided). No-op outside a run."""
    usage = _usage.get()
    if usage is not None:
        usage.notes.update(facts)


def metered(llm):
    return llm if isinstance(llm, MeteredLLM) else MeteredLLM(llm)


def traced(node_name: str, fn):
    """Wrap a node so each run of it writes one step row. No tracing outside run_graph()."""

    def node(state):
        run = _run.get()
        if run is None:
            return fn(state)
        usage = _NodeUsage()
        token = _usage.set(usage)
        started = time.perf_counter()
        status, error_type = "completed", None
        try:
            return fn(state)
        except GraphInterrupt:
            status = "interrupted"  # waiting for a human; LangGraph runs the node again on resume
            raise
        except Exception as exc:
            status, error_type = "failed", type(exc).__name__
            raise
        finally:
            _usage.reset(token)
            used = usage.tokens_in or usage.tokens_out
            cost = run.meter.cost(usage.tokens_in, usage.tokens_out) if run.meter and used else None
            extra = {"notes": usage.notes} if usage.notes else {}
            run.tracer.record_step(run.run_id, node_name, usage.tokens_in, usage.tokens_out,
                                   (time.perf_counter() - started) * 1000, status, usage.model, cost, error_type,
                                   **extra)

    node.__name__ = node_name
    return node


def run_graph(graph, graph_name: str, payload: Any, *, tracer: AgentTracer | None = None,
              config: dict | None = None, config_service: Any = None, prompt_version: str | None = None,
              ticket_id: str | None = None) -> dict:
    """Invoke a compiled graph as one traced run.

    payload: the input state, or Command(resume=...) to answer an interrupt.
    config: the LangGraph config (thread_id). config_service: where token prices come from.
    prompt_version: saved on the run; the prompt store (task 692) will pass it.
    """
    tracer = tracer or default_tracer()
    if config_service is None:
        from app.core.deps import get_config_service

        config_service = get_config_service()
    if ticket_id is None and isinstance(payload, dict):
        ticket_id = payload.get("ticket_id")
    run_id = str(uuid4())
    tracer.start_run(run_id, graph_name, ticket_id, prompt_version)
    token = _run.set(_Run(tracer, run_id, TokenCostMeter(config_service), ticket_id, graph_name))
    try:
        result = graph.invoke(payload, config=config)
    except Exception:
        tracer.finish_run(run_id, "failed")
        raise
    finally:
        _run.reset(token)
    waiting = bool(config and graph.checkpointer and graph.get_state(config).next)
    tracer.finish_run(run_id, "waiting" if waiting else "completed")
    return result