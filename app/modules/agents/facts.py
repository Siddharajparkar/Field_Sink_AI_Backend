"""What the database knows about one job: the machine, the fault, its causes, parts, stock and past repairs.

Used by the Copilot and the visit pack. Every read is for a work order the engineer was already checked against.
"""
import re

from sqlalchemy import Engine, text

from app.core.deps import get_config_service
from app.db.rls import RlsContext, rls_transaction
from app.modules.retrieval.cases import case_advice
from app.modules.retrieval.service import search
from app.modules.tickets import rework


def job_facts(engine: Engine, wo_id: str | None, engineer_id: str, question: str = "") -> dict:
    """PermissionError when the work order is not this engineer's."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        def rows(sql: str, **params) -> list[dict]:
            return [dict(r._mapping) for r in conn.execute(text(sql), params)]

        if not wo_id:
            return {}
        job = rows("SELECT w.wo_id, w.ticket_id, w.status, w.est_hours, w.engineer_id, t.summary, t.description, t.priority, "
                   "t.fault_id, t.customer_id, a.asset_id, a.serial_no, a.model_id, m.name AS model_name "
                   "FROM svc.work_orders w JOIN svc.tickets t USING (ticket_id) "
                   "LEFT JOIN svc.assets a USING (asset_id) LEFT JOIN svc.product_models m USING (model_id) "
                   "WHERE w.wo_id = :w", w=wo_id)
        offered = rows("SELECT 1 AS ok FROM app.offers WHERE wo_id = :w AND engineer_id = :e AND status = 'pending'",
                       w=wo_id, e=engineer_id)
        if not job or (job[0]["engineer_id"] != engineer_id and not offered):
            raise PermissionError("This work order is not yours")
        job = job[0]
        fault = None
        codes = rows("SELECT fault_id, code, title, severity FROM svc.fault_codes WHERE model_id = :m ORDER BY code",
                     m=job["model_id"])
        for candidate in codes:  # a code named in the question wins over the ticket's own fault
            if re.search(rf"(?<![\w-]){re.escape(candidate['code'])}(?![\w-])", question, re.IGNORECASE):
                fault = candidate
                break
        fault = fault or next((c for c in codes if c["fault_id"] == job["fault_id"]), None)
        causes, parts, history = [], [], []
        if fault:
            causes = rows("SELECT root_cause_id, description, typical_fix, typical_hours FROM svc.root_causes "
                          "WHERE fault_id = :f ORDER BY root_cause_id", f=fault["fault_id"])
            parts = rows("SELECT p.part_id, p.part_no, p.name, 1 AS qty, "
                         "(SELECT COALESCE(sum(s.qty), 0) FROM svc.stock s WHERE s.part_id = p.part_id) AS in_stock "
                         "FROM svc.fault_parts fp JOIN svc.parts p USING (part_id) WHERE fp.fault_id = :f "
                         "ORDER BY p.part_no", f=fault["fault_id"])
            history = rows("SELECT fix, hours, closed_at FROM svc.work_orders_history WHERE fault_id = :f "
                           "AND fix IS NOT NULL ORDER BY closed_at DESC NULLS LAST LIMIT 3", f=fault["fault_id"])
        earlier_work = rework.as_text(rework.for_work_order(conn, wo_id), int(get_config_service().get("rework.context_chars")))
        planned = rows("SELECT payload FROM svc.ticket_events WHERE ticket_id = :t AND type = 'estimate.parts' "
                       "ORDER BY at DESC, event_id DESC LIMIT 1", t=job["ticket_id"])
        counted = {p["part_no"]: int(p.get("qty") or 1) for p in (planned[0]["payload"].get("parts") or [])} if planned else {}
        if counted:  # what the estimate counted comes first, then the catalogue's parts for the fault
            known = {p["part_no"]: p for p in parts}
            more = rows("SELECT p.part_id, p.part_no, p.name, "
                        "(SELECT COALESCE(sum(s.qty), 0) FROM svc.stock s WHERE s.part_id = p.part_id) AS in_stock "
                        "FROM svc.parts p WHERE p.part_no = ANY(:n)", n=list(counted))
            parts = [{**p, "qty": counted[p["part_no"]]} for p in more] + [p for no, p in known.items() if no not in counted]
    advice = case_advice(engine, RlsContext.system(), fault["fault_id"], job["model_id"], job["ticket_id"]) \
        if fault else {}
    return {"job": job, "fault": fault, "causes": causes, "parts": parts, "history": history,
            "advice": advice, "earlier_work": earlier_work}


def visit_extras(engine: Engine, job: dict, engineer_id: str, part_ids: list[str]) -> tuple[list[str], dict[str, str]]:
    """Tools for the product family, and for each part the nearest depot to the engineer that has it."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        family = conn.execute(text("SELECT family FROM svc.product_models WHERE model_id = :m"),
                                {"m": job["model_id"]}).scalar()
        rows = conn.execute(text(
            "SELECT DISTINCT ON (s.part_id) s.part_id, d.city FROM svc.stock s JOIN svc.depots d USING (depot_id) "
            "LEFT JOIN svc.engineers e ON e.engineer_id = :e LEFT JOIN svc.depots home ON home.depot_id = e.depot_id "
            "WHERE s.part_id = ANY(:p) AND s.qty > 0 ORDER BY s.part_id, "
            "power(d.lat - home.lat, 2) + power(d.lon - home.lon, 2) NULLS LAST, d.depot_id"),
            {"e": engineer_id, "p": part_ids}).all()
    tools = (get_config_service().get("visit_pack.tools") or {}).get(family, [])
    return list(tools), {r.part_id: r.city for r in rows}


def manual_citations(engine: Engine, ctx: RlsContext, job: dict, embedder) -> list[dict]:
    """No fault is known for the ticket: the manual sections of this machine that best fit what the customer wrote,
    so the engineer still gets something to start from."""
    said = " ".join(filter(None, [job.get("summary"), job.get("description")]))
    hits = search(engine, ctx, said, embedder, product_id=job.get("model_id"), top_k=4)
    return [{"chunk_id": c.chunk_id, "doc_id": c.doc_id, "section_ref": c.section_ref or "", "doc_type": c.doc_type,
             "title": c.title or "", "quote": c.text[:600]} for c in hits]


def citations(facts: dict) -> list[dict]:
    """The records an answer rests on, in the contract's Citation shape."""
    fault = facts.get("fault")
    if not fault:
        return []
    doc = f"fault-{fault['fault_id']}"
    found = [{"chunk_id": f"{doc}:{c['root_cause_id']}", "doc_id": doc, "section_ref": c["root_cause_id"],
              "doc_type": "fault_record", "title": f"{fault['code']} {fault['title'] or ''}".strip(),
              "quote": f"{c['description']} Fix: {c['typical_fix']}"} for c in facts.get("causes", [])[:3]]
    return found
