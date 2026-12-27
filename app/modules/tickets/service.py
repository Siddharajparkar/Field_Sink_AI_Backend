"""tickets module logic. Other modules call these functions, never this module's tables.

Real lifecycle on svc.tickets, svc.work_orders, svc.ticket_events and app.approvals / app.offers.
Every move goes through the state engine (states.py, contract C4) and writes one ticket event.
Writes run as the system (RLS context role=system); the router checks who may ask.
"""
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Connection, Engine, text

from app.core import notice_context
from app.core.deps import get_config_service
from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction
from app.modules.tickets import rework, schedule, states


class NotFound(LookupError):
    pass


class Conflict(ValueError):
    pass


class OpenLimit(Conflict):
    """Too many open tickets. `ticket_id` is the open ticket for the same machine and fault, when that is the cause."""

    def __init__(self, message: str, ticket_id: str | None = None):
        super().__init__(message)
        self.ticket_id = ticket_id


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def _now() -> datetime:
    return datetime.now(UTC)


def _iso(value: datetime | None) -> str | None:
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if value else None


def _ticket_fields(row) -> dict:
    d = dict(row._mapping)
    d["created_at"] = _iso(d["created_at"])
    return d



def _ticket(row) -> dict:
    found = _ticket_fields(row)
    if getattr(row, "description", None):
        found["description"] = row.description
    return found

def _event(conn: Connection, ticket_id: str, type_: str, payload: dict | None = None, at: datetime | None = None) -> None:
    conn.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) "
                      "VALUES (:e, :t, :ty, CAST(:p AS jsonb), :at)"),
                 {"e": sortable_id("ev"),  # sorts in written order
                  "t": ticket_id, "ty": type_, "p": json.dumps(payload or {}), "at": at or _now()})


def _lock_ticket(conn: Connection, ticket_id: str):
    row = conn.execute(text("SELECT * FROM svc.tickets WHERE ticket_id = :t FOR UPDATE"), {"t": ticket_id}).first()
    if row is None:
        raise NotFound(f"Ticket not found: {ticket_id}")
    return row


def _move(conn: Connection, ticket_id: str, to: str, actor: str, payload: dict | None = None,
          at: datetime | None = None) -> str:
    row = _lock_ticket(conn, ticket_id)
    try:
        states.move(row.status, to, actor)
    except states.InvalidTransition as exc:
        raise Conflict(str(exc)) from exc
    conn.execute(text("UPDATE svc.tickets SET status = :s WHERE ticket_id = :t"), {"s": to, "t": ticket_id})
    _event(conn, ticket_id, f"status.{to}", {"from": row.status, "by": actor, **(payload or {})}, at)
    return to


# ---------------- in-app notices (tasks 117, 341) ----------------
Notify = Callable[[str, str, str], None]  # (user_id, kind, text)


def role_users(engine: Engine, role: str) -> list[str]:
    with engine.connect() as conn:
        return [r.user_id for r in conn.execute(text("SELECT user_id FROM app.users WHERE role = :r AND active ORDER BY user_id"),
                                                {"r": role})]


def _about(notify: Notify, user_id: str, kind: str, message: str, ticket_id: str | None) -> None:
    """Send one notice that carries the ticket it is about."""
    token = notice_context.ticket.set(ticket_id)
    try:
        notify(user_id, kind, message)
    finally:
        notice_context.ticket.reset(token)


def tell_role(engine: Engine, notify: Notify | None, role: str, kind: str, message: str,
              ticket_id: str | None = None) -> None:
    if notify:
        for user_id in role_users(engine, role):
            _about(notify, user_id, kind, message, ticket_id)


def tell_engineer(engine: Engine, notify: Notify | None, engineer_id: str, kind: str, message: str,
                  ticket_id: str | None = None) -> None:
    """The account of this engineer, if there is one. An engineer with no account in the app gets no in-app notice."""
    if not notify:
        return
    with engine.connect() as conn:
        user_id = conn.execute(text("SELECT user_id FROM app.users WHERE engineer_id = :e AND active "
                                    "ORDER BY user_id LIMIT 1"), {"e": engineer_id}).scalar()
    if user_id:
        _about(notify, user_id, kind, message, ticket_id)


def tell_customer(engine: Engine, notify: Notify | None, ticket_id: str, kind: str, message: str) -> None:
    if not notify:
        return
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text("SELECT u.user_id FROM svc.tickets t JOIN svc.customer_contacts c ON c.customer_id = t.customer_id "
                                "JOIN app.users u ON u.contact_id = c.contact_id AND u.active WHERE t.ticket_id = :t "
                                "ORDER BY u.user_id LIMIT 1"), {"t": ticket_id}).first()
    if row:
        _about(notify, row.user_id, kind, message, ticket_id)


# ---------------- tickets ----------------
def open_limits() -> tuple[int, int]:
    """Open tickets one machine may have for the same fault, and one customer in all (settings)."""
    config = get_config_service()
    return int(config.require("tickets.max_open_per_fault")), int(config.require("tickets.max_open_per_customer"))


def create_ticket(engine: Engine, customer_id: str, asset_id: str, summary: str, priority: str = "medium",
                  fault_id: str | None = None, description: str | None = None, raised_by: str | None = None) -> dict:
    tid = _id("t")
    per_fault, per_customer = open_limits()
    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext(:c))"), {"c": customer_id})  # two reports at once
        terminal = list(states.load_spec().terminal)
        open_ones = conn.execute(text(
            "SELECT ticket_id, asset_id, fault_id FROM svc.tickets WHERE customer_id = :c AND NOT status = ANY(:done) "
            "ORDER BY created_at"), {"c": customer_id, "done": terminal}).all()
        if len(open_ones) >= per_customer:
            raise OpenLimit(f"You already have {len(open_ones)} open tickets. Please wait for some to be closed.")
        same = [t for t in open_ones if t.asset_id == asset_id and (not fault_id or not t.fault_id or t.fault_id == fault_id)]
        if len(same) >= per_fault:
            raise OpenLimit(f"There is already an open ticket for this equipment and fault: {same[0].ticket_id}.",
                            same[0].ticket_id)
        product = conn.execute(text("SELECT m.name AS product_name, a.serial_no FROM svc.assets a "
                                    "LEFT JOIN svc.product_models m ON m.model_id = a.model_id WHERE a.asset_id = :a"),
                               {"a": asset_id}).first()
        if product and product.serial_no:  # the ticket itself says which machine it is about
            line = f"Product: {product.product_name or 'equipment'} / Serial {product.serial_no}"
            if line not in (description or ""):
                description = f"{description}\n{line}" if description else line
        conn.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, fault_id, status, priority, summary, "
                          "description) VALUES (:t, :c, :a, :f, :s, :p, :sum, :d)"),
                     {"t": tid, "c": customer_id, "a": asset_id, "f": fault_id, "s": states.load_spec().initial,
                      "p": priority, "sum": summary, "d": description or None})
        _event(conn, tid, "ticket.created", {"priority": priority, **({"raised_by": raised_by} if raised_by else {})})
        if product and product.serial_no:
            _event(conn, tid, "ticket.product", {"product_name": product.product_name, "serial_no": product.serial_no})
        return _ticket(conn.execute(text("SELECT * FROM svc.tickets WHERE ticket_id = :t"), {"t": tid}).first())


def customer_assets(engine: Engine, customer_id: str) -> list[dict]:
    """The equipment installed at this customer's sites."""
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(
            "SELECT a.asset_id, a.serial_no, a.qr_code, a.model_id, m.name AS model_name, s.address, "
            "(SELECT min(c.response_hours)::float FROM svc.contracts c WHERE c.asset_id = a.asset_id) "
            "AS response_hours FROM svc.assets a "
            "JOIN svc.sites s USING (site_id) LEFT JOIN svc.product_models m USING (model_id) "
            "WHERE s.customer_id = :c ORDER BY a.serial_no"), {"c": customer_id})]


def fault_catalogue(engine: Engine, model_ids: list[str]) -> list[dict]:
    """The fault codes of these product models, for the chat to recognise or suggest a fault (H-1, H-2)."""
    wanted = sorted({m for m in model_ids if m})
    if not wanted:
        return []
    with engine.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(text(
            "SELECT fault_id, model_id, code, coalesce(title, '') AS title, coalesce(severity, '') AS severity "
            "FROM svc.fault_codes WHERE model_id = ANY(:m) ORDER BY code"), {"m": wanted})]


def get_ticket(engine: Engine, ctx: RlsContext, ticket_id: str) -> dict:
    with rls_transaction(engine, ctx) as conn:
        row = conn.execute(text("SELECT * FROM svc.tickets WHERE ticket_id = :t"), {"t": ticket_id}).first()
    if row is None and ctx.role == "engineer" and ctx.engineer_id:
        row = _offered_ticket(engine, ticket_id, ctx.engineer_id)  # they must see what they are asked to accept
    if row is None:
        raise NotFound(f"Ticket not found: {ticket_id}")
    return _named(engine, ctx, [_ticket(row)])[0]


def _offered_ticket(engine: Engine, ticket_id: str, engineer_id: str):
    with rls_transaction(engine, RlsContext.system()) as conn:
        return conn.execute(text(
            "SELECT t.* FROM svc.tickets t JOIN svc.work_orders w USING (ticket_id) "
            "JOIN app.offers o ON o.wo_id = w.wo_id WHERE t.ticket_id = :t AND o.engineer_id = :e "
            "AND o.status = 'pending' LIMIT 1"), {"t": ticket_id, "e": engineer_id}).first()


def list_tickets(engine: Engine, ctx: RlsContext, status: str | None, priority: str | None, limit: int,
                 offset: int, on_hold: bool = False) -> tuple[list[dict], bool]:
    """on_hold: only the tickets whose job an engineer has put on hold (the service lead's On hold view)."""
    with rls_transaction(engine, ctx) as conn:
        rows = conn.execute(text(
            "SELECT * FROM svc.tickets WHERE (CAST(:s AS text) IS NULL OR status = :s) "
            "AND (CAST(:p AS text) IS NULL OR priority = :p) "
            "AND (NOT CAST(:h AS boolean) OR EXISTS (SELECT 1 FROM svc.work_orders w "
            "WHERE w.ticket_id = svc.tickets.ticket_id AND w.status = 'on_hold')) "
            "ORDER BY created_at DESC, ticket_id LIMIT :n OFFSET :o"),
            {"s": status, "p": priority, "h": on_hold, "n": limit + 1, "o": offset}).all()
    return _named(engine, ctx, [_ticket(r) for r in rows[:limit]]), len(rows) > limit


