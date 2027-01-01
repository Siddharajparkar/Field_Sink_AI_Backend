"""Gates for a new candidate case (task 700, N2): automatic checks, then the service lead decides.

Evidence gate: the customer confirmed the fix and the log names a cause and a fix.
Safety gate:   the text passes the content guard.
Both pass -> waits for the lead. Approved -> probation and published to search. Rejected or unsafe -> quarantined.
Not enough evidence -> stays a candidate. It becomes `active` after enough followed successes (feedback/outcomes.py).

Lessons (a fix that was followed and failed, task 624) get the same treatment (K6): the text is already checked to be
the engineer's own words; here it must also pass the content guard. Then the lead approves it (it becomes `active`
and is published as a `lesson` passage, shown as a "known pitfall") or rejects it (`quarantined`, never shown).
"""
import hashlib
import json
import logging
import re

from sqlalchemy import Engine, create_engine, text

from app.core.audit import AuditEntry
from app.core.deps import get_audit_writer
from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction
from app.modules.learning.service import publish_case, set_status
from app.modules.learning.summary import CaseSummary
from app.modules.notifications import service as notifications
from app.providers.guard.local import QUESTION_RULES
from app.providers.guard.local import RULES as GUARD_RULES
from app.providers.vectorstore.interface import VectorDoc
from app.providers.vectorstore.pgvector import PgVectorStore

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
    elif all(results.values()):
        status = "awaiting_approval"
    _event(engine, case.ticket_id, "learning.gates", {"case_id": case_id, "status": status, **results})
    if status == "awaiting_approval":
        notifications.get_service().notify_role("lead", "approval_needed",
                                                f"A fix learned from ticket {case.ticket_id} needs your approval.")
    log.info("gates %s: %s %s", case_id, status, results)
    return {"case_id": case_id, "status": status, **results}


def _event(engine: Engine, ticket_id: str, kind: str, payload: dict) -> None:
    with rls_transaction(engine, SYSTEM) as conn:
        conn.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) VALUES "
                          "(:e, :t, :k, CAST(:p AS jsonb), now())"),
                     {"e": sortable_id("ev"), "t": ticket_id, "k": kind, "p": json.dumps(payload)})


# passed the checks and not yet in search (an approval whose publishing failed can be approved again)
_PENDING = (
    "SELECT c.case_id, c.ticket_id, c.status, c.fingerprint, c.fault_id, c.fix, c.hours FROM app.resolved_cases c "
    "WHERE (c.status = 'candidate' OR (c.status = 'probation' AND c.published_at IS NULL)) "
    "AND EXISTS (SELECT 1 FROM svc.ticket_events e WHERE e.ticket_id = c.ticket_id AND e.type = 'learning.gates' "
    "AND e.payload->>'case_id' = c.case_id AND e.payload->>'status' = 'awaiting_approval')"
)


_PENDING_LESSONS = (
    "SELECT l.lesson_id, l.ticket_id, l.status, l.body, l.gate_results, coalesce(t.fault_id, '') AS fault_id "
    "FROM app.lessons l "
    "LEFT JOIN svc.tickets t ON t.ticket_id = l.ticket_id "
    "WHERE l.status = 'candidate' AND l.body IS NOT NULL AND (l.gate_results->>'awaiting_approval') = 'true' "
    "ORDER BY l.lesson_id")


def pending(engine: Engine) -> list[dict]:
    """Learned fixes and lessons that passed the checks and wait for the lead."""
    with rls_transaction(engine, SYSTEM) as conn:
        rows = conn.execute(text(_PENDING + " ORDER BY c.case_id")).all()
        lessons = conn.execute(text(_PENDING_LESSONS)).all()
    items = [{**dict(r._mapping), "fingerprint": r.fingerprint or "", "fault_id": r.fault_id or "",
              "fix": r.fix or "", "hours": float(r.hours or 0), "kind": "case"} for r in rows]
    for r in lessons:
        item = {"case_id": r.lesson_id, "ticket_id": r.ticket_id or "", "status": r.status, "fingerprint": "",
                "fault_id": r.fault_id, "fix": r.body, "hours": 0.0, "kind": "lesson"}
        notes = []
        if (r.gate_results or {}).get("safety_critical"):
            notes.append("Safety-critical: read it carefully before approving.")
        if (r.gate_results or {}).get("contradicts_case"):
            notes.append(f"It contradicts the proven fix {r.gate_results['contradicts_case']}: that fix failed here.")
        if notes:
            item["note"] = " ".join(notes)
        items.append(item)
    return items


