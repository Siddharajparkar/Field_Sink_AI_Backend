"""Tickets module routes.

Covers tickets, approvals, the engineer's jobs and offers, the Finish steps and the lead board.
With DATABASE_URL the routes run the real lifecycle (service.py, state engine states.py). Without it
(development, contract tests) they answer from the fixtures, as in Phase 0.
"""
from datetime import UTC, date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.core.audit import AuditEntry
from app.core.contract import contract_roles, guard
from app.core.deps import get_audit_writer, get_config_service, get_engine
from app.core.fixtures import NOW, cursor_param, limit_param, load, paginate
from app.core.security import Claims
from app.db.rls import RlsContext
from app.jobs.runner import enqueue
from app.modules.agents import facts
from app.modules.feedback import outcomes
from app.modules.retrieval import cases
from app.modules.tickets import analytics, proof, reports, schedule, service_level, settle
from app.modules.tickets import service as tk
from app.modules.tickets import webhook as wh
from app.providers import registry
from app.providers.notifier.interface import NotificationMessage

LIST_CUSTOMER_TICKETS = contract_roles("listCustomerTickets")
DISPATCH = contract_roles("dispatchTicket")
SEEN_BEFORE = contract_roles("getSeenBefore")
VERIFY_ASSET = contract_roles("verifyJobAsset")
MY_ASSETS = contract_roles("listMyAssets")
PROFILE = contract_roles("getEngineerProfile")
SEE_AVAILABILITY = contract_roles("getEngineerAvailability")
SET_AVAILABILITY = contract_roles("setEngineerAvailability")
REVIEW_ROLES = contract_roles("reviewJob")
router = APIRouter(tags=["tickets", "approvals", "engineer", "finish", "lead"])
ANY_ROLE = {op: contract_roles(op) for op in (
    "listTickets", "getTicket", "getTicketTimeline", "listApprovals", "decideApproval", "listEngineerJobs", "getEngineerCalendar",
    "acceptOffer", "rejectOffer", "listDeclineCategories", "handBackJob", "listHoldCategories", "holdJob", "resumeJob", "listReassignments", "reassignTicket", "listEligibleEngineers", "startJob", "postJobNotes", "draftJobLog", "confirmJobLog", "requestReview",
    "reportFixFailed", "getLeadBoard")}


def _ctx(claims: Claims) -> RlsContext:
    return RlsContext.from_claims(claims)


def _config(key: str):
    try:
        return get_config_service().require(key)
    except Exception as exc:  # a value the admin has not set yet (registry default is null)
        raise HTTPException(503, f"Configuration value not set: {key}") from exc


def _db(call):
    """Run a service call and turn its errors into HTTP errors."""
    try:
        return call()
    except tk.NotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except tk.Conflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc


def _notify(user_id: str, kind: str, text: str) -> None:
    from app.modules.notifications.service import get_service
    get_service().create(user_id, kind, text)  # app.notifications with a database, memory without


def _assign(engine):
    """The next engineer is chosen by a queued job, so a click never waits for the model."""
    return lambda ticket_id: enqueue(engine, "assign_engineer", {"ticket_id": ticket_id})


def _page(result: tuple[list, bool], limit: int, cursor: str | None) -> dict:
    items, more = result
    start = int(cursor) if cursor and cursor.isdigit() else 0
    return {"items": items, "next_cursor": str(start + limit) if more else None}


def _offset(cursor: str | None) -> int:
    return int(cursor) if cursor and cursor.isdigit() else 0


def _find(items: list[dict], key: str, value: str, what: str) -> dict:
    found = next((i for i in items if i[key] == value), None)
    if found is None:
        raise HTTPException(404, f"{what} not found: {value}")
    return found


# ---------------- tickets ----------------
VISIT_PACK = Depends(contract_roles("getVisitPack"))
FEEDBACK = Depends(contract_roles("postTicketFeedback"))