_PARTIES = (
    "SELECT t.ticket_id, c.name AS organisation, s.address AS site_address, "
    # the person who raised the ticket; for an older ticket, the customer's sign-off contact
    "COALESCE((SELECT u.name FROM svc.ticket_events e JOIN app.users u ON u.user_id = e.payload->>'raised_by' "
    "          WHERE e.ticket_id = t.ticket_id AND e.type = 'ticket.created' LIMIT 1), "
    "         (SELECT cc.name FROM svc.customer_contacts cc WHERE cc.customer_id = t.customer_id "
    "          ORDER BY cc.is_signoff DESC, cc.contact_id LIMIT 1)) AS person "
    "FROM svc.tickets t JOIN svc.customers c ON c.customer_id = t.customer_id "
    "LEFT JOIN svc.assets a ON a.asset_id = t.asset_id LEFT JOIN svc.sites s ON s.site_id = a.site_id "
    "WHERE t.ticket_id = ANY(:t)")


def parties(conn: Connection, ticket_ids: list[str]) -> dict[str, dict]:
    """For each ticket: who it is for (the person), their company, and the site (name and address), when known."""
    out: dict[str, dict] = {}
    for r in conn.execute(text(_PARTIES), {"t": ticket_ids}):
        found = {"customer_name": r.person, "customer_org": r.organisation,
                 "site_address": r.site_address}
        out[r.ticket_id] = {k: v for k, v in found.items() if v}
    return out


def _named(engine: Engine, ctx: RlsContext, tickets: list[dict]) -> list[dict]:
    """Adds engineer_name (who has accepted the job), customer_name, customer_org and the site. Staff also see who a
    job is offered to and who has not answered: an offered ticket has no engineer yet."""
    ids = [t["ticket_id"] for t in tickets]
    if not ids:
        return tickets
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text(  # only an engineer who has the job: an offer nobody accepted is not an allocation
            "SELECT w.ticket_id, e.name FROM svc.work_orders w "
            "JOIN svc.engineers e ON e.engineer_id = w.engineer_id "
            "WHERE w.ticket_id = ANY(:t) AND w.status <> 'cancelled' ORDER BY w.created_at"), {"t": ids}).all()
    names = {r.ticket_id: r.name for r in rows}
    asked: dict[str, list[str]] = {}
    if ctx.role != "customer":  # who has been offered the job and not answered: several in a first-come offer
        with rls_transaction(engine, RlsContext.system()) as conn:
            for r in conn.execute(text(
                    "SELECT w.ticket_id, e.name FROM app.offers o JOIN svc.work_orders w ON w.wo_id = o.wo_id "
                    "JOIN svc.engineers e ON e.engineer_id = o.engineer_id "
                    "WHERE o.status = 'pending' AND w.ticket_id = ANY(:t) ORDER BY o.created_at, e.name"), {"t": ids}):
                asked.setdefault(r.ticket_id, []).append(r.name)
    with rls_transaction(engine, RlsContext.system()) as conn:
        product = {r.ticket_id: r for r in conn.execute(text(
            "SELECT t.ticket_id, m.name AS product_name, a.serial_no FROM svc.tickets t "
            "JOIN svc.assets a ON a.asset_id = t.asset_id LEFT JOIN svc.product_models m ON m.model_id = a.model_id "
            "WHERE t.ticket_id = ANY(:t)"), {"t": ids})}
        who = parties(conn, ids)
        closed = {r.ticket_id: r.at for r in conn.execute(text(  # the latest real close, never a reopen
            "SELECT ticket_id, max(at) AS at FROM svc.ticket_events WHERE ticket_id = ANY(:t) AND type = 'status.closed' "
            "GROUP BY ticket_id"), {"t": ids})}
        held = {r.ticket_id: r for r in conn.execute(text(
            "SELECT w.ticket_id, w.hold_category, w.hold_reason, w.held_at, e.name FROM svc.work_orders w "
            "LEFT JOIN svc.engineers e ON e.engineer_id = w.engineer_id "
            "WHERE w.status = 'on_hold' AND w.ticket_id = ANY(:t)"), {"t": ids})} if ctx.role != "customer" else {}
    out = []
    for t in tickets:
        tid = t["ticket_id"]
        extra: dict = {}
        if tid in names:
            extra["engineer_name"] = names[tid]
        extra |= who.get(tid, {})
        if asked.get(tid) and tid not in names:  # waiting for an answer: who was asked (several in a first-come offer)
            extra["offered_to"] = asked[tid]
        if tid in product and product[tid].serial_no:
            extra |= {"product_name": product[tid].product_name or "Equipment", "serial_no": product[tid].serial_no}
        if t.get("status") == "closed" and tid in closed:
            extra["closed_at"] = _iso(closed[tid])
        if tid in held:
            h = held[tid]
            extra["hold"] = {"category": h.hold_category, "reason": h.hold_reason, "since": _iso(h.held_at),
                             "engineer_name": h.name}
        out.append({**t, **extra})
    return out


_TIMELINE = ("SELECT event_id, ticket_id, type, payload, at FROM svc.ticket_events WHERE ticket_id = :t "
             "ORDER BY at, event_id LIMIT :n OFFSET :o")
_STAFF_TIMELINE = _TIMELINE
# what is noted about proof and repeats is for staff, not for the customer
_CUSTOMER_TIMELINE = ("SELECT event_id, ticket_id, type, CASE WHEN type LIKE 'offer.%' OR type IN ('status.escalated', "
                      "'status.offered', 'job.on_hold') THEN '{}'::jsonb ELSE payload END AS payload, at FROM svc.ticket_events "
                      "WHERE ticket_id = :t "
                      "AND type NOT IN ('proof.flag', 'repeat_fault', 'triage.evidence', 'notes.replaced', 'estimate.parts') "
                      "ORDER BY at, event_id LIMIT :n OFFSET :o")
# Task 118: ticket events, agent runs, chat and data changes in one list, for the lead only.
_LEAD_TIMELINE = """
SELECT event_id, ticket_id, type, payload, at FROM svc.ticket_events WHERE ticket_id = :t
UNION ALL
SELECT r.run_id, :t, 'agent.' || r.graph, jsonb_build_object('status', r.status, 'summary',
       (SELECT string_agg(s.node, ' > ' ORDER BY s.created_at) FROM app.agent_steps s WHERE s.run_id = r.run_id)),
       r.started_at FROM app.agent_runs r WHERE r.ticket_id = :t
UNION ALL
SELECT m.message_id, :t, 'chat.' || m.role, jsonb_build_object('note', m.text), m.created_at
  FROM app.chat_messages m JOIN app.chat_threads h ON h.thread_id = m.thread_id WHERE h.ticket_id = :t
UNION ALL
SELECT a.audit_id, :t, a.action, jsonb_build_object('by', a.actor, 'note', a.entity), a.at FROM app.audit_log a
 WHERE a.action NOT LIKE 'change.%' AND (a.entity = :t OR a.entity IN (SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t)
    OR a.entity IN (SELECT approval_id FROM app.approvals WHERE ticket_id = :t))
ORDER BY 5, 1 LIMIT :n OFFSET :o
"""


def timeline(engine: Engine, ctx: RlsContext, ticket_id: str, limit: int, offset: int) -> tuple[list[dict], bool]:
    get_ticket(engine, ctx, ticket_id)  # the caller must be allowed to see the ticket
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text(_LEAD_TIMELINE if ctx.role in ("lead", "admin") else _STAFF_TIMELINE if ctx.role != "customer"
                                 else _CUSTOMER_TIMELINE),
                            {"t": ticket_id, "n": limit + 1, "o": offset}).all()
    items = [{**dict(r._mapping), "at": _iso(r.at), "payload": r.payload or {}} for r in rows[:limit]]
    return items, len(rows) > limit


def board(engine: Engine, ctx: RlsContext) -> dict:
    items, _ = list_tickets(engine, ctx, None, None, 100, 0)
    names = [s["name"] for s in states.load_spec_raw()["states"]]
    return {"columns": [{"status": n, "tickets": [t for t in items if t["status"] == n]} for n in names
                        if any(t["status"] == n for t in items)]}


# ---------------- triage and cost routing (tasks 177, 175b) ----------------
def triage(engine: Engine, ticket_id: str, fault_id: str | None = None, priority: str | None = None) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        _move(conn, ticket_id, "triaged", "system")
        if fault_id or priority:
            conn.execute(text("UPDATE svc.tickets SET fault_id = COALESCE(:f, fault_id), priority = COALESCE(:p, priority) "
                              "WHERE ticket_id = :t"), {"f": fault_id, "p": priority, "t": ticket_id})
        return _ticket(conn.execute(text("SELECT * FROM svc.tickets WHERE ticket_id = :t"), {"t": ticket_id}).first())


def triage_context(engine: Engine, ticket_id: str) -> dict:
    """Everything the Triage agent needs: the ticket and the known faults of its machine."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        ticket = conn.execute(text("SELECT * FROM svc.tickets WHERE ticket_id = :t"), {"t": ticket_id}).first()
        if ticket is None:
            raise NotFound(f"Ticket not found: {ticket_id}")
        has_wo = conn.execute(text("SELECT 1 FROM svc.work_orders WHERE ticket_id = :t"), {"t": ticket_id}).first()
        faults = [dict(r._mapping) for r in conn.execute(text(
            "SELECT f.fault_id, f.code, f.title, f.severity FROM svc.fault_codes f "
            "JOIN svc.assets a USING (model_id) WHERE a.asset_id = :a ORDER BY f.code"), {"a": ticket.asset_id})]
        for fault in faults:
            key = {"f": fault["fault_id"]}
            fault["hours"] = [float(r.typical_hours) for r in conn.execute(text(
                "SELECT typical_hours FROM svc.root_causes WHERE fault_id = :f AND typical_hours IS NOT NULL"), key)]
            fault["causes"] = [r.description[:120] for r in conn.execute(text(
                "SELECT description FROM svc.root_causes WHERE fault_id = :f AND description IS NOT NULL "
                "ORDER BY root_cause_id LIMIT 3"), key)]
            fault["parts"] = [{"part_no": r.part_no, "name": r.name, "qty": r.qty,
                               "unit_cost": None if r.unit_cost is None else float(r.unit_cost)}
                              for r in conn.execute(text(
                                  "SELECT p.part_no, p.name, p.unit_cost, 1 AS qty FROM svc.fault_parts fp "  # no quantity column
                                  ""
                                  "JOIN svc.parts p USING (part_id) WHERE fp.fault_id = :f ORDER BY p.part_no"), key)]
        rate = conn.execute(text("SELECT m.labour_rate_inr_per_hour FROM svc.assets a JOIN svc.product_models m "
                                 "USING (model_id) WHERE a.asset_id = :a"), {"a": ticket.asset_id}).scalar()
        model = conn.execute(text("SELECT model_id FROM svc.assets WHERE asset_id = :a"),
                             {"a": ticket.asset_id}).scalar()
        photos = conn.execute(text(
            "SELECT concat_ws(' ', extracted_code, caption) FROM app.uploads WHERE ticket_id = :t "
            "AND status IN ('accepted', 'verified') ORDER BY created_at"), {"t": ticket_id}).scalars().all()
        return {"ticket": _ticket(ticket), "has_work_order": bool(has_wo), "faults": faults, "model_id": model,
                "photo_words": [w for w in photos if w],  # the photo words of the readings are added by triage
                "labour_rate": None if rate is None else float(rate)}


def send_to_lead(engine: Engine, ticket_id: str, reason: str, notify: Notify | None = None) -> None:
    with rls_transaction(engine, RlsContext.system()) as conn:
        _move(conn, ticket_id, "escalated", "system", {"reason": reason})
    tell_role(engine, notify, "lead", "escalation", f"Ticket {ticket_id} needs your review: {reason}.", ticket_id)


def dispatch_approved(engine: Engine, ticket_id: str, expiry_minutes: int | None = None, notify: Notify | None = None,
                      assign: "Assign | None" = None) -> None:
    """After the lead approved the cost: offer the job."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        _move(conn, ticket_id, "offered", "system")
    _next(engine, ticket_id, assign, expiry_minutes, _now(), notify)


