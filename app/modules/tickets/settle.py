"""The database side of the Finish-and-Settle graph: read the facts, run the graph, apply what it decided."""
import json
import logging

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.modules.agents import registry
from app.modules.agents.tracing import PostgresAgentTracer, run_graph
from app.modules.tickets import service as tk
from app.modules.tool_gateway.service import execute_write
from app.providers import registry as providers

log = logging.getLogger(__name__)


def _rows(conn, sql: str, **params) -> list[dict]:
    return [dict(r._mapping) for r in conn.execute(text(sql), params)]


def _facts(conn, wo_id: str) -> dict:
    job = _rows(conn, "SELECT w.wo_id, w.ticket_id, w.engineer_id, w.status, t.fault_id, t.asset_id, e.depot_id "
                      "FROM svc.work_orders w JOIN svc.tickets t USING (ticket_id) "
                      "LEFT JOIN svc.engineers e ON e.engineer_id = w.engineer_id WHERE w.wo_id = :w", w=wo_id)
    if not job:
        raise tk.NotFound(f"Work order not found: {wo_id}")
    return {"job": job[0],
            "catalogue": _rows(conn, "SELECT part_id, part_no, name FROM svc.parts ORDER BY part_no"),
            "fault_parts": _rows(conn, "SELECT p.part_id, p.part_no, p.name FROM svc.fault_parts fp "
                                       "JOIN svc.parts p USING (part_id) WHERE fp.fault_id = :f", f=job[0]["fault_id"]),
            "causes": _rows(conn, "SELECT root_cause_id, description FROM svc.root_causes WHERE fault_id = :f",
                            f=job[0]["fault_id"])}


def _run(engine: Engine, ticket_id: str, payload: dict) -> dict:
    graph = registry.get_graph("finish_settle")
    return run_graph(graph, "finish_settle", payload, ticket_id=ticket_id, tracer=PostgresAgentTracer(engine),
                     config_service=get_config_service())


def draft(engine: Engine, wo_id: str, engineer_id: str) -> dict:
    """The log the engineer then edits and confirms. Needs saved notes."""
    notes = tk.draft_log(engine, wo_id, engineer_id)["summary"]  # checks the owner and that notes exist
    with rls_transaction(engine, RlsContext.system()) as conn:
        facts = _facts(conn, wo_id)
    model = not providers.is_fake("llm", providers.selected()["llm"])
    state = _run(engine, facts["job"]["ticket_id"], {
        "notes": notes, "catalogue": facts["fault_parts"], "causes": facts["causes"], "use_model": model})
    return state["draft"]


def settle(engine: Engine, wo_id: str) -> str:
    """Close the books of a finished job: stock, parts on the work order, repair history. Safe to run again."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        facts = _facts(conn, wo_id)
        job = facts["job"]
        logged = conn.execute(text(
            "SELECT l.structured FROM app.visit_logs l JOIN app.visits v ON v.visit_id = l.visit_id "
            "WHERE v.wo_id = :w AND l.structured IS NOT NULL LIMIT 1"), {"w": wo_id}).scalar()
        done = conn.execute(text("SELECT 1 FROM svc.work_orders_history WHERE history_id = :h"),
                            {"h": f"hist-{wo_id}"}).first()
    if done or job["status"] != "closed":
        return "skipped"
    plan = _run(engine, job["ticket_id"], {"log": logged or {}, "catalogue": facts["catalogue"]})["plan"]

    def apply() -> dict:
        with rls_transaction(engine, RlsContext.system()) as conn:
            added = conn.execute(text(
                "INSERT INTO svc.work_orders_history (history_id, asset_id, fault_id, root_cause_id, fix, hours, "
                "closed_at, engineer_id) VALUES (:h, :a, :f, :r, :x, :o, now(), :g) ON CONFLICT (history_id) DO NOTHING"),
                {"h": f"hist-{wo_id}", "g": job["engineer_id"], "a": job["asset_id"], "f": job["fault_id"], "r": plan["root_cause_id"],
                 "x": plan["fix"] or None, "o": plan["hours"]}).rowcount
            if added:
                for part_id, qty in plan["parts"].items():
                    conn.execute(text(
                        "INSERT INTO svc.work_order_parts (wo_id, part_id, qty) VALUES (:w, :p, :q) "
                        "ON CONFLICT (wo_id, part_id) DO UPDATE SET qty = EXCLUDED.qty"),
                        {"w": wo_id, "p": part_id, "q": qty})
                    # from the engineer's depot if it has the part, else from the depot with the most
                    conn.execute(text(
                        "UPDATE svc.stock SET qty = GREATEST(qty - :q, 0) WHERE part_id = :p AND depot_id = ("
                        "SELECT depot_id FROM svc.stock WHERE part_id = :p "
                        "ORDER BY (depot_id = :d AND qty > 0) DESC NULLS LAST, qty DESC, depot_id LIMIT 1)"),
                        {"q": qty, "p": part_id, "d": job["depot_id"]})
                conn.execute(text(
                    "INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES "
                    "(:e, :t, 'work_order.settled', CAST(:p AS jsonb), now())"),
                    {"e": f"ev-settled-{wo_id}", "t": job["ticket_id"],
                     "p": json.dumps({"wo_id": wo_id, "parts": plan["parts"], "unmatched": plan["unmatched"]})})
        return {"wo_id": wo_id, "status": "closed", "parts": plan["parts"], "unmatched": plan["unmatched"]}

    execute_write("update_work_order_status", {"wo_id": wo_id, "status": "closed"}, actor=RlsContext.system(),
                  idempotency_key=f"settle:{wo_id}", operation=apply)
    try:  # self-healing is extra too: count the result only when the customer said it is fixed
        from app.modules.feedback import outcomes

        with rls_transaction(engine, RlsContext.system()) as conn:
            confirmed = conn.execute(text(
                "SELECT 1 FROM svc.ticket_events WHERE ticket_id = :t AND type = 'status.closed' "
                "AND payload->>'fixed' = 'true'"), {"t": job["ticket_id"]}).first()
        if confirmed:
            outcomes.record(engine, job["ticket_id"], True)
    except Exception:
        log.exception("could not record the outcome of %s", wo_id)
    try:  # learning is extra: settlement stands even when it cannot be queued
        from app.modules.learning.service import on_work_order_closed
        on_work_order_closed(engine, wo_id)
    except Exception:
        log.exception("could not queue learn_case for %s", wo_id)
    return "settled"