@router.get("/customer/tickets", operation_id="listCustomerTickets")
def list_customer_tickets(claims: Claims = Depends(LIST_CUSTOMER_TICKETS), limit: int = Depends(limit_param),
                          cursor: str | None = Depends(cursor_param)):
    # Only the caller's own account. The database enforces the same rule with row-level security (app/db/rls.py).
    engine = get_engine()
    if engine is not None:
        return _page(tk.list_tickets(engine, _ctx(claims), None, None, limit, _offset(cursor)), limit, cursor)
    return paginate([t for t in load("tickets") if t["customer_id"] == claims.customer_id], limit, cursor)


@router.get("/tickets", operation_id="listTickets")
def list_tickets(status: str | None = None, priority: str | None = None, sla_risk: bool | None = None,
                 limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param),
                 claims: Claims = Depends(ANY_ROLE["listTickets"])):
    engine = get_engine()
    if engine is not None:
        return _page(tk.list_tickets(engine, _ctx(claims), status, priority, limit, _offset(cursor)), limit, cursor)
    items = [t for t in load("tickets") if (status is None or t["status"] == status)
             and (priority is None or t["priority"] == priority)]
    return paginate(items, limit, cursor)


@router.get("/tickets/{id}", operation_id="getTicket")
def get_ticket(id: str, claims: Claims = Depends(ANY_ROLE["getTicket"])):
    engine = get_engine()
    if engine is not None:
        return _db(lambda: tk.get_ticket(engine, _ctx(claims), id))
    return _find(load("tickets"), "ticket_id", id, "Ticket")


@router.get("/tickets/{id}/seen-before", operation_id="getSeenBefore")
def get_seen_before(id: str, claims: Claims = Depends(SEEN_BEFORE)):
    if engine := get_engine():
        _db(lambda: tk.get_ticket(engine, _ctx(claims), id))  # only a ticket the caller may open
        return cases.seen_before(engine, *tk.fault_and_model(engine, id), id)
    return {"times": 0, "past_repairs": [], "worked": [], "failed": [], "already_tried": []}


@router.get("/tickets/{id}/timeline", operation_id="getTicketTimeline")
def get_ticket_timeline(id: str, limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param),
                        claims: Claims = Depends(ANY_ROLE["getTicketTimeline"])):
    engine = get_engine()
    if engine is not None:
        return _db(lambda: _page(tk.timeline(engine, _ctx(claims), id, limit, _offset(cursor)), limit, cursor))
    ticket = _find(load("tickets"), "ticket_id", id, "Ticket")
    events = [{"event_id": f"ev-{id}-1", "ticket_id": id, "type": "ticket.created", "payload": {}, "at": ticket["created_at"]},
              {"event_id": f"ev-{id}-2", "ticket_id": id, "type": f"status.{ticket['status']}", "payload": {}, "at": NOW}]
    return paginate(events, limit, cursor)


@router.post("/tickets/{id}/feedback", operation_id="postTicketFeedback", status_code=201,
             )
def post_ticket_feedback(id: str, body: dict, claims: Claims = FEEDBACK):
    if engine := get_engine():
        rating = body.get("rating")
        if not isinstance(rating, int) or not 1 <= rating <= 5:
            raise HTTPException(422, "rating must be 1 to 5")
        try:
            return tk.add_feedback(engine, id, claims.customer_id, rating, body.get("comment"))
        except tk.NotFound as exc:
            raise HTTPException(404, str(exc)) from exc
        except tk.Conflict as exc:
            raise HTTPException(409, str(exc)) from exc
    _find(load("tickets"), "ticket_id", id, "Ticket")
    return {"rating": body.get("rating", 5), **({"comment": body["comment"]} if body.get("comment") else {})}


# ---------------- approvals ----------------
def _approval(status: str = "pending") -> dict:
    return {"approval_id": "ap-1", "ticket_id": "t-2", "kind": "cost", "status": status, "est_cost": 250.0,
            "due_at": None}


@router.get("/approvals", operation_id="listApprovals", dependencies=guard("listApprovals"))
def list_approvals(status: str | None = None, limit: int = Depends(limit_param),
                   cursor: str | None = Depends(cursor_param)):
    engine = get_engine()
    if engine is not None:
        return _page(tk.list_approvals(engine, status, limit, _offset(cursor)), limit, cursor)
    items = [_approval()]
    return paginate([a for a in items if status is None or a["status"] == status], limit, cursor)


class Decision(BaseModel):
    decision: str
    note: str | None = None