def approval_due(priority: str, minutes_by_priority: dict, now: datetime | None = None) -> datetime:
    """Due time by priority from config `approval.timer_minutes_by_priority`; critical has the fastest lane."""
    minutes = minutes_by_priority.get(priority) or minutes_by_priority.get("medium") or max(minutes_by_priority.values())
    return (now or _now()) + timedelta(minutes=minutes)


def route_by_cost(engine: Engine, ticket_id: str, est_cost: float, est_hours: float | None, threshold: float,
                  minutes_by_priority: dict, now: datetime | None = None, notify: Notify | None = None,
                  parts: list[dict] | None = None, again: dict | None = None) -> dict:
    """Under the threshold: create the work order and offer it. At or over: draft work order plus an approval.
    `again` (rework_id, round, from_wo_id, brief) makes the work order the next round of a reopened ticket."""
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        ticket = _lock_ticket(conn, ticket_id)
        wo_id = _id("wo")
        needs_approval = est_cost >= threshold
        conn.execute(text("INSERT INTO svc.work_orders (wo_id, ticket_id, status, est_cost, est_hours, round, "
                          "reopened_from_wo_id) VALUES (:w, :t, :s, :c, :h, :n, :from)"),
                     {"w": wo_id, "t": ticket_id, "s": "draft" if needs_approval else "open", "c": est_cost, "h": est_hours,
                      "n": (again or {}).get("round", 1), "from": (again or {}).get("from_wo_id")})
        if again:
            rework.link(conn, again["rework_id"], wo_id, again["brief"])
        if parts:  # the parts the estimate counted: the engineer's visit pack lists them (not "parts used": that comes later)
            _event(conn, ticket_id, "estimate.parts", {"wo_id": wo_id, "parts": parts}, now)
        if not needs_approval:
            _move(conn, ticket_id, "offered", "system", {"wo_id": wo_id}, now)
            return {"wo_id": wo_id, "approval_id": None, "status": "offered"}
        approval_id = _id("ap")
        conn.execute(text("INSERT INTO app.approvals (approval_id, ticket_id, kind, status, est_cost, due_at) "
                          "VALUES (:a, :t, 'cost', 'pending', :c, :d)"),
                     {"a": approval_id, "t": ticket_id, "c": est_cost,
                      "d": approval_due(ticket.priority or "medium", minutes_by_priority, now)})
        _move(conn, ticket_id, "awaiting_approval", "system", {"wo_id": wo_id, "approval_id": approval_id}, now)
    tell_role(engine, notify, "lead", "approval_needed", f"A job needs your approval (estimate {est_cost:.2f}).", ticket_id)
    return {"wo_id": wo_id, "approval_id": approval_id, "status": "awaiting_approval"}


# ---------------- approvals (task 144) ----------------
def _approval(row) -> dict:
    d = dict(row._mapping)
    d["est_cost"] = float(d["est_cost"]) if d["est_cost"] is not None else None
    d["due_at"] = _iso(d["due_at"])
    return {k: d[k] for k in ("approval_id", "ticket_id", "kind", "status", "est_cost", "due_at")}


def list_approvals(engine: Engine, status: str | None, limit: int, offset: int) -> tuple[list[dict], bool]:
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT * FROM app.approvals WHERE (CAST(:s AS text) IS NULL OR status = :s) "
            "ORDER BY due_at NULLS LAST, approval_id LIMIT :n OFFSET :o"), {"s": status, "n": limit + 1, "o": offset}).all()
    return [_approval(r) for r in rows[:limit]], len(rows) > limit


def decide_approval(engine: Engine, approval_id: str, decision: str, note: str | None, user_id: str,
                    now: datetime | None = None) -> dict:
    if decision not in ("approve", "reject", "hold"):
        raise Conflict("decision must be approve, reject or hold")
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text("SELECT * FROM app.approvals WHERE approval_id = :a FOR UPDATE"), {"a": approval_id}).first()
        if row is None:
            raise NotFound(f"Approval not found: {approval_id}")
        if row.status != "pending":
            raise Conflict(f"Approval is already {row.status}")
        if decision == "hold":  # stays pending with no due time: it does not escalate until the lead decides
            conn.execute(text("UPDATE app.approvals SET due_at = NULL, note = :n WHERE approval_id = :a"),
                         {"n": note, "a": approval_id})
            _event(conn, row.ticket_id, "approval.on_hold", {"approval_id": approval_id, "note": note}, now)
            return _approval(conn.execute(text("SELECT * FROM app.approvals WHERE approval_id = :a"),
                                          {"a": approval_id}).first())
        new_status = "approved" if decision == "approve" else "rejected"
        _move(conn, row.ticket_id, "approved" if decision == "approve" else "cancelled", "lead",
              {"approval_id": approval_id, "note": note}, now)
        conn.execute(text("UPDATE app.approvals SET status = :s, decided_by = :u, decided_at = :at, note = :n "
                          "WHERE approval_id = :a"), {"s": new_status, "u": user_id, "at": now, "n": note, "a": approval_id})
        if decision == "approve":
            conn.execute(text("UPDATE svc.work_orders SET status = 'open' WHERE ticket_id = :t AND status = 'draft'"),
                         {"t": row.ticket_id})
        return _approval(conn.execute(text("SELECT * FROM app.approvals WHERE approval_id = :a"), {"a": approval_id}).first())


def escalate_overdue_approvals(engine: Engine, now: datetime | None = None, notify: Notify | None = None) -> list[str]:
    """Task 176b: a pending approval past its due time moves its ticket to escalated. Returns the ticket ids."""
    now = now or _now()
    out: list[str] = []
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text("SELECT approval_id, ticket_id FROM app.approvals WHERE status = 'pending' "
                                 "AND due_at IS NOT NULL AND due_at <= :n FOR UPDATE"), {"n": now}).all()
        for r in rows:
            _move(conn, r.ticket_id, "escalated", "system", {"reason": "approval overdue", "approval_id": r.approval_id}, now)
            conn.execute(text("UPDATE app.approvals SET status = 'overdue' WHERE approval_id = :a"), {"a": r.approval_id})
            out.append(r.ticket_id)
    for overdue in out:
        tell_role(engine, notify, "lead", "escalation", "An approval is overdue. The ticket needs your attention.", overdue)
    return out


def approve_escalated(engine: Engine, ticket_id: str, to: str = "offered") -> None:
    """The lead picks up an escalated ticket: back to offered (or approved)."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        _move(conn, ticket_id, to, "lead", {"reason": "lead took over"})


def lead_dispatch(engine: Engine, ticket_id: str, expiry_minutes: int | None = None, notify: Notify | None = None,
                  assign: "Assign | None" = None) -> dict:
    """The lead sends an escalated ticket to an engineer (the agent could not decide, or nobody accepted).

    A fresh work order, so the offers start again. The fault may still be unknown: the engineer finds it on site
    and can name the code to FIXORA."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        ticket = _lock_ticket(conn, ticket_id)
        if ticket.status != "escalated":
            raise Conflict("Only an escalated ticket can be sent to an engineer this way")
        if conn.execute(text("SELECT 1 FROM app.approvals WHERE ticket_id = :t AND status = 'pending'"),
                        {"t": ticket_id}).first():
            raise Conflict("This ticket has an approval waiting. Decide it in Approvals first")
        conn.execute(text("UPDATE app.offers SET status = 'expired' WHERE status = 'pending' AND wo_id IN "
                          "(SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t)"), {"t": ticket_id})
        conn.execute(text("UPDATE svc.work_orders SET status = 'cancelled' WHERE ticket_id = :t "
                          "AND status IN ('open', 'draft')"), {"t": ticket_id})
        conn.execute(text("INSERT INTO svc.work_orders (wo_id, ticket_id, status) VALUES (:w, :t, 'open')"),
                     {"w": _id("wo"), "t": ticket_id})
        _move(conn, ticket_id, "offered", "lead", {"reason": "lead sent it to an engineer"})
    _next(engine, ticket_id, assign, expiry_minutes, _now(), notify)  # escalates again if nobody is eligible
    return get_ticket(engine, RlsContext.system(), ticket_id)


# ---------------- choosing an engineer (task 176) ----------------
@dataclass(frozen=True)
class Candidate:
    engineer_id: str
    certified: bool
    distance_km: float
    open_jobs: int
    start: datetime | None = None  # the free slot the job would be booked into
    experience: int = 0  # jobs of this fault the engineer has already closed
    declined: int = 0  # offers declined or jobs handed back in the last 30 days
    expired: int = 0  # offers left unanswered in the last 30 days


def _km(lat1, lon1, lat2, lon2) -> float:
    from math import asin, cos, radians, sin, sqrt
    a = sin(radians(lat2 - lat1) / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1) / 2) ** 2
    return 12742 * asin(sqrt(a))


