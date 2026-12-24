"""Ask the dispatch graph which of the eligible engineers gets a ticket. Engineers go to the model as ids, without
names or phone numbers."""
from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.core.redaction import redact_contact
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents import registry
from app.modules.agents.tracing import PostgresAgentTracer, run_graph
from app.modules.tickets import rework


def _job(engine: Engine, ticket_id: str) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text(
            "SELECT t.summary, t.description, t.priority, m.name AS machine, f.code, f.title FROM svc.tickets t "
            "LEFT JOIN svc.assets a USING (asset_id) LEFT JOIN svc.product_models m USING (model_id) "
            "LEFT JOIN svc.fault_codes f ON f.fault_id = t.fault_id WHERE t.ticket_id = :t"), {"t": ticket_id}).first()
        earlier = conn.execute(text(
            "SELECT o.engineer_id, o.status, o.category, o.reason FROM app.offers o JOIN svc.work_orders w "
            "USING (wo_id) WHERE w.ticket_id = :t AND o.status <> 'pending' ORDER BY o.created_at"),
            {"t": ticket_id}).all()
        again = rework.context_for_ticket(conn, ticket_id)
    job = {"machine": row.machine, "fault": f"{row.code} {row.title}" if row.code else None,
           "priority": row.priority or "medium", "reported": redact_contact(f"{row.summary} {row.description or ''}")[:800],
           "earlier_attempts": [{"engineer_id": e.engineer_id, "outcome": e.status, "category": e.category,
                                 "reason": redact_contact(e.reason or "")[:300]} for e in earlier]}
    if again:  # the customer reopened the ticket: the earlier visits and what is still wrong
        job["reopened"] = {"round": again["round"], "earlier_visits_by": [v.get("engineer_id") for v in
                                                                         [*again["earlier_rounds"], again["previous"]] if v],
                           "history": rework.as_text(again, int(get_config_service().get("rework.context_chars")))}
    return job


def choose(engine: Engine, ticket_id: str, candidates: list[dict]) -> tuple[str | None, str]:
    """(engineer_id or None for the lead, why)."""
    config = get_config_service()
    graph = registry.get_graph("dispatch", model=config.get("agents.assignment_model") or None)
    job = _job(engine, ticket_id)
    went = set((job.get("reopened") or {}).get("earlier_visits_by") or [])
    candidates = [{**c, "worked_on_this_ticket": c["engineer_id"] in went} for c in candidates] if went else candidates
    state = run_graph(graph, "dispatch", {"job": job, "candidates": candidates,
                                          "max_retries": int(config.get("assignment.ai_max_retries")),
                                          "ticket_id": ticket_id}, tracer=PostgresAgentTracer(engine))
    return state.get("engineer_id"), state.get("why") or ""