@router.post("/approvals/{id}/decide", operation_id="decideApproval")
def decide_approval(id: str, body: Decision, claims: Claims = Depends(ANY_ROLE["decideApproval"])):
    if body.decision not in ("approve", "reject", "hold"):
        raise HTTPException(422, "decision must be approve, reject or hold")
    if body.decision == "hold" and not (body.note or "").strip():
        raise HTTPException(422, "Say why it is on hold")
    engine = get_engine()
    if engine is not None:
        result = _db(lambda: tk.decide_approval(engine, id, body.decision, body.note, claims.sub))
        if body.decision == "approve":
            _db(lambda: tk.dispatch_approved(engine, result["ticket_id"], notify=_notify, assign=_assign(engine)))
        return result
    status = {"approve": "approved", "reject": "rejected", "hold": "pending"}[body.decision]
    return {**_approval(status), "approval_id": id}


@router.post("/tickets/{id}/dispatch", operation_id="dispatchTicket")
def dispatch_ticket(id: str, claims: Claims = Depends(DISPATCH)):
    engine = get_engine()
    if engine is None:
        return {"ticket_id": id, "customer_id": "c-1", "asset_id": "a-1", "status": "offered", "priority": "medium",
                "created_at": NOW}
    return _db(lambda: tk.lead_dispatch(engine, id, notify=_notify, assign=_assign(engine)))


# ---------------- engineer ----------------
@router.get("/engineer/jobs", operation_id="listEngineerJobs")
def list_engineer_jobs(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param),
                       scope: str = "all", claims: Claims = Depends(ANY_ROLE["listEngineerJobs"])):
    engine = get_engine()
    if engine is not None:
        return _page(_db(lambda: tk.list_engineer_jobs(engine, claims.engineer_id or "", limit, _offset(cursor), scope)),
                     limit, cursor)
    return paginate(load("work_orders"), limit, cursor)


@router.get("/engineer/calendar", operation_id="getEngineerCalendar")
def get_engineer_calendar(start: date | None = None, end: date | None = None,
                          claims: Claims = Depends(ANY_ROLE["getEngineerCalendar"])):
    """The engineer's accepted jobs by day: today and the days ahead unless a range is given."""
    if engine := get_engine():
        zone = schedule.rules().zone
        first = start or datetime.now(zone).date()
        last = end or first + timedelta(days=int(get_config_service().require("assignment.days_ahead")))
        return _db(lambda: tk.engineer_calendar(engine, claims.engineer_id or "", first, last, zone))
    return {"days": [], "unscheduled": []}


class AvailabilityDayRequest(BaseModel):
    date: date
    working: bool
    start: time | None = None
    end: time | None = None


def _availability(engineer_id: str, claims: Claims, change: AvailabilityDayRequest | None = None) -> dict:
    engine = get_engine()
    if engine is None:  # contract tests without a database
        return {"engineer_id": engineer_id, "days": []}
    if claims.role == "engineer" and claims.engineer_id != engineer_id:
        raise HTTPException(403, "An engineer sees and changes only their own availability")
    cfg = schedule.rules()
    with engine.begin() as conn:
        if not conn.execute(text("SELECT 1 FROM svc.engineers WHERE engineer_id = :e"), {"e": engineer_id}).first():
            raise HTTPException(404, f"Unknown engineer: {engineer_id}")
        today = datetime.now(cfg.zone).date()
        before = schedule.availability(conn, engineer_id, today, cfg)
        if change:
            start, end = change.start or cfg.shift_start, change.end or cfg.shift_end
            if change.working and end <= start:
                raise HTTPException(422, "The shift must end after it starts")
            schedule.set_day(conn, engineer_id, change.date, change.working, start, end, cfg)
        days = schedule.availability(conn, engineer_id, today, cfg)
    if change:
        get_audit_writer().write(AuditEntry(actor=claims.sub, action="availability.set", entity=engineer_id,
                                            before={"days": before}, after={"days": days}, inverse_op=None))
    return {"engineer_id": engineer_id, "days": days}


@router.get("/engineers/{id}/availability", operation_id="getEngineerAvailability")
def get_availability(id: str, claims: Claims = Depends(SEE_AVAILABILITY)):
    return _availability(id, claims)