def candidates_for(conn: Connection, ticket_id: str, today: datetime | None = None,
                   wo_id: str | None = None) -> list[Candidate]:
    """Engineers with a free slot long enough in the next days, with whether they hold the certificates."""
    today = today or _now()
    cfg = schedule.rules()
    site = conn.execute(text(
        "SELECT s.lat, s.lon, a.model_id, t.fault_id FROM svc.tickets t JOIN svc.assets a ON a.asset_id = t.asset_id "
        "LEFT JOIN svc.sites s ON s.site_id = a.site_id WHERE t.ticket_id = :t"), {"t": ticket_id}).first()
    if site is None:
        raise NotFound(f"Ticket not found: {ticket_id}")
    rows = conn.execute(text(
        "SELECT e.engineer_id, d.lat, d.lon, k.cert_expires_on, "
        "(SELECT count(*) FROM svc.work_orders w WHERE w.engineer_id = e.engineer_id "
        " AND w.status NOT IN ('closed','cancelled','reworked')) AS open_jobs, "
        "(SELECT count(*) FROM svc.work_orders w2 JOIN svc.tickets t2 ON t2.ticket_id = w2.ticket_id "
        " WHERE w2.engineer_id = e.engineer_id AND w2.status = 'closed' AND t2.fault_id = :f) AS experience, "
        "(SELECT count(*) FROM app.offers o WHERE o.engineer_id = e.engineer_id "
        " AND o.status IN ('rejected', 'handed_back') AND o.ended_at > :since) AS declined, "
        "(SELECT count(*) FROM app.offers o2 WHERE o2.engineer_id = e.engineer_id "
        " AND o2.status = 'expired' AND o2.ended_at > :since) AS expired "
        "FROM svc.engineers e LEFT JOIN svc.depots d ON d.depot_id = e.depot_id "
        "LEFT JOIN svc.engineer_skills k ON k.engineer_id = e.engineer_id AND k.model_id = :m"),
        {"m": site.model_id, "f": site.fault_id, "since": today - timedelta(days=30)}).all()
    hours = conn.execute(text("SELECT est_hours FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).scalar()
    hours = float(hours or cfg.default_job_hours)
    now = today.astimezone(cfg.zone)
    days = [now.date() + timedelta(days=n) for n in range(cfg.days_ahead + 1)]
    roster = schedule.rosters(conn, days[0], days[-1], cfg)
    taken = schedule.booked(conn, wo_id, cfg)
    needed = schedule.required_certificates(conn, site.fault_id)
    held = schedule.held_certificates(conn)
    out = []
    for r in rows:
        start = schedule.first_free(schedule.windows_for(roster.get(r.engineer_id, []), days, cfg),
                                    taken.get(r.engineer_id, []), hours, now)
        if start is None:
            continue
        day = start.date()
        certified = (r.cert_expires_on is not None and r.cert_expires_on >= day
                     and all(held.get(r.engineer_id, {}).get(code, date.min) >= day for code in needed))
        near = _km(site.lat, site.lon, r.lat, r.lon) if None not in (site.lat, site.lon, r.lat, r.lon) else 1e6
        out.append(Candidate(r.engineer_id, certified, near, int(r.open_jobs), start, int(r.experience),
                             int(r.declined), int(r.expired)))
    return out


# ---------------- offers and reassignment (task 323, B1) ----------------
Choose = Callable[[Engine, str, list[dict]], tuple[str | None, str]]  # (engine, ticket_id, candidates) -> (id, why)
Assign = Callable[[str], None]  # (ticket_id): find the next engineer, now or through the job queue


def _offer(row) -> dict:
    d = dict(row._mapping)
    return {"offer_id": d["offer_id"], "wo_id": d["wo_id"], "engineer_id": d["engineer_id"], "status": d["status"],
            "expires_at": _iso(d["expires_at"]), "mode": d.get("mode") or "ranked"}


def offer_minutes(priority: str | None) -> int:
    """How long an offer stays open (setting offer.expiry_minutes_by_priority)."""
    by_priority = get_config_service().require("offer.expiry_minutes_by_priority")
    return int(by_priority.get(priority or "medium") or by_priority["medium"])


def decline_categories() -> list[str]:
    return list(get_config_service().require("decline.categories"))


def _choose(engine: Engine, ticket_id: str, candidates: list[dict]) -> tuple[str | None, str]:
    from app.modules.agents import (
        dispatch,  # the assignment model; imported late, agents use this service
    )

    return dispatch.choose(engine, ticket_id, candidates)


def _for_model(c: Candidate) -> dict:
    return {"engineer_id": c.engineer_id, "free_from": c.start.isoformat() if c.start else None,
            "distance_km": None if c.distance_km >= 1e6 else round(c.distance_km, 1), "open_jobs": c.open_jobs,
            "same_fault_jobs": c.experience, "declined_recently": c.declined, "expired_recently": c.expired}


def _pending(conn: Connection, wo_id: str):
    return conn.execute(text("SELECT * FROM app.offers WHERE wo_id = :w AND status = 'pending'"),
                        {"w": wo_id}).first()


def _open_order(conn: Connection, ticket_id: str) -> str:
    wo = conn.execute(text("SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t AND status = 'open' "
                           "ORDER BY created_at DESC LIMIT 1"), {"t": ticket_id}).scalar()
    if wo is None:
        raise Conflict("No open work order to offer")
    return wo


def _put_offer(conn: Connection, ticket_id: str, wo_id: str, chosen: Candidate, why: str, minutes: int,
               now: datetime, mode: str = "ranked") -> dict:
    if mode == "ranked":  # a first-come offer books nothing: the slot is the accepting engineer's own, found at accept
        conn.execute(text("UPDATE svc.work_orders SET scheduled_at = :s WHERE wo_id = :w"), {"s": chosen.start, "w": wo_id})
    oid = _id("of")
    conn.execute(text("INSERT INTO app.offers (offer_id, wo_id, engineer_id, status, expires_at, chosen_why, mode) "
                      "VALUES (:o, :w, :e, 'pending', :x, :why, :m)"),
                 {"o": oid, "w": wo_id, "e": chosen.engineer_id, "x": now + timedelta(minutes=minutes), "why": why,
                  "m": mode})
    facts = {"day": chosen.start.date().isoformat(), "same_fault_jobs": chosen.experience,
             "open_jobs": chosen.open_jobs, "distance_km": round(chosen.distance_km, 1)}
    _event(conn, ticket_id, "offer.sent", {"offer_id": oid, "engineer_id": chosen.engineer_id, "why": facts,
                                           "chosen_because": why}, now)
    return _offer(conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o"), {"o": oid}).first())


def _offer_notice(engine: Engine, notify: Notify | None, ticket_id: str, offer: dict) -> None:
    # the engineer must not have to find the offer by looking: it runs out
    if offer.get("mode") == "fcfs":
        message = (f"A new job is open to every qualified engineer (ticket {ticket_id}). The first to accept gets it; "
                   "it disappears for the others.")
    else:
        message = f"A new job is offered to you (ticket {ticket_id}). Accept or decline before the offer runs out."
    tell_engineer(engine, notify, offer["engineer_id"], "job_assigned", message, ticket_id)


def first_offer_mode() -> str:
    """fcfs: a new job goes to every qualified engineer, first to accept gets it. ranked: the model picks one."""
    chosen = str(get_config_service().require("assignment.first_offer"))
    if chosen not in ("fcfs", "ranked"):  # a typo must never switch the new way off by accident
        raise Conflict("assignment.first_offer must be fcfs or ranked")
    return chosen


def make_offer(engine: Engine, ticket_id: str, expiry_minutes: int | None = None, now: datetime | None = None,
               notify: Notify | None = None, choose: Choose | None = None) -> dict | None:
    """Offer the open work order to the engineer the assignment model chooses among those who are certified, free and
    have not had it yet. One pending offer at most: called again while one is open, it returns that one. None means
    the ticket went to the lead (nobody eligible, too many attempts, or the model left it to a person)."""
    now = now or _now()
    choose = choose or _choose
    cfg = schedule.rules()
    reason = "no engineer could be offered the job"
    for _ in range(3):  # the choice is made outside the booking lock, so it is checked again before it is saved
        with rls_transaction(engine, RlsContext.system()) as conn:
            wo_id = _open_order(conn, ticket_id)
            if current := _pending(conn, wo_id):
                return _offer(current)
            history = conn.execute(text("SELECT engineer_id, status, mode, reason FROM app.offers WHERE wo_id = :w"),
                                   {"w": wo_id}).all()
            tried = {r.engineer_id for r in history}
            had_wave = any(r.mode == "fcfs" for r in history)
            # after a first-come wave, an engineer who only let it run out may still be chosen again; one who said no may not
            blocked = {r.engineer_id for r in history
                       if r.mode != "fcfs" or r.status in ("rejected", "handed_back", "accepted")
                       or (r.status == "withdrawn" and r.reason != TAKEN)}  # too late for a first-come job: still willing
            attempts = sum(1 for r in history if r.mode != "fcfs") + (1 if had_wave else 0)
            priority = conn.execute(text("SELECT priority FROM svc.tickets WHERE ticket_id = :t"),
                                    {"t": ticket_id}).scalar()
            eligible = [c for c in candidates_for(conn, ticket_id, now, wo_id)
                        if c.certified and c.engineer_id not in blocked]
        if attempts >= cfg.max_offers:
            reason = "no engineer accepted"
            break
        if not eligible:
            reason = "no engineer accepted" if tried else "no qualified engineer is free"
            break
        if not history and len(eligible) > 1 and first_offer_mode() == "fcfs":
            offers = _broadcast(engine, ticket_id, wo_id, [c.engineer_id for c in eligible], expiry_minutes, priority, now)
            if offers is None:
                continue  # the picture changed while we looked: look again
            for offer in offers:
                _offer_notice(engine, notify, ticket_id, offer)
            if priority == "critical" and not schedule.on_shift_hours(now, cfg):
                tell_role(engine, notify, "lead", "escalation",
                          f"Critical job outside working hours: ticket {ticket_id} is open to {len(offers)} engineers.", ticket_id)
            return offers[0]
        engineer_id, why = choose(engine, ticket_id, [_for_model(c) for c in eligible])
        if engineer_id is None:
            reason = why or "the assignment model left it to the lead"
            break
        with rls_transaction(engine, RlsContext.system()) as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('fieldserve-booking'))"))  # no slot booked twice
            if current := _pending(conn, wo_id):
                return _offer(current)
            still = {c.engineer_id: c for c in candidates_for(conn, ticket_id, now, wo_id) if c.certified}
            if engineer_id not in still:
                continue
            minutes = expiry_minutes or offer_minutes(priority)
            offer = _put_offer(conn, ticket_id, wo_id, still[engineer_id], why, minutes, now)
        _offer_notice(engine, notify, ticket_id, offer)
        if priority == "critical" and not schedule.on_shift_hours(now, cfg):  # offered all the same; the lead knows
            tell_role(engine, notify, "lead", "escalation",
                      f"Critical job outside working hours: ticket {ticket_id} is offered to {offer['engineer_id']}.", ticket_id)
        return offer
    with rls_transaction(engine, RlsContext.system()) as conn:
        if current := _pending(conn, _open_order(conn, ticket_id)):
            return _offer(current)
        if _lock_ticket(conn, ticket_id).status != "escalated":
            _move(conn, ticket_id, "escalated", "system", {"reason": reason}, now)
    tell_role(engine, notify, "lead", "escalation", f"A job needs your attention: {reason}.", ticket_id)
    return None


def _broadcast(engine: Engine, ticket_id: str, wo_id: str, engineer_ids: list[str], expiry_minutes: int | None,
               priority: str | None, now: datetime) -> list[dict] | None:
    """First come, first served: one pending offer for each qualified engineer who is free. None if nobody is left."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('fieldserve-booking'))"))
        if current := _pending(conn, wo_id):
            return [_offer(current)]
        still = {c.engineer_id: c for c in candidates_for(conn, ticket_id, now, wo_id) if c.certified}
        chosen = [still[e] for e in engineer_ids if e in still]
        if len(chosen) < 2:
            return None
        minutes = expiry_minutes or offer_minutes(priority)
        why = "Sent to every qualified engineer who is free: the first to accept gets the job."
        offers = [_put_offer(conn, ticket_id, wo_id, c, why, minutes, now, "fcfs") for c in chosen]
        _event(conn, ticket_id, "offer.broadcast", {"engineer_ids": [c.engineer_id for c in chosen],
                                                    "expires_in_minutes": minutes}, now)
    return offers


def _offer_ticket(conn: Connection, offer) -> str:
    return conn.execute(text("SELECT ticket_id FROM svc.work_orders WHERE wo_id = :w"), {"w": offer.wo_id}).scalar_one()


def accept_offer(engine: Engine, offer_id: str, engineer_id: str, now: datetime | None = None,
                 notify: Notify | None = None) -> dict:
    now = now or _now()
    taken: list[str] = []
    with rls_transaction(engine, RlsContext.system()) as conn:
        first = conn.execute(text("SELECT wo_id, engineer_id FROM app.offers WHERE offer_id = :o"), {"o": offer_id}).first()
        if first is None:
            raise NotFound(f"Offer not found: {offer_id}")
        if first.engineer_id != engineer_id:
            raise Conflict("This offer is for another engineer")
        # the work order is locked first by everyone, so engineers who accept at the same moment queue up here
        conn.execute(text("SELECT wo_id FROM svc.work_orders WHERE wo_id = :w FOR UPDATE"), {"w": first.wo_id})
        offer = conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o FOR UPDATE"), {"o": offer_id}).first()
        if offer.status == "withdrawn" and offer.reason == TAKEN:
            raise Conflict("This job was already taken by another engineer")
        if offer.status != "pending" or (offer.expires_at and offer.expires_at <= now):
            raise Conflict(f"Offer is {offer.status if offer.status != 'pending' else 'expired'}")
        tid = _offer_ticket(conn, offer)
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('fieldserve-booking'))"))
        # the slot proposed with the offer may have passed or been taken: find the engineer's next free one
        mine = [c for c in candidates_for(conn, tid, now, offer.wo_id) if c.engineer_id == engineer_id]
        if not mine:
            raise Conflict("You have no free time for this job in the coming days")
        conn.execute(text("UPDATE svc.work_orders SET scheduled_at = :s WHERE wo_id = :w"),
                     {"s": mine[0].start, "w": offer.wo_id})
        conn.execute(text("UPDATE app.offers SET status = 'accepted', ended_at = :n WHERE offer_id = :o"),
                     {"o": offer_id, "n": now})
        taken = list(conn.execute(text(  # the same job offered to others (first come, first served): it is gone for them
            "UPDATE app.offers SET status = 'withdrawn', reason = :r, ended_at = :n "
            "WHERE wo_id = :w AND status = 'pending' AND offer_id <> :o RETURNING engineer_id"),
            {"r": TAKEN, "n": now, "w": offer.wo_id, "o": offer_id}).scalars())
        if taken:
            _event(conn, tid, "offer.taken", {"offer_id": offer_id, "engineer_id": engineer_id, "others": taken}, now)
        conn.execute(text("UPDATE svc.work_orders SET engineer_id = :e, status = 'assigned' WHERE wo_id = :w"),
                     {"e": engineer_id, "w": offer.wo_id})
        _move(conn, tid, "assigned", "engineer", {"offer_id": offer_id, "engineer_id": engineer_id}, now)
        _move(conn, tid, "scheduled", "system", {"wo_id": offer.wo_id}, now)
        conn.execute(text("UPDATE svc.work_orders SET status = 'scheduled' WHERE wo_id = :w"), {"w": offer.wo_id})
        result = _offer(conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o"), {"o": offer_id}).first())
    for other in taken:
        tell_engineer(engine, notify, other, "job_taken",
                      f"Ticket {tid} was taken by another engineer. It is no longer open to you.", tid)
    tell_customer(engine, notify, tid, "job_assigned", "An engineer has accepted your job.")
    return result


TAKEN = "taken by another engineer"  # why a first-come offer was withdrawn from the engineers who were too late


def _checked(category: str | None, reason: str | None) -> tuple[str, str]:
    category, reason = (category or "other").strip(), (reason or "").strip()
    if category not in decline_categories():
        raise Conflict("Unknown category. Use one of: " + ", ".join(decline_categories()))
    if not reason:
        raise Conflict("A reason is required")
    return category, reason[:500]


def _next(engine: Engine, ticket_id: str, assign: Assign | None, expiry_minutes: int | None, now: datetime,
          notify: Notify | None) -> None:
    if assign:
        assign(ticket_id)
    else:
        make_offer(engine, ticket_id, expiry_minutes, now, notify)


def reject_offer(engine: Engine, offer_id: str, engineer_id: str, reason: str | None,
                 expiry_minutes: int | None = None, now: datetime | None = None, notify: Notify | None = None,
                 category: str | None = None, assign: Assign | None = None) -> dict:
    now = now or _now()
    category, reason = _checked(category, reason)
    with rls_transaction(engine, RlsContext.system()) as conn:
        offer = conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o FOR UPDATE"), {"o": offer_id}).first()
        if offer is None:
            raise NotFound(f"Offer not found: {offer_id}")
        if offer.engineer_id != engineer_id:
            raise Conflict("This offer is for another engineer")
        if offer.status != "pending":
            raise Conflict(f"Offer is {offer.status}")
        tid = _offer_ticket(conn, offer)
        conn.execute(text("UPDATE app.offers SET status = 'rejected', category = :c, reason = :r, ended_at = :n "
                          "WHERE offer_id = :o"), {"o": offer_id, "c": category, "r": reason, "n": now})
        _event(conn, tid, "offer.rejected", {"offer_id": offer_id, "category": category, "reason": reason}, now)
        result = _offer(conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o"), {"o": offer_id}).first())
    tell_role(engine, notify, "lead", "escalation",
              f"Engineer {engineer_id} declined ticket {tid} ({category}): {reason[:200]}", tid)
    _next(engine, tid, assign, expiry_minutes, now, notify)
    return result


def expire_offers(engine: Engine, expiry_minutes: int | None = None, now: datetime | None = None,
                  notify: Notify | None = None, assign: Assign | None = None) -> int:
    """Offers nobody answered in time (offer.expiry_minutes_by_priority) go to another engineer."""
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text("SELECT * FROM app.offers WHERE status = 'pending' AND expires_at <= :n "
                                 "FOR UPDATE SKIP LOCKED"), {"n": now}).all()
        gone = []
        for o in rows:
            conn.execute(text("UPDATE app.offers SET status = 'expired', ended_at = :n WHERE offer_id = :o"),
                         {"o": o.offer_id, "n": now})
            tid = _offer_ticket(conn, o)
            _event(conn, tid, "offer.expired", {"offer_id": o.offer_id}, now)
            gone.append((tid, o.engineer_id))
    for tid, engineer_id in gone:
        tell_engineer(engine, notify, engineer_id, "job_assigned",
                      f"The offer for ticket {tid} ran out and goes to another engineer.", tid)
        tell_role(engine, notify, "lead", "escalation", f"Engineer {engineer_id} did not answer the offer for {tid}.", tid)
        _next(engine, tid, assign, expiry_minutes, now, notify)
    return len(gone)


def remind_offers(engine: Engine, minutes_before: int, now: datetime | None = None,
                  notify: Notify | None = None) -> int:
    """One reminder for each offer that runs out soon (offer.reminder_minutes_before; 0 sends none)."""
    if minutes_before <= 0:
        return 0
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text(
            "UPDATE app.offers SET reminded_at = :n WHERE status = 'pending' AND reminded_at IS NULL "
            "AND expires_at > :n AND expires_at <= :soon RETURNING engineer_id, wo_id"),
            {"n": now, "soon": now + timedelta(minutes=minutes_before)}).all()
        due = [(r.engineer_id, _offer_ticket(conn, r)) for r in rows]
    for engineer_id, tid in due:
        tell_engineer(engine, notify, engineer_id, "job_assigned",
                      f"Reminder: the job offer for ticket {tid} runs out soon. Accept or decline it.")
    return len(due)


def _release(conn: Connection, ticket_id: str, wo_id: str, actor: str, payload: dict, now: datetime) -> None:
    """Take an accepted, not yet started job off its engineer; the ticket is offered again."""
    conn.execute(text("UPDATE svc.work_orders SET engineer_id = NULL, status = 'open', scheduled_at = NULL "
                      "WHERE wo_id = :w"), {"w": wo_id})
    _move(conn, ticket_id, "offered", actor, payload, now)


def hand_back(engine: Engine, wo_id: str, engineer_id: str, category: str | None, reason: str | None,
              now: datetime | None = None, notify: Notify | None = None, assign: Assign | None = None) -> dict:
    """The engineer gives back an accepted job, up to the start of the visit."""
    now = now or _now()
    category, reason = _checked(category, reason)
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, engineer_id)
        if wo.status not in ("assigned", "scheduled"):
            raise Conflict("Only a job that has not started can be handed back; ask your service lead")
        tid = wo.ticket_id
        accepted = conn.execute(text("UPDATE app.offers SET status = 'handed_back', category = :c, reason = :r, "
                                     "ended_at = :n WHERE wo_id = :w AND engineer_id = :e AND status = 'accepted'"),
                                {"c": category, "r": reason, "n": now, "w": wo_id, "e": engineer_id})
        if not accepted.rowcount:  # assigned without an offer (imported data): keep the record, so it is not re-offered
            conn.execute(text("INSERT INTO app.offers (offer_id, wo_id, engineer_id, status, category, reason, "
                              "ended_at) VALUES (:o, :w, :e, 'handed_back', :c, :r, :n)"),
                         {"o": _id("of"), "w": wo_id, "e": engineer_id, "c": category, "r": reason, "n": now})
        _event(conn, tid, "offer.handed_back", {"engineer_id": engineer_id, "category": category, "reason": reason}, now)
        _release(conn, tid, wo_id, "engineer", {"wo_id": wo_id}, now)
        result = _wo(conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).first(), conn)
    tell_role(engine, notify, "lead", "escalation",
              f"Engineer {engineer_id} handed back ticket {tid} ({category}): {reason[:200]}", tid)
    tell_customer(engine, notify, tid, "job_assigned", "We are arranging another engineer for your job.")
    _next(engine, tid, assign, None, now, notify)
    return result


def eligible_engineers(engine: Engine, ticket_id: str, now: datetime | None = None) -> list[dict]:
    """Who the lead may give this job to: certified and free."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = conn.execute(text("SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t AND status NOT IN "
                               "('closed', 'cancelled') ORDER BY created_at DESC LIMIT 1"), {"t": ticket_id}).scalar()
        found = [c for c in candidates_for(conn, ticket_id, now, wo) if c.certified]
        names = {r.engineer_id: r.name for r in conn.execute(text("SELECT engineer_id, name FROM svc.engineers"))}
    return [{**_for_model(c), "name": names.get(c.engineer_id)} for c in sorted(found, key=lambda c: c.engineer_id)]


