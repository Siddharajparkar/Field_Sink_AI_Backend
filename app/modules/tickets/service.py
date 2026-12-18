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

from app.core.ids import sortable_id
from app.db.rls import RlsContext, rls_transaction
from app.modules.tickets import schedule, states


class NotFound(LookupError):
    pass


class Conflict(ValueError):
    pass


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


def tell_role(engine: Engine, notify: Notify | None, role: str, kind: str, message: str) -> None:
    if notify:
        for user_id in role_users(engine, role):
            notify(user_id, kind, message)


def tell_customer(engine: Engine, notify: Notify | None, ticket_id: str, kind: str, message: str) -> None:
    if not notify:
        return
    with rls_transaction(engine, RlsContext.system()) as conn:
        row = conn.execute(text("SELECT u.user_id FROM svc.tickets t JOIN svc.customer_contacts c ON c.customer_id = t.customer_id "
                                "JOIN app.users u ON u.contact_id = c.contact_id AND u.active WHERE t.ticket_id = :t "
                                "ORDER BY u.user_id LIMIT 1"), {"t": ticket_id}).first()
    if row:
        notify(row.user_id, kind, message)


# ---------------- tickets ----------------
def create_ticket(engine: Engine, customer_id: str, asset_id: str, summary: str, priority: str = "medium",
                  fault_id: str | None = None, description: str | None = None) -> dict:
    tid = _id("t")
    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, fault_id, status, priority, summary, "
                          "description) VALUES (:t, :c, :a, :f, :s, :p, :sum, :d)"),
                     {"t": tid, "c": customer_id, "a": asset_id, "f": fault_id, "s": states.load_spec().initial,
                      "p": priority, "sum": summary, "d": description or None})
        _event(conn, tid, "ticket.created", {"priority": priority})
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
                 offset: int) -> tuple[list[dict], bool]:
    with rls_transaction(engine, ctx) as conn:
        rows = conn.execute(text(
            "SELECT * FROM svc.tickets WHERE (CAST(:s AS text) IS NULL OR status = :s) "
            "AND (CAST(:p AS text) IS NULL OR priority = :p) ORDER BY created_at DESC, ticket_id LIMIT :n OFFSET :o"),
            {"s": status, "p": priority, "n": limit + 1, "o": offset}).all()
    return _named(engine, ctx, [_ticket(r) for r in rows[:limit]]), len(rows) > limit


def _named(engine: Engine, ctx: RlsContext, tickets: list[dict]) -> list[dict]:
    """Adds engineer_name: who has the job. Staff also see who it is offered to and has not answered."""
    ids = [t["ticket_id"] for t in tickets]
    if not ids:
        return tickets
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text(
            "SELECT w.ticket_id, e.name FROM svc.work_orders w "
            "LEFT JOIN app.offers o ON o.wo_id = w.wo_id AND o.status = 'pending' AND :staff "
            "JOIN svc.engineers e ON e.engineer_id = COALESCE(w.engineer_id, o.engineer_id) "
            "WHERE w.ticket_id = ANY(:t) AND w.status <> 'cancelled' ORDER BY w.created_at"),
            {"t": ids, "staff": ctx.role != "customer"}).all()
    names = {r.ticket_id: r.name for r in rows}
    return [{**t, "engineer_name": names[t["ticket_id"]]} if t["ticket_id"] in names else t for t in tickets]


_TIMELINE = ("SELECT event_id, ticket_id, type, payload, at FROM svc.ticket_events WHERE ticket_id = :t "
             "ORDER BY at, event_id LIMIT :n OFFSET :o")
_STAFF_TIMELINE = _TIMELINE
# what is noted about proof and repeats is for staff, not for the customer
_CUSTOMER_TIMELINE = ("SELECT event_id, ticket_id, type, payload, at FROM svc.ticket_events WHERE ticket_id = :t "
                      "AND type NOT IN ('proof.flag', 'repeat_fault', 'triage.evidence', 'notes.replaced') "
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
                "photo_words": [w for w in photos if w],
                "labour_rate": None if rate is None else float(rate)}