@router.put("/engineers/{id}/availability", operation_id="setEngineerAvailability")
def set_availability(id: str, body: AvailabilityDayRequest, claims: Claims = Depends(SET_AVAILABILITY)):
    return _availability(id, claims, body)


@router.get("/customer/assets", operation_id="listMyAssets")
def list_my_assets(claims: Claims = Depends(MY_ASSETS)):
    if engine := get_engine():
        return {"items": tk.customer_assets(engine, claims.customer_id or "")}
    return {"items": []}


@router.get("/engineer/profile", operation_id="getEngineerProfile")
def get_engineer_profile(claims: Claims = Depends(PROFILE)):
    if engine := get_engine():
        return _db(lambda: tk.engineer_profile(engine, claims.engineer_id or "", datetime.now(schedule.rules().zone).date()))
    return {"engineer_id": claims.engineer_id or "e-1", "name": claims.name or "Engineer", "certifications": [],
            "products": [], "open_jobs": 0}


@router.get("/engineer/jobs/{id}/visit-pack", operation_id="getVisitPack")
def get_visit_pack(id: str, claims: Claims = VISIT_PACK):
    if engine := get_engine():
        try:
            found = facts.job_facts(engine, id, claims.engineer_id)
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        job = found["job"]
        tools, depots = facts.visit_extras(engine, job, claims.engineer_id or "",
                                           [part["part_id"] for part in found["parts"]])
        due = service_level.response_due(engine, job["ticket_id"])
        procedure = facts.citations(found) or facts.manual_citations(
            engine, _ctx(claims), job, registry.get_adapter("embedder"))
        return {"wo_id": id, "procedure": procedure,
                "parts": [{"part_id": part["part_id"], "part_no": part["part_no"], "name": part["name"], "qty": part.get("qty") or 1,
                           "in_stock": int(part["in_stock"]), "depot": depots.get(part["part_id"])}
                          for part in found["parts"]],
                "tools": tools, "est_hours": float(job["est_hours"] or 0), "priority": job["priority"],
                "sla_due_at": due.isoformat() if due else None}
    wo = _find(load("work_orders"), "wo_id", id, "Work order")
    procedure = [{"chunk_id": c["chunk_id"], "doc_id": c["doc_id"], "section_ref": c["section_ref"],
                  "doc_type": c["doc_type"], "title": c["title"], "quote": c["text"]} for c in load("kb_chunks")[:2]]
    return {"wo_id": wo["wo_id"], "procedure": procedure, "parts": [{"part_id": "p-1", "qty": 1}],
            "tools": ["multimeter"], "est_hours": wo["est_hours"], "priority": "high", "sla_due_at": None}


def _offer(offer_id: str, status: str) -> dict:
    return {"offer_id": offer_id, "wo_id": "wo-1", "engineer_id": "e-1", "status": status, "expires_at": None}


@router.post("/engineer/offers/{id}/accept", operation_id="acceptOffer")
def accept_offer(id: str, claims: Claims = Depends(ANY_ROLE["acceptOffer"])):
    engine = get_engine()
    if engine is not None:
        return _db(lambda: tk.accept_offer(engine, id, claims.engineer_id or "", notify=_notify))
    return _offer(id, "accepted")


@router.post("/engineer/offers/{id}/reject", operation_id="rejectOffer")
def reject_offer(id: str, body: dict | None = None, claims: Claims = Depends(ANY_ROLE["rejectOffer"])):
    engine = get_engine()
    if engine is not None:
        given = body or {}
        if not str(given.get("reason") or "").strip() or not str(given.get("category") or "").strip():
            raise HTTPException(422, "category and reason are required")
        return _db(lambda: tk.reject_offer(engine, id, claims.engineer_id or "", given["reason"], notify=_notify,
                                           category=given["category"], assign=_assign(engine)))
    return _offer(id, "rejected")


@router.get("/engineer/decline-categories", operation_id="listDeclineCategories")
def decline_categories(claims: Claims = Depends(ANY_ROLE["listDeclineCategories"])):
    return {"categories": tk.decline_categories()}