def lead_reassign(engine: Engine, ticket_id: str, engineer_id: str, reason: str, now: datetime | None = None,
                  notify: Notify | None = None) -> dict:
    """The lead gives the job to a named engineer, before the visit starts. The engineer must be certified and free."""
    now = now or _now()
    reason = (reason or "").strip()
    if not reason:
        raise Conflict("A reason is required")
    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('fieldserve-booking'))"))
        ticket = _lock_ticket(conn, ticket_id)
        if ticket.status not in ("offered", "escalated", "assigned", "scheduled"):
            raise Conflict("This ticket cannot be moved to another engineer now")
        wo = conn.execute(text("SELECT * FROM svc.work_orders WHERE ticket_id = :t AND status NOT IN "
                               "('closed', 'cancelled') ORDER BY created_at DESC LIMIT 1"), {"t": ticket_id}).first()
        if wo is None:
            raise Conflict("This ticket has no work order yet; dispatch it first")
        if wo.status not in ("open", "assigned", "scheduled"):
            raise Conflict("The visit has started; the job stays with its engineer")
        eligible = {c.engineer_id: c for c in candidates_for(conn, ticket_id, now, wo.wo_id) if c.certified}
        if engineer_id not in eligible:
            raise Conflict("That engineer is not certified and free for this job")
        replaced = conn.execute(text("UPDATE app.offers SET status = 'withdrawn', reason = :r, ended_at = :n "
                                     "WHERE wo_id = :w AND status IN ('pending', 'accepted') RETURNING engineer_id"),
                                {"r": reason[:500], "n": now, "w": wo.wo_id}).scalars().all()
        if ticket.status == "escalated":
            _move(conn, ticket_id, "offered", "lead", {"reason": reason}, now)
        elif ticket.status in ("assigned", "scheduled"):
            _release(conn, ticket_id, wo.wo_id, "lead", {"wo_id": wo.wo_id}, now)
        priority = ticket.priority
        offer = _put_offer(conn, ticket_id, wo.wo_id, eligible[engineer_id], f"Chosen by the lead: {reason[:400]}",
                           offer_minutes(priority), now)
    for before in replaced:
        if before != engineer_id:
            tell_engineer(engine, notify, before, "job_assigned",
                          f"Your service lead moved ticket {ticket_id} to another engineer.")
    _offer_notice(engine, notify, ticket_id, offer)
    return offer


