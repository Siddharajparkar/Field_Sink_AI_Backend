"""Tickets module routes. Phase 0: answers come from the fixtures; real logic arrives from M3.

Covers tickets, approvals, the engineer's jobs and offers, the Finish steps and the lead board.
"""
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.contract import contract_roles, guard
from app.core.deps import get_config_service
from app.core.fixtures import NOW, cursor_param, limit_param, load, paginate
from app.core.security import Claims
from app.db.rls import RlsContext
from app.modules.customer.service import get_customer_service, may_review
from app.modules.notifications.service import get_service as get_notifications

LIST_CUSTOMER_TICKETS = contract_roles("listCustomerTickets")
REVIEW_ROLES = contract_roles("reviewJob")
GET_TICKET = contract_roles("getTicket")
GET_TIMELINE = contract_roles("getTicketTimeline")
POST_FEEDBACK = contract_roles("postTicketFeedback")
router = APIRouter(tags=["tickets", "approvals", "engineer", "finish", "lead"])


def _find(items: list[dict], key: str, value: str, what: str) -> dict:
    found = next((i for i in items if i[key] == value), None)
    if found is None:
        raise HTTPException(404, f"{what} not found: {value}")
    return found


def _visible_ticket(id: str, claims: Claims) -> dict:
    """A customer sees only their own account's tickets; another one answers 404 as if it did not exist (task 303)."""
    if claims.role == "customer":
        mine = get_customer_service().ticket(RlsContext.from_claims(claims), id)
        return _find([mine] if mine else [], "ticket_id", id, "Ticket")
    return _find(load("tickets"), "ticket_id", id, "Ticket")


# ---------------- tickets ----------------
@router.get("/customer/tickets", operation_id="listCustomerTickets")
def list_customer_tickets(claims: Claims = Depends(LIST_CUSTOMER_TICKETS), limit: int = Depends(limit_param),
                          cursor: str | None = Depends(cursor_param)):
    # Only the caller's own account. The database enforces the same rule with row-level security (app/db/rls.py).
    return paginate(get_customer_service().tickets(RlsContext.from_claims(claims)), limit, cursor)


@router.get("/tickets", operation_id="listTickets", dependencies=guard("listTickets"))
def list_tickets(status: str | None = None, priority: str | None = None, sla_risk: bool | None = None,
                 limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    items = [t for t in load("tickets") if (status is None or t["status"] == status)
             and (priority is None or t["priority"] == priority)]
    return paginate(items, limit, cursor)


@router.get("/tickets/{id}", operation_id="getTicket")
def get_ticket(id: str, claims: Claims = Depends(GET_TICKET)):
    return _visible_ticket(id, claims)


@router.get("/tickets/{id}/timeline", operation_id="getTicketTimeline")
def get_ticket_timeline(id: str, limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param),
                        claims: Claims = Depends(GET_TIMELINE)):
    ticket = _visible_ticket(id, claims)
    events = [{"event_id": f"ev-{id}-1", "ticket_id": id, "type": "ticket.created", "payload": {}, "at": ticket["created_at"]},
              {"event_id": f"ev-{id}-2", "ticket_id": id, "type": f"status.{ticket['status']}", "payload": {}, "at": NOW}]
    return paginate(events, limit, cursor)


@router.post("/tickets/{id}/feedback", operation_id="postTicketFeedback", status_code=201)
def post_ticket_feedback(id: str, body: dict, claims: Claims = Depends(POST_FEEDBACK)):
    _visible_ticket(id, claims)
    return {"rating": body.get("rating", 5), **({"comment": body["comment"]} if body.get("comment") else {})}


# ---------------- approvals ----------------
def _approval(status: str = "pending") -> dict:
    return {"approval_id": "ap-1", "ticket_id": "t-2", "kind": "cost", "status": status, "est_cost": 250.0,
            "due_at": None}


@router.get("/approvals", operation_id="listApprovals", dependencies=guard("listApprovals"))
def list_approvals(status: str | None = None, limit: int = Depends(limit_param),
                   cursor: str | None = Depends(cursor_param)):
    items = [_approval()]
    return paginate([a for a in items if status is None or a["status"] == status], limit, cursor)


class Decision(BaseModel):
    decision: str
    note: str | None = None


@router.post("/approvals/{id}/decide", operation_id="decideApproval", dependencies=guard("decideApproval"))
def decide_approval(id: str, body: Decision):
    if body.decision not in ("approve", "reject"):
        raise HTTPException(422, "decision must be approve or reject")
    return {**_approval("approved" if body.decision == "approve" else "rejected"), "approval_id": id}