@router.post("/engineer/jobs/{id}/hand-back", operation_id="handBackJob")
def hand_back_job(id: str, body: dict, claims: Claims = Depends(ANY_ROLE["handBackJob"])):
    if not str(body.get("reason") or "").strip() or not str(body.get("category") or "").strip():
        raise HTTPException(422, "category and reason are required")
    engine = get_engine()
    if engine is not None:
        return _db(lambda: tk.hand_back(engine, id, claims.engineer_id or "", body["category"], body["reason"],
                                        notify=_notify, assign=_assign(engine)))
    return {**_find(load("work_orders"), "wo_id", id, "Work order"), "status": "open"}


@router.get("/engineer/hold-categories", operation_id="listHoldCategories")
def hold_categories(claims: Claims = Depends(ANY_ROLE["listHoldCategories"])):
    return {"categories": tk.hold_categories()}


@router.post("/engineer/jobs/{id}/hold", operation_id="holdJob")
def hold_job(id: str, body: dict, claims: Claims = Depends(ANY_ROLE["holdJob"])):
    if not str(body.get("reason") or "").strip() or not str(body.get("category") or "").strip():
        raise HTTPException(422, "category and reason are required")
    engine = get_engine()
    if engine is not None:
        return _db(lambda: tk.hold_job(engine, id, claims.engineer_id or "", body["category"], body["reason"],
                                       notify=_notify))
    return {**_find(load("work_orders"), "wo_id", id, "Work order"), "status": "on_hold"}


@router.post("/engineer/jobs/{id}/resume", operation_id="resumeJob")
def resume_job(id: str, claims: Claims = Depends(ANY_ROLE["resumeJob"])):
    engine = get_engine()
    if engine is not None:
        return _db(lambda: tk.resume_job(engine, id, claims.engineer_id or "", notify=_notify))
    return {**_find(load("work_orders"), "wo_id", id, "Work order"), "status": "in_progress"}


@router.get("/lead/reassignments", operation_id="listReassignments")
def list_reassignments(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param),
                       claims: Claims = Depends(ANY_ROLE["listReassignments"])):
    if engine := get_engine():
        return _db(lambda: _page(tk.reassignment_history(engine, limit, _offset(cursor)), limit, cursor))
    return paginate([], limit, cursor)


@router.get("/lead/tickets/{id}/engineers", operation_id="listEligibleEngineers")
def eligible_engineers(id: str, claims: Claims = Depends(ANY_ROLE["listEligibleEngineers"])):
    if engine := get_engine():
        return {"items": _db(lambda: tk.eligible_engineers(engine, id))}
    return {"items": []}


@router.post("/lead/tickets/{id}/reassign", operation_id="reassignTicket")
def reassign_ticket(id: str, body: dict, claims: Claims = Depends(ANY_ROLE["reassignTicket"])):
    if not str(body.get("engineer_id") or "").strip() or not str(body.get("reason") or "").strip():
        raise HTTPException(422, "engineer_id and reason are required")
    if engine := get_engine():
        return _db(lambda: tk.lead_reassign(engine, id, body["engineer_id"], body["reason"], notify=_notify))
    return _offer("of-1", "pending")


@router.post("/engineer/jobs/{id}/start", operation_id="startJob")
def start_job(id: str, claims: Claims = Depends(ANY_ROLE["startJob"])):
    engine = get_engine()
    if engine is not None:
        return _db(lambda: tk.start_job(engine, id, claims.engineer_id or ""))
    return {**_find(load("work_orders"), "wo_id", id, "Work order"), "status": "in_progress"}


# ---------------- finish ----------------
@router.post("/jobs/{id}/notes", operation_id="postJobNotes", status_code=201)
def post_job_notes(id: str, body: dict, claims: Claims = Depends(ANY_ROLE["postJobNotes"])):
    engine = get_engine()
    if engine is not None:
        if not str(body.get("text", "")).strip():
            raise HTTPException(422, "text is required")
        return {**_db(lambda: tk.save_notes(engine, id, claims.engineer_id or "", body["text"])),
                "upload_ids": body.get("upload_ids", [])}
    return {"text": body.get("text", ""), "upload_ids": body.get("upload_ids", [])}


