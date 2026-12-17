"""Automatic gates for a new candidate case (task 700): no person approves it.

Evidence gate: the customer confirmed the fix and the log names a cause and a fix.
Safety gate:   the text passes the content guard.
Both pass -> probation and published to search. Unsafe -> quarantined. Not enough evidence -> stays a candidate.
It becomes `active` after it is followed once more and works (feedback/outcomes.py).
"""
import json
import logging

from sqlalchemy import Engine, create_engine, text

from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction
from app.modules.learning.service import publish_case, set_status
from app.modules.learning.summary import CaseSummary

log = logging.getLogger(__name__)
SYSTEM = RlsContext.system()


def run(engine: Engine, case_id: str, guard, embedder, ingest_url: str | None) -> dict:
    """Returns what each gate said and the status the case ends in. Safe to run again."""
    with rls_transaction(engine, SYSTEM) as conn:
        case = conn.execute(text("SELECT ticket_id, status, summary FROM app.resolved_cases WHERE case_id = :c"),
                            {"c": case_id}).first()
        if case is None or case.status != "candidate":
            return {"case_id": case_id, "status": case.status if case else "missing"}
        confirmed = conn.execute(text(
            "SELECT 1 FROM svc.ticket_events WHERE ticket_id = :t AND type = 'status.closed' "
            "AND payload->>'fixed' = 'true'"), {"t": case.ticket_id}).first() is not None
    summary = CaseSummary(**case.summary)
    results = {"customer_confirmed": confirmed,
               "cause_and_fix": len(summary.root_cause) >= 10 and len(summary.fix_text()) >= 15,
               "safe": guard.check(summary.as_text(), direction="output").allowed}
    status = "candidate"
    if not results["safe"]:
        set_status(engine, case_id, "quarantined")
        status = "quarantined"
    elif all(results.values()) and set_status(engine, case_id, "probation"):
        status = "probation"
    with rls_transaction(engine, SYSTEM) as conn:
        conn.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES "
                          "(:e, :t, 'learning.gates', CAST(:p AS jsonb), now())"),
                     {"e": sortable_id("ev"), "t": case.ticket_id,
                      "p": json.dumps({"case_id": case_id, "status": status, **results})})
    if status == "probation" and ingest_url:
        ingest = create_engine(ingest_url)
        try:
            publish_case(engine, ingest, case_id, embedder)
        finally:
            ingest.dispose()
    log.info("gates %s: %s %s", case_id, status, results)
    return {"case_id": case_id, "status": status, **results}