# ---------------- engineer ----------------
@router.get("/engineer/jobs", operation_id="listEngineerJobs", dependencies=guard("listEngineerJobs"))
def list_engineer_jobs(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate(load("work_orders"), limit, cursor)


@router.get("/engineer/jobs/{id}/visit-pack", operation_id="getVisitPack", dependencies=guard("getVisitPack"))
def get_visit_pack(id: str):
    wo = _find(load("work_orders"), "wo_id", id, "Work order")
    procedure = [{"chunk_id": c["chunk_id"], "doc_id": c["doc_id"], "section_ref": c["section_ref"],
                  "doc_type": c["doc_type"], "title": c["title"], "quote": c["text"]} for c in load("kb_chunks")[:2]]
    return {"wo_id": wo["wo_id"], "procedure": procedure, "parts": [{"part_id": "p-1", "qty": 1}],
            "tools": ["multimeter"], "est_hours": wo["est_hours"], "priority": "high", "sla_due_at": None}


def _offer(offer_id: str, status: str) -> dict:
    return {"offer_id": offer_id, "wo_id": "wo-1", "engineer_id": "e-1", "status": status, "expires_at": None}


@router.post("/engineer/offers/{id}/accept", operation_id="acceptOffer", dependencies=guard("acceptOffer"))
def accept_offer(id: str):
    return _offer(id, "accepted")


@router.post("/engineer/offers/{id}/reject", operation_id="rejectOffer", dependencies=guard("rejectOffer"))
def reject_offer(id: str, body: dict | None = None):
    return _offer(id, "rejected")


@router.post("/engineer/jobs/{id}/start", operation_id="startJob", dependencies=guard("startJob"))
def start_job(id: str):
    return {**_find(load("work_orders"), "wo_id", id, "Work order"), "status": "in_progress"}


# ---------------- finish ----------------
@router.post("/jobs/{id}/notes", operation_id="postJobNotes", status_code=201, dependencies=guard("postJobNotes"))
def post_job_notes(id: str, body: dict):
    return {"text": body.get("text", ""), "upload_ids": body.get("upload_ids", [])}


def _draft() -> dict:
    return {"summary": "Cleaned condenser coil and checked pressure.", "root_cause_id": "rc-02",
            "parts_used": [], "hours": 1.5}


@router.post("/jobs/{id}/draft-log", operation_id="draftJobLog", dependencies=guard("draftJobLog"))
def draft_job_log(id: str):
    return _draft()


@router.post("/jobs/{id}/confirm-log", operation_id="confirmJobLog", dependencies=guard("confirmJobLog"))
def confirm_job_log(id: str, body: dict):
    return {**_draft(), **body}


def _job(wo_id: str) -> dict:
    job = get_customer_service().job(wo_id)
    if job is None:
        raise HTTPException(404, f"Work order not found: {wo_id}")
    return job


def _customer_user_id(customer_id: str) -> str:
    user = next((u for u in load("users") if u.get("customer_id") == customer_id), None)
    return user["user_id"] if user else f"customer:{customer_id}"


@router.post("/jobs/{id}/request-review", operation_id="requestReview", status_code=202,
             dependencies=guard("requestReview"))
def request_review(id: str):
    """The engineer finished: tell the customer in the app and start the review deadline (decision D-023).

    No code and no text or email: the in-app notification is the whole delivery. It goes to the person who raised the
    ticket (task 304); a ticket without a creator falls back to the customer's login. Phase 0 stub: the deadline
    job (review_deadline in contracts/jobs.yaml, task 332) is not queued yet.
    """
    job = _job(id)
    hours = get_config_service().require("review.deadline_hours")
    deadline_at = (datetime.now(UTC) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    get_notifications().create(
        job["created_by_user_id"] or _customer_user_id(job["customer_id"]), "review.requested",
        "Your job is done. Please rate it and tell us if the problem is fixed.",
        {"wo_id": id, "ticket_id": job["ticket_id"], "deadline_at": deadline_at})
    return {"accepted": True, "deadline_at": deadline_at}


class Review(BaseModel):
    stars: int = Field(ge=1, le=5)
    text: str | None = None
    fixed: bool


@router.post("/jobs/{id}/review", operation_id="reviewJob")
def review_job(id: str, body: Review, claims: Claims = Depends(REVIEW_ROLES)):
    """Stars, a written review and 'Is the problem fixed?'. Yes closes the work order, no reopens it (in_progress)."""
    job = _job(id)
    if not may_review(job, claims.sub, claims.customer_id):
        raise HTTPException(403, "Only the customer who raised this ticket can review the work")
    return {**job["work_order"], "status": "closed" if body.fixed else "in_progress"}


@router.post("/jobs/{id}/fix-failed", operation_id="reportFixFailed", status_code=201,
             dependencies=guard("reportFixFailed"))
def report_fix_failed(id: str, body: dict):
    return {"reason": body.get("reason", ""), **({"actual_fix": body["actual_fix"]} if body.get("actual_fix") else {})}


# ---------------- lead ----------------
@router.get("/lead/board", operation_id="getLeadBoard", dependencies=guard("getLeadBoard"))
def get_lead_board():
    tickets = load("tickets")
    statuses = sorted({t["status"] for t in tickets})
    return {"columns": [{"status": s, "tickets": [t for t in tickets if t["status"] == s]} for s in statuses]}


@router.get("/lead/exceptions", operation_id="listLeadExceptions", dependencies=guard("listLeadExceptions"))
def list_lead_exceptions(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate([{"exception_id": "ex-1", "ticket_id": "t-1", "reason": "No engineer accepted the offer", "at": NOW}],
                    limit, cursor)