def reassignment_history(engine: Engine, limit: int, offset: int) -> tuple[list[dict], bool]:
    """The reason board: open tickets where an offer was declined, ran out, was handed back or was moved, with the
    whole chain of who had it, why it ended and why the next engineer was chosen."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        tickets = conn.execute(text(
            "SELECT t.ticket_id, t.summary, t.status, t.priority, max(coalesce(o.ended_at, o.created_at)) AS last "
            "FROM svc.tickets t JOIN svc.work_orders w USING (ticket_id) JOIN app.offers o USING (wo_id) "
            "WHERE (o.status IN ('rejected', 'expired', 'handed_back', 'withdrawn') OR w.round > 1) "
            "AND t.status NOT IN ('closed', 'cancelled') GROUP BY t.ticket_id, t.summary, t.status, t.priority "
            "ORDER BY last DESC NULLS LAST, t.ticket_id LIMIT :n OFFSET :o"), {"n": limit + 1, "o": offset}).all()
        items = []
        for t in tickets[:limit]:
            chain = conn.execute(text(
                "SELECT o.offer_id, o.engineer_id, e.name, o.status, o.category, o.reason, o.chosen_why, o.created_at, "
                "o.ended_at, o.expires_at, w.round FROM app.offers o JOIN svc.work_orders w USING (wo_id) "
                "LEFT JOIN svc.engineers e ON e.engineer_id = o.engineer_id "
                "WHERE w.ticket_id = :t ORDER BY o.created_at, o.offer_id"), {"t": t.ticket_id}).all()
            items.append({"ticket_id": t.ticket_id, "summary": t.summary, "status": t.status, "priority": t.priority,
                          "offers": [{"offer_id": c.offer_id, "engineer_id": c.engineer_id, "engineer_name": c.name,
                                      "status": c.status, "category": c.category, "reason": c.reason,
                                      "chosen_why": c.chosen_why, "created_at": _iso(c.created_at),
                                      "ended_at": _iso(c.ended_at), "expires_at": _iso(c.expires_at),
                                      "round": int(c.round or 1)}
                                     for c in chain],
                          "reopened": [{"round": r.round, "customer_said": r.customer_text, "stars": r.stars,
                                        "opened_at": _iso(r.created_at)} for r in conn.execute(text(
                                            "SELECT round, customer_text, stars, created_at FROM app.rework_rounds "
                                            "WHERE ticket_id = :t ORDER BY round"), {"t": t.ticket_id})]})
    return items, len(tickets) > limit


def engineer_reassignments(engine: Engine, engineer_id: str, limit: int, offset: int) -> tuple[list[dict], bool]:
    """The engineer's own reassignment section: jobs they handed back, jobs the lead moved to someone else, and jobs
    they fixed that the customer said were not fixed (so the work came back). Newest first, with who has it now."""
    now_with = ("(SELECT e2.name FROM svc.work_orders w2 JOIN svc.engineers e2 ON e2.engineer_id = w2.engineer_id "
                " WHERE w2.ticket_id = t.ticket_id AND w2.status NOT IN ('reworked', 'cancelled') "
                " ORDER BY w2.round DESC LIMIT 1)")
    base = ("SELECT t.ticket_id, w.wo_id, t.summary, t.status AS ticket_status, m.name AS product_name, a.serial_no, "
            f"{now_with} AS now_with ")
    joins = ("FROM svc.work_orders w JOIN svc.tickets t ON t.ticket_id = w.ticket_id "
             "LEFT JOIN svc.assets a ON a.asset_id = t.asset_id LEFT JOIN svc.product_models m ON m.model_id = a.model_id ")
    with rls_transaction(engine, RlsContext.system()) as conn:
        out = [{**dict(r._mapping), "at": _iso(r.at), "kind": "handed_back" if r.offer_status == "handed_back" else "moved"}
               for r in conn.execute(text(
                   base + ", o.status AS offer_status, o.category, o.reason, coalesce(o.ended_at, o.created_at) AS at "
                   + joins + "JOIN app.offers o ON o.wo_id = w.wo_id WHERE o.engineer_id = :e "
                   "AND (o.status = 'handed_back' OR (o.status = 'withdrawn' AND o.reason IS DISTINCT FROM :taken))"),
                   {"e": engineer_id, "taken": TAKEN})]
        out += [{**dict(r._mapping), "at": _iso(r.at), "kind": "reopened", "category": None}
                for r in conn.execute(text(
                    base + ", NULL AS offer_status, r.customer_text AS reason, r.created_at AS at " + joins
                    + "JOIN app.rework_rounds r ON r.ticket_id = w.ticket_id AND r.round = w.round + 1 "
                    "WHERE w.engineer_id = :e AND w.status = 'reworked'"), {"e": engineer_id})]
    out.sort(key=lambda x: x["at"] or "", reverse=True)
    for item in out:
        item.pop("offer_status", None)
    return out[offset:offset + limit], len(out) > offset + limit


_JOB_SCOPES = {"all": "TRUE", "open": "w.status NOT IN ('closed', 'cancelled', 'reworked')", "solved": "w.status = 'closed'"}


def list_engineer_jobs(engine: Engine, engineer_id: str, limit: int, offset: int, scope: str = "all") -> tuple[list[dict], bool]:
    """scope: open (still to do), solved (closed: the engineer's history) or all."""
    if scope not in _JOB_SCOPES:
        raise Conflict("scope must be one of: " + ", ".join(_JOB_SCOPES))
    # system context: a job that is only offered is not yet theirs, so the ticket's own row rules would hide it; the
    # engineer id in the query is what limits the list
    with rls_transaction(engine, RlsContext.system()) as conn:
        # the engineer's own jobs, plus jobs offered to them that they have not answered (these carry offer_id)
        rows = conn.execute(text(
            "SELECT w.*, o.offer_id, o.expires_at AS offer_expires_at, o.mode AS offer_mode, t.summary, m.name AS product_name, a.serial_no, "
            "(SELECT x.chosen_why FROM app.offers x WHERE x.wo_id = w.wo_id AND x.engineer_id = :e "
            " ORDER BY x.created_at DESC LIMIT 1) AS assigned_because FROM svc.work_orders w "
            "JOIN svc.tickets t ON t.ticket_id = w.ticket_id "
            "LEFT JOIN svc.assets a ON a.asset_id = t.asset_id LEFT JOIN svc.product_models m ON m.model_id = a.model_id "
            "LEFT JOIN app.offers o ON o.wo_id = w.wo_id AND o.engineer_id = :e AND o.status = 'pending' "
            f"WHERE (w.engineer_id = :e OR o.offer_id IS NOT NULL) AND {_JOB_SCOPES[scope]} "
            "ORDER BY w.created_at DESC, w.wo_id LIMIT :n OFFSET :o"), {"e": engineer_id, "n": limit + 1, "o": offset}).all()
        jobs = [_wo(r) for r in rows[:limit]]
        who = parties(conn, [j["ticket_id"] for j in jobs])
        for job, r in zip(jobs, rows, strict=False):
            job |= who.get(job["ticket_id"], {})
            if int(r.round or 1) > 1:  # a later round carries what happened before
                job["rework"] = rework.for_work_order(conn, r.wo_id)
    return jobs, len(rows) > limit


def engineer_calendar(engine: Engine, engineer_id: str, start: date, end: date, zone) -> dict:
    """The engineer's accepted jobs by day (in the configured time zone); jobs with no visit time yet come separately."""
    with rls_transaction(engine, RlsContext.system()) as conn:  # limited by the engineer id below
        rows = conn.execute(text(
            "SELECT w.wo_id, w.ticket_id, w.status, w.scheduled_at, t.summary, t.priority, a.serial_no, s.address "
            "FROM svc.work_orders w JOIN svc.tickets t ON t.ticket_id = w.ticket_id "
            "LEFT JOIN svc.assets a ON a.asset_id = t.asset_id LEFT JOIN svc.sites s ON s.site_id = a.site_id "
            "WHERE w.engineer_id = :e AND w.status IN ('assigned', 'scheduled', 'in_progress', 'on_hold') "
            "ORDER BY w.scheduled_at NULLS LAST, w.wo_id"), {"e": engineer_id}).all()
    days: dict[str, list[dict]] = {}
    unscheduled = []
    for r in rows:
        job = {"wo_id": r.wo_id, "ticket_id": r.ticket_id, "status": r.status, "summary": r.summary,
               "priority": r.priority, "serial_no": r.serial_no, "address": r.address, "scheduled_at": _iso(r.scheduled_at)}
        if r.scheduled_at is None:
            unscheduled.append(job)
        elif start <= r.scheduled_at.astimezone(zone).date() <= end:
            days.setdefault(r.scheduled_at.astimezone(zone).date().isoformat(), []).append(job)
    return {"days": [{"date": d, "jobs": jobs} for d, jobs in sorted(days.items())], "unscheduled": unscheduled}


def _wo(row, conn: Connection | None = None) -> dict:
    d = dict(row._mapping)
    if conn is not None:
        d |= parties(conn, [d["ticket_id"]]).get(d["ticket_id"], {})
    if conn is not None and "serial_no" not in d:  # the machine the job is about
        found = conn.execute(text("SELECT m.name AS product_name, a.serial_no FROM svc.tickets t "
                                  "JOIN svc.assets a ON a.asset_id = t.asset_id "
                                  "LEFT JOIN svc.product_models m ON m.model_id = a.model_id WHERE t.ticket_id = :t"),
                             {"t": d["ticket_id"]}).first()
        if found:
            d |= {"product_name": found.product_name, "serial_no": found.serial_no}
    out = {"wo_id": d["wo_id"], "ticket_id": d["ticket_id"], "engineer_id": d["engineer_id"], "status": d["status"],
           "est_cost": float(d["est_cost"]) if d["est_cost"] is not None else None,
           "est_hours": float(d["est_hours"]) if d["est_hours"] is not None else None,
           "scheduled_at": _iso(d["scheduled_at"])}
    if d.get("summary"):
        out["summary"] = d["summary"]
    if d.get("serial_no"):
        out |= {"product_name": d.get("product_name") or "Equipment", "serial_no": d["serial_no"]}
    out |= {k: d[k] for k in ("customer_name", "customer_org", "site_address") if d.get(k)}
    if int(d.get("round") or 1) > 1:
        out["round"] = int(d["round"])
    if d.get("assigned_because"):
        out["assigned_because"] = d["assigned_because"]
    if d.get("offer_id"):
        out |= {"offer_id": d["offer_id"], "offer_expires_at": _iso(d["offer_expires_at"])}
        if d.get("offer_mode"):
            out["offer_mode"] = d["offer_mode"]
    return out


def _wo_for_engineer(conn: Connection, wo_id: str, engineer_id: str | None):
    wo = conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w FOR UPDATE"), {"w": wo_id}).first()
    if wo is None:
        raise NotFound(f"Work order not found: {wo_id}")
    if engineer_id is not None and wo.engineer_id != engineer_id:
        raise Conflict("This work order is assigned to another engineer")
    return wo


def hold_categories() -> list[str]:
    return list(get_config_service().require("hold.categories"))


def _not_on_hold(wo) -> None:
    if wo.status == "on_hold":
        raise Conflict("This job is on hold. Resume it first.")


def hold_job(engine: Engine, wo_id: str, engineer_id: str, category: str | None, reason: str | None,
             now: datetime | None = None, notify: Notify | None = None) -> dict:
    """The engineer pauses an accepted or started job, for example while waiting for a part."""
    now = now or _now()
    category, reason = (category or "other").strip(), (reason or "").strip()
    if category not in hold_categories():
        raise Conflict("Unknown category. Use one of: " + ", ".join(hold_categories()))
    if not reason:
        raise Conflict("A reason is required")
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, engineer_id)
        if wo.status not in ("assigned", "scheduled", "in_progress"):
            raise Conflict("Only a job you have accepted and not yet finished can be put on hold")
        conn.execute(text("UPDATE svc.work_orders SET status = 'on_hold', held_from = :f, hold_category = :c, "
                          "hold_reason = :r, held_at = :n WHERE wo_id = :w"),
                     {"f": wo.status, "c": category, "r": reason[:500], "n": now, "w": wo_id})
        _event(conn, wo.ticket_id, "job.on_hold", {"wo_id": wo_id, "category": category, "reason": reason[:500]}, now)
        tid = wo.ticket_id
        result = _wo(conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).first(), conn)
    tell_role(engine, notify, "lead", "escalation", f"Engineer {engineer_id} put ticket {tid} on hold ({category}): {reason[:200]}", tid)
    tell_customer(engine, notify, tid, "job_on_hold", "Your job is on hold for now. We will tell you when work continues.")
    return result


