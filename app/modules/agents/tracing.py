"""Persistence for graph run and node-step traces."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Protocol
from uuid import uuid4

from sqlalchemy import Engine, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB


class AgentTracer(Protocol):
    def start_run(self, run_id: str, graph: str, ticket_id: str | None, prompt_version: str) -> None: ...

    def record_step(
        self,
        run_id: str,
        node: str,
        tokens_in: int,
        tokens_out: int,
        latency_ms: float,
        status: str,
        model: str | None,
        cost: Decimal | None,
        error_type: str | None = None,
    ) -> None: ...

    def finish_run(self, run_id: str, status: str) -> None: ...


class TokenCostMeter:
    def __init__(self, config: Any):
        self.config = config

    def cost(self, tokens_in: int, tokens_out: int) -> Decimal | None:
        try:
            input_rate = self.config.get("agents.cost_per_1k_input_tokens")
            output_rate = self.config.get("agents.cost_per_1k_output_tokens")
        except LookupError:
            # These C5 keys are not present in the current registry yet. Missing prices
            # must suppress cost reporting, not fail an otherwise successful graph run.
            return None
        if input_rate is None or output_rate is None:
            return None
        return (
            Decimal(tokens_in) * Decimal(str(input_rate))
            + Decimal(tokens_out) * Decimal(str(output_rate))
        ) / Decimal(1000)


class PostgresAgentTracer:
    def __init__(self, engine: Engine):
        self.engine = engine

    def start_run(self, run_id: str, graph: str, ticket_id: str | None, prompt_version: str) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """INSERT INTO app.agent_runs (run_id, ticket_id, graph, status, prompt_version)
                       VALUES (:run_id, :ticket_id, :graph, 'running', :prompt_version)"""
                ),
                {
                    "run_id": run_id,
                    "ticket_id": ticket_id,
                    "graph": graph,
                    "prompt_version": prompt_version,
                },
            )

    def record_step(
        self,
        run_id: str,
        node: str,
        tokens_in: int,
        tokens_out: int,
        latency_ms: float,
        status: str,
        model: str | None,
        cost: Decimal | None,
        error_type: str | None = None,
    ) -> None:
        detail: dict[str, Any] = {
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "latency_ms": latency_ms,
            "status": status,
            "model": model,
            "cost": str(cost) if cost is not None else None,
        }
        if error_type is not None:
            detail["error_type"] = error_type
        stmt = text(
            """INSERT INTO app.agent_steps (step_id, run_id, node, tokens, detail)
               VALUES (:step_id, :run_id, :node, :tokens, :detail)"""
        ).bindparams(bindparam("detail", type_=JSONB))
        with self.engine.begin() as conn:
            conn.execute(
                stmt,
                {
                    "step_id": str(uuid4()),
                    "run_id": run_id,
                    "node": node,
                    "tokens": tokens_in + tokens_out,
                    "detail": detail,
                },
            )
            if cost is not None:
                conn.execute(
                    text(
                        """UPDATE app.agent_runs
                           SET cost = COALESCE(cost, 0) + :cost
                           WHERE run_id = :run_id"""
                    ),
                    {"run_id": run_id, "cost": cost},
                )

    def finish_run(self, run_id: str, status: str) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """UPDATE app.agent_runs
                       SET status = :status, finished_at = now()
                       WHERE run_id = :run_id"""
                ),
                {"run_id": run_id, "status": status},
            )


class MemoryAgentTracer:
    def __init__(self):
        self.runs: dict[str, dict[str, Any]] = {}
        self.steps: list[dict[str, Any]] = []

    def start_run(self, run_id: str, graph: str, ticket_id: str | None, prompt_version: str) -> None:
        self.runs[run_id] = {
            "graph": graph,
            "ticket_id": ticket_id,
            "prompt_version": prompt_version,
            "status": "running",
            "cost": None,
        }

    def record_step(
        self,
        run_id: str,
        node: str,
        tokens_in: int,
        tokens_out: int,
        latency_ms: float,
        status: str,
        model: str | None,
        cost: Decimal | None,
        error_type: str | None = None,
    ) -> None:
        self.steps.append(
            {
                "run_id": run_id,
                "node": node,
                "tokens": tokens_in + tokens_out,
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "latency_ms": latency_ms,
                "status": status,
                "model": model,
                "cost": cost,
                "error_type": error_type,
            }
        )
        if cost is not None:
            current = self.runs[run_id]["cost"] or Decimal(0)
            self.runs[run_id]["cost"] = current + cost

    def finish_run(self, run_id: str, status: str) -> None:
        self.runs[run_id]["status"] = status