def send_to_lead(engine: Engine, ticket_id: str, reason: str, notify: Notify | None = None) -> None:
    with rls_transaction(engine, RlsContext.system()) as conn:
        _move(conn, ticket_id, "escalated", "system", {"reason": reason})
    tell_role(engine, notify, "lead", "escalation", f"Ticket {ticket_id} needs your review: {reason}.")


def dispatch_approved(engine: Engine, ticket_id: str, expiry_minutes: int, notify: Notify | None = None) -> None:
    """After the lead approved the cost: offer the job."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        _move(conn, ticket_id, "offered", "system")
    make_offer(engine, ticket_id, expiry_minutes, notify=notify)


def approval_due(priority: str, minutes_by_priority: dict, now: datetime | None = None) -> datetime:
    """Due time by priority from config `approval.timer_minutes_by_priority`; critical has the fastest lane."""
    minutes = minutes_by_priority.get(priority) or minutes_by_priority.get("medium") or max(minutes_by_priority.values())
    return (now or _now()) + timedelta(minutes=minutes)


def route_by_cost(engine: Engine, ticket_id: str, est_cost: float, est_hours: float | None, threshold: float,
                  minutes_by_priority: dict, now: datetime | None = None, notify: Notify | None = None) -> dict:
    """Under the threshold: create the work order and offer it. At or over: draft work order plus an approval."""
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        ticket = _lock_ticket(conn, ticket_id)
        wo_id = _id("wo")
        needs_approval = est_cost >= threshold
        conn.execute(text("INSERT INTO svc.work_orders (wo_id, ticket_id, status, est_cost, est_hours) "
                          "VALUES (:w, :t, :s, :c, :h)"),
                     {"w": wo_id, "t": ticket_id, "s": "draft" if needs_approval else "open", "c": est_cost, "h": est_hours})
        if not needs_approval:
            _move(conn, ticket_id, "offered", "system", {"wo_id": wo_id}, now)
            return {"wo_id": wo_id, "approval_id": None, "status": "offered"}
        approval_id = _id("ap")
        conn.execute(text("INSERT INTO app.approvals (approval_id, ticket_id, kind, status, est_cost, due_at) "
                          "VALUES (:a, :t, 'cost', 'pending', :c, :d)"),
                     {"a": approval_id, "t": ticket_id, "c": est_cost,
                      "d": approval_due(ticket.priority or "medium", minutes_by_priority, now)})
        _move(conn, ticket_id, "awaiting_approval", "system", {"wo_id": wo_id, "approval_id": approval_id}, now)
    tell_role(engine, notify, "lead", "approval_needed", f"A job needs your approval (estimate {est_cost:.2f}).")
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
        if decision == "hold":  # stays pending; the lead gets another day before it escalates
            conn.execute(text("UPDATE app.approvals SET due_at = greatest(coalesce(due_at, :at), :at) "
                              "+ interval '24 hours', note = :n WHERE approval_id = :a"),
                         {"at": now, "n": note, "a": approval_id})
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
    for _ in out:
        tell_role(engine, notify, "lead", "escalation", "An approval is overdue. The ticket needs your attention.")
    return out


def approve_escalated(engine: Engine, ticket_id: str, to: str = "offered") -> None:
    """The lead picks up an escalated ticket: back to offered (or approved)."""
    with rls_transaction(engine, RlsContext.system()) as conn:
        _move(conn, ticket_id, to, "lead", {"reason": "lead took over"})


def lead_dispatch(engine: Engine, ticket_id: str, expiry_minutes: int, notify: Notify | None = None) -> dict:
    """The lead sends an escalated ticket to an engineer (the agent could not decide, or nobody accepted).

    A fresh work order, so the offers start again. The fault may still be unknown: the engineer finds it on site
    and can name the code to the Copilot."""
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
    make_offer(engine, ticket_id, expiry_minutes, notify=notify)  # escalates again if nobody is qualified
    return get_ticket(engine, RlsContext.system(), ticket_id)


# ---------------- choosing an engineer (task 176) ----------------
@dataclass(frozen=True)
class Candidate:
    engineer_id: str
    certified: bool
    distance_km: float
    open_jobs: int
    start: datetime | None = None  # the free slot the job would be booked into


def rank_engineers(candidates: list[Candidate], exclude: set[str] | None = None,
                   order: tuple[str, ...] = ("day", "open_jobs", "distance_km")) -> list[str]:
    """Only engineers holding the certificates; then by `order` (setting assignment.rank_order), then id."""
    def key(c: Candidate):
        values = {"day": c.start.date() if c.start else date.min, "open_jobs": c.open_jobs,
                  "distance_km": c.distance_km}
        return (*[values[name] for name in order if name in values], c.engineer_id)

    ok = [c for c in candidates if c.certified and c.engineer_id not in (exclude or set())]
    return [c.engineer_id for c in sorted(ok, key=key)]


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
        " AND w.status NOT IN ('closed','cancelled')) AS open_jobs "
        "FROM svc.engineers e LEFT JOIN svc.depots d ON d.depot_id = e.depot_id "
        "LEFT JOIN svc.engineer_skills k ON k.engineer_id = e.engineer_id AND k.model_id = :m"),
        {"m": site.model_id}).all()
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
        out.append(Candidate(r.engineer_id, certified, near, int(r.open_jobs), start))
    return out


# ---------------- offers (task 323) ----------------
def _offer(row) -> dict:
    d = dict(row._mapping)
    return {"offer_id": d["offer_id"], "wo_id": d["wo_id"], "engineer_id": d["engineer_id"], "status": d["status"],
            "expires_at": _iso(d["expires_at"])}


def make_offer(engine: Engine, ticket_id: str, expiry_minutes: int, now: datetime | None = None,
               notify: Notify | None = None) -> dict | None:
    """Offer the open work order to the best engineer who has not been offered it. None means nobody is left
    (the ticket is escalated and the leads are told)."""
    now = now or _now()
    offer = None
    reason = "no engineer accepted"
    cfg = schedule.rules()
    with rls_transaction(engine, RlsContext.system()) as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(hashtext('fieldserve-booking'))"))  # no slot booked twice
        wo = conn.execute(text("SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t AND status = 'open' "
                               "ORDER BY created_at DESC LIMIT 1"), {"t": ticket_id}).first()
        if wo is None:
            raise Conflict("No open work order to offer")
        tried = {r.engineer_id for r in conn.execute(text("SELECT engineer_id FROM app.offers WHERE wo_id = :w"),
                                                     {"w": wo.wo_id})}
        priority = conn.execute(text("SELECT priority FROM svc.tickets WHERE ticket_id = :t"),
                                {"t": ticket_id}).scalar()
        candidates = candidates_for(conn, ticket_id, now, wo.wo_id)
        ranked = rank_engineers(candidates, tried, cfg.rank_order)
        if priority == "critical" and not schedule.on_shift_hours(now, cfg):
            ranked, reason = [], "critical job outside working hours"
        elif not ranked and not tried:
            reason = "no qualified engineer is free"
        if not ranked or len(tried) >= cfg.max_offers:
            _move(conn, ticket_id, "escalated", "system", {"reason": reason}, now)
        else:
            start = next(c.start for c in candidates if c.engineer_id == ranked[0])
            conn.execute(text("UPDATE svc.work_orders SET scheduled_at = :s WHERE wo_id = :w"),
                         {"s": start, "w": wo.wo_id})
            oid = _id("of")
            conn.execute(text("INSERT INTO app.offers (offer_id, wo_id, engineer_id, status, expires_at) "
                              "VALUES (:o, :w, :e, 'pending', :x)"),
                         {"o": oid, "w": wo.wo_id, "e": ranked[0], "x": now + timedelta(minutes=expiry_minutes)})
            _event(conn, ticket_id, "offer.sent", {"offer_id": oid, "engineer_id": ranked[0]}, now)
            offer = _offer(conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o"), {"o": oid}).first())
    if offer is None:
        tell_role(engine, notify, "lead", "escalation", f"A job needs your attention: {reason}.")
    return offer



def _offer_ticket(conn: Connection, offer) -> str:
    return conn.execute(text("SELECT ticket_id FROM svc.work_orders WHERE wo_id = :w"), {"w": offer.wo_id}).scalar_one()


def accept_offer(engine: Engine, offer_id: str, engineer_id: str, now: datetime | None = None,
                 notify: Notify | None = None) -> dict:
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        offer = conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o FOR UPDATE"), {"o": offer_id}).first()
        if offer is None:
            raise NotFound(f"Offer not found: {offer_id}")
        if offer.engineer_id != engineer_id:
            raise Conflict("This offer is for another engineer")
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
        conn.execute(text("UPDATE app.offers SET status = 'accepted' WHERE offer_id = :o"), {"o": offer_id})
        conn.execute(text("UPDATE svc.work_orders SET engineer_id = :e, status = 'assigned' WHERE wo_id = :w"),
                     {"e": engineer_id, "w": offer.wo_id})
        _move(conn, tid, "assigned", "engineer", {"offer_id": offer_id, "engineer_id": engineer_id}, now)
        _move(conn, tid, "scheduled", "system", {"wo_id": offer.wo_id}, now)
        conn.execute(text("UPDATE svc.work_orders SET status = 'scheduled' WHERE wo_id = :w"), {"w": offer.wo_id})
        result = _offer(conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o"), {"o": offer_id}).first())
    tell_customer(engine, notify, tid, "job_assigned", "An engineer has accepted your job.")
    return result


def reject_offer(engine: Engine, offer_id: str, engineer_id: str, reason: str | None, expiry_minutes: int,
                 now: datetime | None = None, notify: Notify | None = None) -> dict:
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        offer = conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o FOR UPDATE"), {"o": offer_id}).first()
        if offer is None:
            raise NotFound(f"Offer not found: {offer_id}")
        if offer.engineer_id != engineer_id:
            raise Conflict("This offer is for another engineer")
        if offer.status != "pending":
            raise Conflict(f"Offer is {offer.status}")
        tid = _offer_ticket(conn, offer)
        conn.execute(text("UPDATE app.offers SET status = 'rejected' WHERE offer_id = :o"), {"o": offer_id})
        _event(conn, tid, "offer.rejected", {"offer_id": offer_id, "reason": reason}, now)
        result = _offer(conn.execute(text("SELECT * FROM app.offers WHERE offer_id = :o"), {"o": offer_id}).first())
    make_offer(engine, tid, expiry_minutes, now, notify)  # next engineer, or escalate after three offers
    return result


def expire_offers(engine: Engine, expiry_minutes: int, now: datetime | None = None, notify: Notify | None = None) -> int:
    """30 minutes (config offer.expiry_minutes) without an answer: the offer expires and the next engineer gets it."""
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        rows = conn.execute(text("SELECT * FROM app.offers WHERE status = 'pending' AND expires_at <= :n FOR UPDATE"),
                            {"n": now}).all()
        tickets = []
        for o in rows:
            conn.execute(text("UPDATE app.offers SET status = 'expired' WHERE offer_id = :o"), {"o": o.offer_id})
            tid = _offer_ticket(conn, o)
            _event(conn, tid, "offer.expired", {"offer_id": o.offer_id}, now)
            tickets.append(tid)
    for tid in tickets:
        make_offer(engine, tid, expiry_minutes, now, notify)
    return len(tickets)


def list_engineer_jobs(engine: Engine, engineer_id: str, limit: int, offset: int) -> tuple[list[dict], bool]:
    with engine.connect() as conn:
        # the engineer's own jobs, plus jobs offered to them that they have not answered (these carry offer_id)
        rows = conn.execute(text(
            "SELECT w.*, o.offer_id, o.expires_at AS offer_expires_at FROM svc.work_orders w "
            "LEFT JOIN app.offers o ON o.wo_id = w.wo_id AND o.engineer_id = :e AND o.status = 'pending' "
            "WHERE w.engineer_id = :e OR o.offer_id IS NOT NULL ORDER BY w.created_at DESC, w.wo_id "
            "LIMIT :n OFFSET :o"), {"e": engineer_id, "n": limit + 1, "o": offset}).all()
    return [_wo(r) for r in rows[:limit]], len(rows) > limit


def _wo(row) -> dict:
    d = dict(row._mapping)
    out = {"wo_id": d["wo_id"], "ticket_id": d["ticket_id"], "engineer_id": d["engineer_id"], "status": d["status"],
           "est_cost": float(d["est_cost"]) if d["est_cost"] is not None else None,
           "est_hours": float(d["est_hours"]) if d["est_hours"] is not None else None,
           "scheduled_at": _iso(d["scheduled_at"])}
    if d.get("offer_id"):
        out |= {"offer_id": d["offer_id"], "offer_expires_at": _iso(d["offer_expires_at"])}
    return out


def _wo_for_engineer(conn: Connection, wo_id: str, engineer_id: str | None):
    wo = conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w FOR UPDATE"), {"w": wo_id}).first()
    if wo is None:
        raise NotFound(f"Work order not found: {wo_id}")
    if engineer_id is not None and wo.engineer_id != engineer_id:
        raise Conflict("This work order is assigned to another engineer")
    return wo


def start_job(engine: Engine, wo_id: str, engineer_id: str, now: datetime | None = None) -> dict:
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, engineer_id)
        _move(conn, wo.ticket_id, "in_progress", "engineer", {"wo_id": wo_id}, now)
        conn.execute(text("UPDATE svc.work_orders SET status = 'in_progress' WHERE wo_id = :w"), {"w": wo_id})
        conn.execute(text("INSERT INTO app.visits (visit_id, wo_id, scheduled_at, started_at) "
                          "VALUES (:v, :w, :s, :n)"), {"v": _id("vi"), "w": wo_id, "s": wo.scheduled_at, "n": now})
        return _wo(conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).first())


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
        notify(user.user_id, "review.requested", "Your job is done. Please rate it and tell us if the problem is fixed.")
    return {"accepted": True, "deadline_at": _iso(deadline)}


def review(engine: Engine, wo_id: str, customer_id: str, stars: int, text_: str | None, fixed: bool,
           now: datetime | None = None, notify: Notify | None = None) -> dict:
    now = now or _now()
    with rls_transaction(engine, RlsContext.system()) as conn:
        wo = _wo_for_engineer(conn, wo_id, None)
        ticket = _lock_ticket(conn, wo.ticket_id)
        if ticket.customer_id != customer_id:
            raise PermissionError("This work order belongs to another customer")
        to = "closed" if fixed else "in_progress"
        _move(conn, ticket.ticket_id, to, "customer", {"stars": stars, "text": text_, "fixed": fixed}, now)
        conn.execute(text("UPDATE svc.work_orders SET status = :s WHERE wo_id = :w"),
                     {"s": "closed" if fixed else "in_progress", "w": wo_id})
        result = _wo(conn.execute(text("SELECT * FROM svc.work_orders WHERE wo_id = :w"), {"w": wo_id}).first())
    if fixed:
        tell_role(engine, notify, "lead", "ticket_done", "A job was closed by the customer.")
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
            " OR (e.type = 'status.in_progress' AND e.payload->>'fixed' = 'false') "
            " OR e.type IN ('proof.flag', 'repeat_fault')) "
            "ORDER BY e.at DESC, e.event_id DESC LIMIT :n OFFSET :o"), {"n": limit + 1, "o": offset}).all()

    def reason(r) -> str:
        if r.type == "fix.failed":
            return f"Fix did not work: {r.payload.get('reason', '')}"
        if r.type == "status.in_progress":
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


def add_feedback(engine: Engine, ticket_id: str, customer_id: str, rating: int, comment: str | None) -> dict:
    with rls_transaction(engine, RlsContext.system()) as conn:
        ticket = _lock_ticket(conn, ticket_id)
        if ticket.customer_id != customer_id:
            raise NotFound(f"Ticket not found: {ticket_id}")
        found = {"rating": rating, **({"comment": comment} if comment else {})}
        _event(conn, ticket_id, "feedback", found)
    return found


def engineer_profile(engine: Engine, engineer_id: str, today: date) -> dict:
    """Who the engineer is and what they may work on, for their own profile page."""
    def day(value) -> str | None:
        return value.isoformat() if value else None

    with rls_transaction(engine, RlsContext.system()) as conn:
        who = conn.execute(text(
            "SELECT e.*, d.city AS depot, (SELECT count(*) FROM svc.work_orders w WHERE w.engineer_id = e.engineer_id "
            "AND w.status NOT IN ('closed', 'cancelled')) AS open_jobs "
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