LESSON_RULES = {
    "hidden instructions": GUARD_RULES["prompt attack"],
    "defeating a safety device": QUESTION_RULES["defeating a safety device"],
    "working on live equipment": QUESTION_RULES["working on live equipment"],
}
SAFETY_TOPIC = re.compile(r"\b(safety|interlock|isolat\w*|lock ?out|live|gas|earth\w*|high voltage|shock|burn\w*|"
                          r"pressur\w*|e-?stop|emergency)\b", re.IGNORECASE)


def run_lesson(engine: Engine, lesson_id: str, guard) -> str:
    """The safety check for a new lesson. Returns where it ends: awaiting_approval, quarantined or held."""
    with rls_transaction(engine, SYSTEM) as conn:
        lesson = conn.execute(text("SELECT ticket_id, status, body, gate_results FROM app.lessons "
                                   "WHERE lesson_id = :l"), {"l": lesson_id}).first()
    if lesson is None or lesson.status != "candidate":
        return lesson.status if lesson else "missing"
    if not lesson.body:  # the engineer did not give both a cause and what fixed it
        return "held"
    # our own rules first, whatever the content guard says (K12): orders hidden in the text, or advice to defeat a
    # safety device or work on live equipment, are never shown to anyone
    poisoned = [name for name, rule in LESSON_RULES.items() if re.search(rule, lesson.body, re.IGNORECASE)]
    safe = not poisoned and guard.check(lesson.body, direction="output").allowed
    results = {**(lesson.gate_results or {}), "safe": safe, "awaiting_approval": safe,
               "safety_critical": bool(SAFETY_TOPIC.search(lesson.body))}
    if poisoned:
        results["refused"] = poisoned
    with rls_transaction(engine, SYSTEM) as conn:  # a proven fix that this failure contradicts: the lead must know
        proven = conn.execute(text(
            "SELECT c.case_id FROM app.recommendations r JOIN app.resolved_cases c ON c.case_id = r.resolved_case_id "
            "WHERE 'les-' || r.rec_id = :l AND c.status = 'active'"), {"l": lesson_id}).scalar()
    if proven:
        results["contradicts_case"] = proven
    with rls_transaction(engine, SYSTEM) as conn:
        conn.execute(text("UPDATE app.lessons SET gate_results = CAST(:g AS jsonb), status = :s WHERE lesson_id = :l"),
                     {"g": json.dumps(results), "s": "candidate" if safe else "quarantined", "l": lesson_id})
    if not safe:
        return "quarantined"
    notifications.get_service().notify_role(
        "lead", "approval_needed", f"A lesson from ticket {lesson.ticket_id} (a fix that did not work) needs your approval.")
    return "awaiting_approval"


def publish_lesson(engine: Engine, ingest_engine: Engine, lesson_id: str, embedder) -> str:
    """An approved lesson as a searchable passage (doc type `lesson`), for engineers and leads."""
    with rls_transaction(engine, SYSTEM) as conn:
        row = conn.execute(text(
            "SELECT l.body, f.code, a.model_id FROM app.lessons l JOIN svc.tickets t ON t.ticket_id = l.ticket_id "
            "LEFT JOIN svc.fault_codes f ON f.fault_id = t.fault_id LEFT JOIN svc.assets a ON a.asset_id = t.asset_id "
            "WHERE l.lesson_id = :l"), {"l": lesson_id}).first()
    if row is None or not row.body:
        raise ValueError("This lesson has no text to publish")
    doc_id = f"lesson-{lesson_id}"
    title = f"Known pitfall for fault {row.code}" if row.code else "Known pitfall"
    body = f"{title}\n{row.body}"
    digest = hashlib.sha256(body.encode()).hexdigest()
    with ingest_engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO kb.documents (doc_id, doc_type, title, product_id, version, content_hash, acl_role, status) "
            "VALUES (:d, 'lesson', :t, :p, '1', :h, 'engineer', 'active') ON CONFLICT (doc_id) DO UPDATE SET "
            "title = EXCLUDED.title, content_hash = EXCLUDED.content_hash, status = 'active'"),
            {"d": doc_id, "t": title, "p": row.model_id, "h": digest})
    PgVectorStore(ingest_engine).upsert([VectorDoc(f"{doc_id}:pitfall:0", embedder.embed([body])[0], {
        "text": body, "doc_id": doc_id, "section_ref": "pitfall", "content_hash": digest, "acl_role": "engineer",
        "product_id": row.model_id})])
    return doc_id


