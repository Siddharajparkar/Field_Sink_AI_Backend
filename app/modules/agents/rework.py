"""A reopened ticket (job rework_ticket): write the brief of what happened before, then triage the ticket again.

The customer said "not fixed". The ticket is `triaged` and has a rework row. Here the Rework graph turns what the
earlier visits left behind into a brief for the next engineer; the Triage graph then runs again with that brief, so the
diagnosis, parts, hours and estimate are made again for this round; the new work order is offered by the assignment
model (which may choose the same engineer or another one, and says why). Safe to run again: a reopening that already
has its work order is left alone.
"""
import json
import logging

from sqlalchemy import Engine, text

from app.core import policy
from app.core.config_service import ConfigService
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents import registry, triage
from app.modules.agents.tracing import PostgresAgentTracer, run_graph
from app.modules.tickets import rework as rounds
from app.modules.tickets import service as tk
from app.providers import registry as providers

log = logging.getLogger(__name__)


def _facts(engine: Engine, ticket_id: str, rework_id: str, known_parts: list[str]) -> tuple[dict, dict] | None:
    """(facts for the model, the rework row) or None when there is nothing to do."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text("SELECT * FROM app.rework_rounds WHERE rework_id = :r AND ticket_id = :t"),
                           {"r": rework_id, "t": ticket_id}).first()
        if row is None or row.to_wo_id:
            return None
        context = rounds.context_of(conn, row)
        ticket = conn.execute(text(
            "SELECT t.summary, t.description, m.name AS machine, f.code, f.title FROM svc.tickets t "
            "LEFT JOIN svc.assets a USING (asset_id) LEFT JOIN svc.product_models m USING (model_id) "
            "LEFT JOIN svc.fault_codes f ON f.fault_id = t.fault_id WHERE t.ticket_id = :t"), {"t": ticket_id}).first()
    visits = [*context["earlier_rounds"], {**context["previous"], "customer_said": context["customer_said"]}]
    earlier = [{k: v for k, v in visit.items() if k not in ("engineer_id", "wo_id") and v not in (None, "", [])}
               for visit in visits if visit]
    reported = {"summary": ticket.summary, "description": ticket.description, "machine": ticket.machine,
                "fault": f"{ticket.code} {ticket.title}" if ticket.code else None}
    return {"earlier": earlier, "reported": reported, "known_parts": known_parts}, dict(row._mapping)


def run(engine: Engine, config: ConfigService, ticket_id: str, rework_id: str, notify: tk.Notify | None = None) -> str:
    """Returns what happened: skipped, offered, awaiting_approval or needs_review."""
    context = tk.triage_context(engine, ticket_id)
    if context["ticket"]["status"] != "triaged":
        return "skipped"
    known = sorted({p["part_no"] for fault in context["faults"] for p in fault.get("parts", [])})
    found = _facts(engine, ticket_id, rework_id, known)
    if found is None:
        return "skipped"
    facts, row = found
    said = row["customer_text"] or ""
    if said and not providers.get_adapter("guard").check(said, direction="input").allowed:
        tk.send_to_lead(engine, ticket_id, "what the customer wrote was stopped by the content safety check", notify)
        return "needs_review"
    if said and (rule := policy.matched(said)):  # safety and legal matters are decided by a person
        tk.send_to_lead(engine, ticket_id, f"{rule[0].capitalize()}: the customer wrote '{rule[1]}'", notify)
        return "needs_review"
    graph = registry.get_graph("rework", model=config.get("agents.rework_model") or None)
    state = run_graph(graph, "rework", {"facts": facts, "max_retries": int(config.get("estimate.max_retries") or 0),
                                        "ticket_id": ticket_id}, tracer=PostgresAgentTracer(engine), config_service=config)
    brief = state["brief"]
    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text("UPDATE app.rework_rounds SET brief = CAST(:b AS jsonb) WHERE rework_id = :r"),
                     {"b": json.dumps(brief), "r": rework_id})
    tk.add_event(engine, ticket_id, "rework.brief", {"rework_id": rework_id, "round": row["round"], "brief": brief,
                                                    "source": state.get("source")})
    words = [said, brief["what_was_done"], brief["still_wrong"], *brief["suspected_causes"], brief["advice"]]
    again = {"rework_id": rework_id, "round": row["round"], "from_wo_id": row["from_wo_id"], "brief": brief,
             "said": [w for w in words if w]}
    return triage.run(engine, config, ticket_id, notify, again=again)