def _draft() -> dict:
    return {"summary": "Cleaned condenser coil and checked pressure.", "root_cause_id": "rc-02",
            "parts_used": [], "hours": 1.5}


@router.post("/jobs/{id}/draft-log", operation_id="draftJobLog")
def draft_job_log(id: str, claims: Claims = Depends(ANY_ROLE["draftJobLog"])):
    engine = get_engine()
    if engine is not None:
        return _db(lambda: settle.draft(engine, id, claims.engineer_id or ""))
    return _draft()


@router.post("/jobs/{id}/confirm-log", operation_id="confirmJobLog")
def confirm_job_log(id: str, body: dict, claims: Claims = Depends(ANY_ROLE["confirmJobLog"])):
    engine = get_engine()
    if engine is not None:
        return _db(lambda: tk.confirm_log(engine, id, claims.engineer_id or "", body))
    return {**_draft(), **body}


def _customer_of(wo_id: str) -> tuple[dict, str]:
    wo = _find(load("work_orders"), "wo_id", wo_id, "Work order")
    ticket = _find(load("tickets"), "ticket_id", wo["ticket_id"], "Ticket")
    return wo, ticket["customer_id"]


def _customer_user_id(customer_id: str) -> str:
    user = next((u for u in load("users") if u.get("customer_id") == customer_id), None)
    return user["user_id"] if user else f"customer:{customer_id}"


@router.post("/jobs/{id}/verify-asset", operation_id="verifyJobAsset")
def verify_job_asset(id: str, body: dict, claims: Claims = Depends(VERIFY_ASSET)):
    code = str(body.get("code", "")).strip()
    if not code or len(code) > 200:
        raise HTTPException(422, "Enter the code on the asset label")
    if engine := get_engine():
        _db(lambda: proof.verify_asset(engine, id, claims.engineer_id or "", code))
    return {"matched": True}


@router.post("/jobs/{id}/request-review", operation_id="requestReview", status_code=202)
def request_review(id: str, claims: Claims = Depends(ANY_ROLE["requestReview"])):
    """The engineer finished: tell the customer in the app and start the review deadline (decision D-023).

    No code and no text or email: the in-app notification is the whole delivery. Phase 0 stub: the deadline
    job (review_deadline in contracts/jobs.yaml, task 332) is not queued yet.
    """
    hours = get_config_service().require("review.deadline_hours")
    engine = get_engine()
    if engine is not None:
        from app.jobs.runner import enqueue
        if why := _db(lambda: proof.missing(engine, id, claims.engineer_id or "")):
            raise HTTPException(409, why)
        result = _db(lambda: tk.request_review(engine, id, claims.engineer_id or "", hours, _notify))
        enqueue(engine, "review_deadline", {"wo_id": id}, datetime.fromisoformat(result["deadline_at"]))
        return result
    _, customer_id = _customer_of(id)
    registry.get_adapter("notifier").send(NotificationMessage(
        _customer_user_id(customer_id), "review.requested",
        "Your job is done. Please rate it and tell us if the problem is fixed."))
    deadline = datetime.now(UTC) + timedelta(hours=hours)
    return {"accepted": True, "deadline_at": deadline.strftime("%Y-%m-%dT%H:%M:%SZ")}


class Review(BaseModel):
    stars: int = Field(ge=1, le=5)
    text: str | None = None
    fixed: bool


@router.post("/jobs/{id}/review", operation_id="reviewJob")
def review_job(id: str, body: Review, claims: Claims = Depends(REVIEW_ROLES)):
    """Stars, a written review and 'Is the problem fixed?'. Yes closes the work order, no reopens it (in_progress)."""
    engine = get_engine()
    if engine is not None:
        from app.jobs.runner import enqueue
        result = _db(lambda: tk.review(engine, id, claims.customer_id or "", body.stars, body.text, body.fixed,
                                       notify=_notify))
        if body.fixed:
            enqueue(engine, "settle_work_order", {"wo_id": id})
        else:
            outcomes.record(engine, result["ticket_id"], False)
            enqueue(engine, "reflect_failure", {"ticket_id": result["ticket_id"], "reason": body.text or ""})
        return result
    wo, customer_id = _customer_of(id)
    if claims.customer_id != customer_id:
        raise HTTPException(403, "This work order belongs to another customer")
    return {**wo, "status": "closed" if body.fixed else "in_progress"}