def resume_job(engine: Engine, wo_id: str, engineer_id: str, now: datetime | None = None,
               notify: Notify | None = None) -> dict:
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, engineer_id)
        if wo.status != "on_hold":
            raise Conflict("This job is not on hold")
        conn.execute(text("UPDATE svc.work_orders SET status = :s, held_from = NULL WHERE wo_id = :w"),
                     {"s": wo.held_from or "assigned", "w": wo_id})
        _event(conn, wo.ticket_id, "job.resumed", {"wo_id": wo_id}, now)
        tid = wo.ticket_id
        result = _wo(conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).first(), conn)
    tell_role(engine, notify, "lead", "escalation", f"Engineer {engineer_id} resumed ticket {tid}.", tid)
    tell_customer(engine, notify, tid, "job_resumed", "Work on your job continues.")
    return result


def start_job(engine: Engine, wo_id: str, engineer_id: str, now: datetime | None = None) -> dict:
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, engineer_id)
        _not_on_hold(wo)
        _move(conn, wo.ticket_id, "in_progress", "engineer", {"wo_id": wo_id}, now)
        conn.execute(text("UPDATE svc.work_orders SET status = 'in_progress' WHERE wo_id = :w"), {"w": wo_id})
        conn.execute(text("INSERT INTO app.visits (visit_id, wo_id, scheduled_at, started_at) "
                          "VALUES (:v, :w, :s, :n)"), {"v": _id("vi"), "w": wo_id, "s": wo.scheduled_at, "n": now})
        return _wo(conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).first(), conn)


# ---------------- finish: notes, log, review (tasks 191, 192, 331, 332) ----------------
def _visit(conn: Connection, wo_id: str):
    v = conn.execute(text("SELECT * FROM app.visits WHERE wo_id = :w ORDER BY started_at DESC NULLS LAST LIMIT 1"),
                     {"w": wo_id}).first()
    if v is None:
        raise Conflict("The visit has not started")
    return v


def save_notes(engine: Engine, wo_id: str, engineer_id: str, notes: str) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        _wo_for_engineer(conn, wo_id, engineer_id)
        v = _visit(conn, wo_id)
        row = conn.execute(text("SELECT log_id, raw_notes FROM app.visit_logs WHERE visit_id = :v"), {"v": v.visit_id}).first()
        if row:
            if row.raw_notes and row.raw_notes not in notes:  # nothing written on a job is lost (task 710)
                ticket_id = conn.execute(text("SELECT ticket_id FROM svc.work_orders WHERE wo_id = :w"),
                                         {"w": wo_id}).scalar_one()
                _event(conn, ticket_id, "notes.replaced", {"wo_id": wo_id, "note": row.raw_notes})
            conn.execute(text("UPDATE app.visit_logs SET raw_notes = :n WHERE log_id = :l"), {"n": notes, "l": row.log_id})
        else:
            conn.execute(text("INSERT INTO app.visit_logs (log_id, visit_id, raw_notes) VALUES (:l, :v, :n)"),
                         {"l": _id("lg"), "v": v.visit_id, "n": notes})
    return {"text": notes}