def decide_lesson(engine: Engine, lesson_id: str, approve: bool, lead_id: str, embedder,
                  ingest_url: str | None) -> dict:
    must_be_a_person(lead_id)
    lesson = next((x for x in pending(engine) if x["case_id"] == lesson_id and x["kind"] == "lesson"), None)
    if lesson is None:
        raise LookupError("This lesson is not waiting for approval")
    if approve:
        if not ingest_url:
            raise ValueError("Publishing needs the knowledge database login (DATABASE_URL_INGEST)")
        ingest = create_engine(ingest_url)
        try:
            publish_lesson(engine, ingest, lesson_id, embedder)
        finally:
            ingest.dispose()
    status = "active" if approve else "quarantined"
    with rls_transaction(engine, SYSTEM) as conn:
        conn.execute(text("UPDATE app.lessons SET status = :s, last_confirmed_at = now() "
                          "WHERE lesson_id = :l AND status = 'candidate'"), {"s": status, "l": lesson_id})
    _event(engine, lesson["ticket_id"], "learning.decision", {"lesson_id": lesson_id, "approved": approve,
                                                               "by": lead_id})
    get_audit_writer().write(AuditEntry(actor=lead_id, action="learning.decide_lesson", entity=lesson_id,
                                        before=None, after={"approved": approve}, inverse_op=None))
    return {**lesson, "status": status}


def must_be_a_person(actor: str) -> None:
    """Approving or rejecting what was learned is a named person's decision (task 626): never the system, a job
    or a model (K12)."""
    if not actor or actor.split(":")[0].lower() in ("system", "model", "llm", "job", "breaker"):
        raise PermissionError(f"only a person may decide this, not {actor or 'nobody'}")


def decide(engine: Engine, case_id: str, approve: bool, lead_id: str, embedder, ingest_url: str | None) -> dict:
    """Raises LookupError when the case is not waiting, ValueError when it cannot be published."""
    must_be_a_person(lead_id)
    if case_id.startswith("les-"):  # a lesson id (feedback/service.py names them les-<rec_id>)
        return decide_lesson(engine, case_id, approve, lead_id, embedder, ingest_url)
    case = next((c for c in pending(engine) if c["case_id"] == case_id and c["kind"] == "case"), None)
    if case is None:
        raise LookupError("This fix is not waiting for approval")
    if approve:
        if not ingest_url:
            raise ValueError("Publishing needs the knowledge database login (DATABASE_URL_INGEST)")
        set_status(engine, case_id, "probation")
        with rls_transaction(engine, SYSTEM) as conn:  # the lead's approval counts as a confirmation (refresh window)
            conn.execute(text("UPDATE app.resolved_cases SET last_confirmed_at = now() WHERE case_id = :c"), {"c": case_id})
        ingest = create_engine(ingest_url)
        try:
            publish_case(engine, ingest, case_id, embedder)
        finally:
            ingest.dispose()
    else:
        set_status(engine, case_id, "quarantined")
    status = "probation" if approve else "quarantined"
    _event(engine, case["ticket_id"], "learning.decision", {"case_id": case_id, "approved": approve, "by": lead_id})
    get_audit_writer().write(AuditEntry(actor=lead_id, action="learning.decide", entity=case_id, before=None,
                                        after={"approved": approve}, inverse_op=None))
    return {**case, "status": status}