@router.post("/jobs/{id}/fix-failed", operation_id="reportFixFailed", status_code=201)
def report_fix_failed(id: str, body: dict, claims: Claims = Depends(ANY_ROLE["reportFixFailed"])):
    engine = get_engine()
    if engine is not None:
        from app.jobs.runner import enqueue
        reason = str(body.get("reason", ""))
        result = _db(lambda: tk.report_fix_failed(engine, id, claims.engineer_id or "", reason, body.get("actual_fix")))
        ticket_id = _db(lambda: tk.ticket_of(engine, id))
        outcomes.record(engine, ticket_id, False, body.get("actual_fix"))
        enqueue(engine, "reflect_failure", {"ticket_id": ticket_id, "reason": reason})
        return result
    return {"reason": body.get("reason", ""), **({"actual_fix": body["actual_fix"]} if body.get("actual_fix") else {})}


# ---------------- lead ----------------
@router.get("/lead/board", operation_id="getLeadBoard")
def get_lead_board(claims: Claims = Depends(ANY_ROLE["getLeadBoard"])):
    engine = get_engine()
    if engine is not None:
        return tk.board(engine, _ctx(claims))
    tickets = load("tickets")
    statuses = sorted({t["status"] for t in tickets})
    return {"columns": [{"status": s, "tickets": [t for t in tickets if t["status"] == s]} for s in statuses]}


@router.get("/lead/exceptions", operation_id="listLeadExceptions", dependencies=guard("listLeadExceptions"))
def list_lead_exceptions(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    if engine := get_engine():
        return _page(tk.list_exceptions(engine, limit, _offset(cursor)), limit, cursor)
    return paginate([{"exception_id": "ex-1", "ticket_id": "t-1", "reason": "No engineer accepted the offer", "at": NOW}],
                    limit, cursor)


@router.get("/lead/metrics", operation_id="getLeadMetrics", dependencies=guard("getLeadMetrics"))
def get_lead_metrics():
    if engine := get_engine():
        return reports.metrics(engine)
    return {"closed_jobs": 0, "first_time_fix_rate": None, "average_rating": None, "ratings": 0,
            "average_hours_to_close": None}


@router.get("/lead/reports/weekly", operation_id="getWeeklyReport", dependencies=guard("getWeeklyReport"))
def get_weekly_report():
    if engine := get_engine():
        return reports.weekly(engine)
    return {"since": NOW, "tickets_raised": 0, "tickets_closed": 0, "sent_to_lead": 0, "cases_learned": 0,
            "cases_withdrawn": 0, "suggestions_made": 0, "ai_cost": 0}


@router.get("/lead/analytics", operation_id="getLeadAnalytics", dependencies=guard("getLeadAnalytics"))
def get_lead_analytics():
    if engine := get_engine():
        return analytics.overview(engine)
    return {"chats_started": 0, "chats_with_ticket": 0, "drop_offs": [], "minutes_to_ticket": None,
            "ratings_by_week": [], "fast_path_hits": 0, "shadow_disagreement": None, "cases": 0,
            "duplicates_linked": 0, "repeat_faults": 0, "proof_flags": 0, "evaluation": None}


# ---------------- webhook from the service system (task 124, contract C9) ----------------
@router.post("/webhooks/ticket-created", operation_id="receiveTicketCreated", status_code=202)
async def receive_ticket_created(request: Request):
    """Signed by the service system. No login: the HMAC signature is the check. A bad request is always the same 401."""
    secret = request.app.state.settings.ticket_webhook_secret
    engine = get_engine()
    if not secret or engine is None:
        raise HTTPException(503, "The webhook is not configured")
    from app.jobs.runner import enqueue
    body = await request.body()
    try:
        job_id = wh.accept(secret, body, request.headers.get(wh.SIGNATURE_HEADER), request.headers.get(wh.TIMESTAMP_HEADER),
                           lambda job_type, payload: enqueue(engine, job_type, payload))
    except wh.WebhookRejected as exc:
        raise HTTPException(401, "Webhook rejected") from exc
    return {"job_id": job_id}
