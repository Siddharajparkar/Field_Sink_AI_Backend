"""Runs the Triage graph for one new ticket and does what it decided (job triage_ticket).

Under the approval limit: a work order through the Tool Gateway and an offer to the best engineer. At or over it:
a draft work order and an approval for the lead. When the agent cannot decide: the ticket goes to the lead.
Safe to run again: a ticket that already has a work order or has moved on is left alone.
"""
import logging

from sqlalchemy import Engine

from app.core import policy
from app.core.audit import AuditEntry
from app.core.config_service import ConfigService
from app.core.deps import get_audit_writer
from app.db.rls import RlsContext
from app.modules.agents import registry
from app.modules.agents.graphs.triage.graph import highest
from app.modules.agents.tracing import PostgresAgentTracer, run_graph
from app.modules.feedback import outcomes
from app.modules.images import analysis
from app.modules.retrieval.service import search
from app.modules.tickets import service as tk
from app.modules.tickets import service_level
from app.modules.tool_gateway.service import execute_write
from app.providers import registry as providers

log = logging.getLogger(__name__)


def hand_to_lead(engine: Engine, ticket_id: str, reason: str, notify: tk.Notify | None = None) -> bool:
    """A triage that broke must not leave the ticket unseen: the lead gets it with the reason. False when it could not."""
    try:
        status = tk.get_ticket(engine, RlsContext.system(), ticket_id)["status"]
        if status == "new":
            tk.triage(engine, ticket_id)
        if status in ("new", "triaged"):
            tk.send_to_lead(engine, ticket_id, reason, notify)
            return True
    except Exception:
        log.exception("could not hand ticket %s to the lead", ticket_id)
    return False


def run(engine: Engine, config: ConfigService, ticket_id: str, notify: tk.Notify | None = None,
        again: dict | None = None) -> str:
    """Returns what happened: skipped, offered, awaiting_approval or needs_review.

    `again` is a reopened ticket (rework): the round (rework_id, round, from_wo_id), the brief of what happened before
    and the customer's words. It is triaged once more with those facts and its new work order is the next round."""
    context = tk.triage_context(engine, ticket_id)
    ticket = context["ticket"]
    if ticket["status"] not in ("new", "triaged") or (context["has_work_order"] and again is None):
        return "skipped"
    if again is None:
        tk.tell_customer(engine, notify, ticket_id, "ticket_created",
                         f"We received your report (ticket {ticket_id}). We are finding the right engineer.")
    else:
        tk.tell_customer(engine, notify, ticket_id, "ticket_reopened",
                         f"We are sorry the problem is not solved (ticket {ticket_id}). We are arranging a new visit.")
    answers = [line.split(": ", 1)[-1] for line in (ticket.get("description") or "").splitlines()]  # not the labels
    seen = analysis.photo_words(analysis.findings(engine, ticket_id))  # what the photos show, read once after upload
    if seen:
        tk.add_event(engine, ticket_id, "triage.photo_used", {"photos": len(seen)})
    said = "\n".join([ticket["summary"], *answers, *context["photo_words"], *seen, *(again or {}).get("said", [])])  # codes read from photos count too
    if not providers.get_adapter("guard").check(said, direction="input").allowed:
        if ticket["status"] == "new":
            tk.triage(engine, ticket_id)
        tk.send_to_lead(engine, ticket_id, "the text of the ticket was stopped by the content safety check", notify)
        return "needs_review"
    if rule := policy.matched(said):  # safety and legal matters are decided by a person (626, 694)
        if ticket["status"] == "new":
            tk.triage(engine, ticket_id)
        tk.send_to_lead(engine, ticket_id, f"{rule[0].capitalize()}: the ticket mentions '{rule[1]}'", notify)
        return "needs_review"
    passages = search(engine, RlsContext.system(), said, providers.get_adapter("embedder"),
                      product_id=context["model_id"], top_k=8)
    triage_model = config.get("agents.triage_model") or None
    state = run_graph(registry.get_graph("triage", model=triage_model), "triage", {
        "passages": [{"chunk_id": c.chunk_id, "text": c.text} for c in passages],
        "ticket_id": ticket_id, "summary": said, "priority": ticket.get("priority") or "medium",
        "faults": context["faults"],
        "labour_rate": context["labour_rate"] or config.get("estimate.labour_rate_per_hour"),
        "max_retries": config.get("estimate.max_retries"),
        "max_rounds": config.get("estimate.max_tool_rounds")}, tracer=PostgresAgentTracer(engine), config_service=config)
    action = state["action"]
    urgency = service_level.pressure(engine, ticket_id, action.get("est_cost"), config.get("approval.cost_threshold"))
    action["priority"] = highest(action["priority"], urgency)
    if ticket["status"] == "new":
        tk.triage(engine, ticket_id, action["fault_id"], action["priority"])
    if action.get("fault_id") and not action.get("guessed"):  # a guess is not a diagnosis: no repeat alarm, no advice
        if again is None and (earlier := outcomes.repeat_of(engine, ticket_id, action["fault_id"])):
            tk.tell_role(engine, notify, "lead", "escalation",
                         f"Ticket {ticket_id} repeats the fault of {earlier}: the earlier fix did not hold.", ticket_id)
        outcomes.recommend(engine, ticket_id, action["fault_id"], said, providers.get_adapter("embedder"))

    threshold = config.get("approval.cost_threshold")
    timers = config.get("approval.timer_minutes_by_priority")
    reason = action.get("reason")
    if action["type"] == "route" and (threshold is None or timers is None):
        reason = "the approval limit or timers are not set"
    if reason:
        tk.send_to_lead(engine, ticket_id, reason, notify)
        return "needs_review"

    def route() -> dict:
        return tk.route_by_cost(engine, ticket_id, action["est_cost"], action["est_hours"], threshold, timers,
                                notify=notify, parts=action.get("parts"), again=again)

    if action["est_cost"] < threshold:
        execute_write("create_work_order",
                      {"ticket_id": ticket_id, "est_cost": action["est_cost"], "est_hours": action["est_hours"]},
                      actor=RlsContext.system(),
                      idempotency_key=f"triage:{ticket_id}" + (f":round{again['round']}" if again else ""), operation=route)
        return "offered" if tk.make_offer(engine, ticket_id, notify=notify) else "needs_review"
    result = route()  # a draft only: the gateway refuses a work order at or over the limit without an approval
    get_audit_writer().write(AuditEntry(actor="system", action="triage.approval_requested", entity=ticket_id,
                                        before=None, after=result, inverse_op=None))
    return result["status"]