def confirm_log(engine: Engine, wo_id: str, engineer_id: str, structured: dict) -> dict:
    """The engineer edits and confirms the structured log before the job closes (task 192)."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        _wo_for_engineer(conn, wo_id, engineer_id)
        v = _visit(conn, wo_id)
        row = conn.execute(text("SELECT log_id FROM app.visit_logs WHERE visit_id = :v"), {"v": v.visit_id}).first()
        if row is None:
            raise Conflict("Save notes before confirming the log")
        conn.execute(text("UPDATE app.visit_logs SET structured = CAST(:s AS jsonb) WHERE log_id = :l"),
                     {"s": json.dumps(_with_case_facts(conn, wo_id, structured)), "l": row.log_id})
    return structured


def _with_case_facts(conn: Connection, wo_id: str, log_: dict) -> dict:
    """Symptoms, root cause and fix steps, which the case builder reads (learning/service.build_summary)."""
    ticket = conn.execute(text("SELECT t.summary, t.description FROM svc.work_orders w JOIN svc.tickets t "
                               "USING (ticket_id) WHERE w.wo_id = :w"), {"w": wo_id}).first()
    cause = str(log_.get("root_cause") or "").strip()
    if not cause and log_.get("root_cause_id"):
        cause = conn.execute(text("SELECT description FROM svc.root_causes WHERE root_cause_id = :r"),
                             {"r": log_["root_cause_id"]}).scalar() or ""
    steps = log_.get("fix_steps") or [x.strip() for x in str(log_.get("summary") or "").split(". ") if x.strip()]
    return {**log_, "root_cause": cause, "fix_steps": steps,
            "symptoms": log_.get("symptoms") or ticket.description or ticket.summary}


def structure_notes(raw: str, hours: float | None = None) -> dict:
    """Task 191, offline version: a draft log from the raw notes with no model. The summary is the notes
    (first 500 characters). The model-written draft replaces this when the real LLM is wired in."""
    clean = " ".join(raw.split())
    return {"summary": clean[:500], "root_cause_id": None, "parts_used": [], "hours": hours}


def draft_log(engine: Engine, wo_id: str, engineer_id: str) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        _wo_for_engineer(conn, wo_id, engineer_id)
        v = _visit(conn, wo_id)
        row = conn.execute(text("SELECT raw_notes FROM app.visit_logs WHERE visit_id = :v"), {"v": v.visit_id}).first()
    if row is None or not row.raw_notes:
        raise Conflict("Save notes before drafting the log")
    return structure_notes(row.raw_notes)


def request_review(engine: Engine, wo_id: str, engineer_id: str, deadline_hours: float,
                   notify: Callable[[str, str, str], None] | None = None, now: datetime | None = None) -> dict:
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, engineer_id)
        _not_on_hold(wo)
        deadline = now + timedelta(hours=deadline_hours)
        # What the customer is asked to review: who did the work, what was done and the parts used.
        done = conn.execute(text("SELECT l.structured FROM app.visit_logs l JOIN app.visits v ON v.visit_id = l.visit_id "
                                 "WHERE v.wo_id = :w AND l.structured IS NOT NULL LIMIT 1"), {"w": wo_id}).scalar() or {}
        name = conn.execute(text("SELECT name FROM svc.engineers WHERE engineer_id = :e"), {"e": engineer_id}).scalar()
        _move(conn, wo.ticket_id, "awaiting_review", "engineer",
              {"wo_id": wo_id, "deadline_at": _iso(deadline), "engineer_name": name,
               "summary": done.get("summary"), "parts_used": done.get("parts_used") or []}, now)
        conn.execute(text("UPDATE svc.work_orders SET status = 'awaiting_review' WHERE wo_id = :w"), {"w": wo_id})
        conn.execute(text("UPDATE app.visits SET finished_at = :n WHERE wo_id = :w AND finished_at IS NULL"), {"n": now, "w": wo_id})
        customer_id = conn.execute(text("SELECT customer_id FROM svc.tickets WHERE ticket_id = :t"), {"t": wo.ticket_id}).scalar_one()
        user = conn.execute(text("SELECT user_id FROM app.users u JOIN svc.customer_contacts c ON c.contact_id = u.contact_id "
                                 "WHERE c.customer_id = :c AND u.active ORDER BY u.user_id LIMIT 1"), {"c": customer_id}).first()
    if notify and user:  # a customer with no account in the app gets no in-app notice
        _about(notify, user.user_id, "review.requested",
               "Your job is done. Please rate it and tell us if the problem is fixed.", wo.ticket_id)
    return {"accepted": True, "deadline_at": _iso(deadline)}


def review(engine: Engine, wo_id: str, customer_id: str, stars: int, text_: str | None, fixed: bool,
           now: datetime | None = None, notify: Notify | None = None) -> dict:
    now = now or _now()
    max_rounds = int(get_config_service().get("rework.max_rounds") or 0)
    opened = None
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, None)
        ticket = _lock_ticket(conn, wo.ticket_id)
        if ticket.customer_id != customer_id:
            raise PermissionError("This work order belongs to another customer")
        said = {"stars": stars, "text": text_, "fixed": fixed, "wo_id": wo_id}
        if fixed:
            _move(conn, ticket.ticket_id, "closed", "customer", said, now)
            conn.execute(text("UPDATE svc.work_orders SET status = 'closed' WHERE wo_id = :w"), {"w": wo_id})
        elif opened := rework.open_next(conn, wo, ticket.ticket_id, stars, text_, max_rounds):
            # the next round: the ticket is triaged again with what happened before, then offered by the assignment model
            _move(conn, ticket.ticket_id, "triaged", "customer", {**said, **opened}, now)
        else:
            _move(conn, ticket.ticket_id, "escalated", "system",
                  {**said, "reason": f"The customer said the fix did not work after {max_rounds} reopenings"}, now)
        result = _wo(conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).first(), conn)
    ticket_id = result["ticket_id"]
    if fixed:
        tell_role(engine, notify, "lead", "ticket_done", "A job was closed by the customer.", ticket_id)
        return result
    if wo.engineer_id:
        tell_engineer(engine, notify, wo.engineer_id, "ticket_reopened",
                      f"The customer says ticket {ticket_id} is not fixed. It is being prepared for a new visit.", ticket_id)
    if opened:
        tell_role(engine, notify, "lead", "ticket_reopened", f"Ticket {ticket_id} was reopened by the customer (round "
                  f"{opened['round']}). It is being assigned again.", ticket_id)
        from app.jobs.runner import enqueue  # late: the job layer imports this module's neighbours

        enqueue(engine, "rework_ticket", {"ticket_id": ticket_id, "rework_id": opened["rework_id"]})
    else:
        tell_role(engine, notify, "lead", "escalation", f"Ticket {ticket_id}: the customer says it is still not fixed after "
                  f"{max_rounds} reopenings. It needs you.", ticket_id)
    return result


def close_unreviewed(engine: Engine, now: datetime | None = None) -> list[str]:
    """Task 332: no review by the deadline closes the job, flagged 'no review'."""
    now = now or _now()
    closed: list[str] = []
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text(
            "SELECT t.ticket_id, (SELECT e.payload->>'deadline_at' FROM svc.ticket_events e WHERE e.ticket_id = t.ticket_id "
            " AND e.type = 'status.awaiting_review' ORDER BY e.at DESC LIMIT 1) AS deadline "
            "FROM svc.tickets t WHERE t.status = 'awaiting_review' FOR UPDATE")).all()
        for r in rows:
            if r.deadline and datetime.fromisoformat(r.deadline) <= now:
                _move(conn, r.ticket_id, "closed", "system", {"flag": "no review"}, now)
                conn.execute(text("UPDATE svc.work_orders SET status = 'closed' WHERE ticket_id = :t"), {"t": r.ticket_id})
                closed.append(r.ticket_id)
    return closed


def report_fix_failed(engine: Engine, wo_id: str, engineer_id: str, reason: str, actual_fix: str | None,
                      now: datetime | None = None) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, engineer_id)
        if not reason.strip():
            raise Conflict("A reason is required")
        _event(conn, wo.ticket_id, "fix.failed", {"wo_id": wo_id, "reason": reason, "actual_fix": actual_fix}, now)
    return {"reason": reason, **({"actual_fix": actual_fix} if actual_fix else {})}


def ticket_of(engine: Engine, wo_id: str) -> str:
    with rls_transaction(engine, RlsContext.system()) as conn:
        return _wo_for_engineer(conn, wo_id, None).ticket_id


# ---------------- what needs the lead ----------------
def list_exceptions(engine: Engine, limit: int, offset: int) -> tuple[list[dict], bool]:
    """Open tickets that went wrong: escalated, a fix that failed, or a customer who said it is not fixed."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text(
            "SELECT e.event_id, e.ticket_id, e.type, e.payload, e.at FROM svc.ticket_events e "
            "JOIN svc.tickets t ON t.ticket_id = e.ticket_id "
            "WHERE t.status NOT IN ('closed', 'cancelled') AND (e.type = 'fix.failed' "
            " OR (e.type = 'status.escalated' AND t.status = 'escalated') "
            " OR (e.type IN ('status.triaged', 'status.escalated', 'status.in_progress') AND e.payload->>'fixed' = 'false') "
            " OR e.type IN ('proof.flag', 'repeat_fault')) "
            "ORDER BY e.at DESC, e.event_id DESC LIMIT :n OFFSET :o"), {"n": limit + 1, "o": offset}).all()

    def reason(r) -> str:
        if r.type == "fix.failed":
            return f"Fix did not work: {r.payload.get('reason', '')}"
        if r.payload.get("fixed") is False:
            return f"Customer not satisfied: {r.payload.get('text') or 'no details given'}"
        if r.type == "proof.flag":
            return f"Proof: {r.payload.get('note', '')}"
        if r.type == "repeat_fault":
            return f"Repeat fault: same as ticket {r.payload.get('earlier_ticket', '')}"
        return str(r.payload.get("reason") or "Escalated")

    return ([{"exception_id": r.event_id, "ticket_id": r.ticket_id, "reason": reason(r), "at": _iso(r.at)}
             for r in rows[:limit]], len(rows) > limit)


# ---------------- what was added to a ticket ----------------
def add_event(engine: Engine, ticket_id: str, type_: str, payload: dict) -> None:
    with rls_transaction(engine, RlsContext.system()) as conn:
        _event(conn, ticket_id, type_, payload)


def engineer_profile(engine: Engine, engineer_id: str, today: date) -> dict:
    """Who the engineer is and what they may work on, for their own profile page."""
    def day(value) -> str | None:
        return value.isoformat() if value else None

    with rls_transaction(engine, RlsContext.system()) as conn:
        who = conn.execute(text(
            "SELECT e.*, d.city AS depot, (SELECT count(*) FROM svc.work_orders w WHERE w.engineer_id = e.engineer_id "
            "AND w.status NOT IN ('closed', 'cancelled', 'reworked')) AS open_jobs "
            "FROM svc.engineers e LEFT JOIN svc.depots d ON d.depot_id = e.depot_id WHERE e.engineer_id = :e"),
            {"e": engineer_id}).first()
        if who is None:
            raise NotFound("No engineer record for this sign-in")
        certs = conn.execute(text(
            "SELECT c.cert_code, c.name, c.issuer, h.cert_no, h.issued_on, h.expires_on, h.status "
            "FROM svc.engineer_certifications h JOIN svc.certifications c ON c.cert_code = h.cert_code "
            "WHERE h.engineer_id = :e ORDER BY c.name"), {"e": engineer_id}).all()
        products = conn.execute(text(
            "SELECT m.model_id, m.name, k.cert_expires_on FROM svc.engineer_skills k "
            "JOIN svc.product_models m USING (model_id) WHERE k.engineer_id = :e ORDER BY m.name"),
            {"e": engineer_id}).all()
    return {
        "engineer_id": engineer_id, "name": who.name, "email": who.email, "phone": who.phone, "role": who.role,
        "level": who.level, "years_experience": who.years_experience, "depot": who.depot, "open_jobs": who.open_jobs,
        "certifications": [{"cert_code": c.cert_code, "name": c.name, "issuer": c.issuer, "cert_no": c.cert_no,
                            "issued_on": day(c.issued_on), "expires_on": day(c.expires_on),
                            "expired": c.status != "valid" or bool(c.expires_on and c.expires_on < today)}
                           for c in certs],
        "products": [{"model_id": p.model_id, "name": p.name, "certified_until": day(p.cert_expires_on),
                      "expired": not p.cert_expires_on or p.cert_expires_on < today} for p in products],
    }


def fault_and_model(engine: Engine, ticket_id: str) -> tuple[str | None, str | None]:
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text("SELECT t.fault_id, a.model_id FROM svc.tickets t LEFT JOIN svc.assets a "
                                "USING (asset_id) WHERE t.ticket_id = :t"), {"t": ticket_id}).first()
    return (row.fault_id, row.model_id) if row else (None, None)
