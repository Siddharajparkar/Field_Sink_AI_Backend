"""Spread the sample tickets over the life cycle, so the dashboards of a new database have something to show.

Tickets are moved with the application's own functions, so the state rules, certificates, booking and history
apply as they do for real tickets. Runs once, on the first load of an empty database, and never on tickets that
have already moved. How many go to each state is in seed.toml [sample_states]; SEED_SAMPLE_STATES=false skips it.
"""
import logging
import os
from datetime import datetime, timedelta

from sqlalchemy import Engine, text

from app.db.rls import RlsContext, rls_transaction
from app.modules.tickets import schedule
from app.modules.tickets import service as tk

from .config import load_config

log = logging.getLogger(__name__)
SYSTEM = RlsContext.system()
LONG = 3 * 24 * 60  # minutes: offers and approvals of sample tickets do not run out while someone looks around
PRIORITY = {"critical": "high", "high": "high", "major": "high", "medium": "medium", "low": "low", "minor": "low"}
# closed first: a finished job no longer takes anyone's time
ORDER = ("closed", "awaiting_review", "in_progress", "scheduled", "offered", "awaiting_approval", "escalated")


def _options(engine: Engine, ticket_id: str) -> list[dict]:
    """The faults this machine can have, each with its likely hours and cost, cheapest first."""
    context = tk.triage_context(engine, ticket_id)
    rate = context["labour_rate"] or 0
    out = []
    for fault in context["faults"]:
        if fault["hours"]:
            hours = max(fault["hours"])
            cost = hours * rate + sum((p["unit_cost"] or 0) * p["qty"] for p in fault["parts"])
            out.append({"fault_id": fault["fault_id"], "hours": hours, "cost": round(cost, 2),
                        "priority": PRIORITY.get(str(fault["severity"] or "").lower(), "medium")})
    return sorted(out, key=lambda o: (o["cost"], o["fault_id"]))


def _next_shift(now: datetime) -> datetime:
    """Now when it is inside shift hours, otherwise the start of the next shift."""
    cfg = schedule.rules()
    local = now.astimezone(cfg.zone)
    if schedule.on_shift_hours(local, cfg):
        return local
    day = local.date() + timedelta(days=1 if local.time() >= cfg.shift_start else 0)
    return datetime.combine(day, cfg.shift_start, cfg.zone)


def _finish(engine: Engine, wo_id: str, engineer_id: str, hours: float, review_hours: int) -> None:
    tk.save_notes(engine, wo_id, engineer_id, "Checked the unit, replaced the faulty part and ran the self test.")
    tk.confirm_log(engine, wo_id, engineer_id, {
        "summary": "Replaced the faulty part. Self test passed.", "root_cause_id": None,
        "root_cause": "Worn or failed component", "parts_used": [], "hours": hours})
    tk.request_review(engine, wo_id, engineer_id, review_hours)


def _move_one(engine: Engine, ticket_id: str, state: str, option: dict, threshold: float, now: datetime) -> None:
    tk.triage(engine, ticket_id, option["fault_id"], option["priority"])
    if state == "escalated":
        tk.send_to_lead(engine, ticket_id, "the fault could not be confirmed from the description")
        return
    tk.route_by_cost(engine, ticket_id, option["cost"], option["hours"], threshold,
                     {option["priority"]: LONG}, now)
    if state == "awaiting_approval":
        return
    offer = tk.make_offer(engine, ticket_id, LONG, now,
                          choose=lambda _e, _t, found: (found[0]["engineer_id"], "Sample data"))  # no model call while loading
    if offer is None or state == "offered":
        return
    tk.accept_offer(engine, offer["offer_id"], offer["engineer_id"], now)
    if state == "scheduled":
        return
    tk.start_job(engine, offer["wo_id"], offer["engineer_id"], now)
    if state == "in_progress":
        return
    _finish(engine, offer["wo_id"], offer["engineer_id"], option["hours"], 7 * 24)
    if state == "closed":
        with rls_transaction(engine, SYSTEM) as conn:
            customer = conn.execute(text("SELECT customer_id FROM svc.tickets WHERE ticket_id = :t"),
                                    {"t": ticket_id}).scalar_one()
        tk.review(engine, offer["wo_id"], customer, 4 + len(ticket_id) % 2, "Working again, thank you.", True)


def apply(engine: Engine, threshold: float, now: datetime | None = None) -> dict[str, int]:
    """Returns how many tickets were moved to each state. Does nothing when any ticket has already moved."""
    if os.environ.get("SEED_SAMPLE_STATES", "true").lower() == "false":
        return {}
    wanted: dict[str, int] = load_config().raw["sample_states"]
    now = _next_shift(now or datetime.now().astimezone())
    with rls_transaction(engine, SYSTEM) as conn:
        rows = conn.execute(text("SELECT ticket_id, status FROM svc.tickets ORDER BY ticket_id")).all()
    if any(r.status != "new" for r in rows):
        return {}
    waiting = {r.ticket_id: _options(engine, r.ticket_id) for r in rows}
    waiting = {t: o for t, o in waiting.items() if o}
    # the approval list gets the dearest jobs, so it holds what would really be held
    dearest = sorted(waiting, key=lambda t: (-waiting[t][-1]["cost"], t))[: wanted.get("awaiting_approval", 0)]
    plan = [(t, "awaiting_approval", waiting.pop(t)[-1]) for t in dearest]
    rest = sorted(waiting)
    for state in ORDER:
        if state == "awaiting_approval":
            continue
        for ticket_id in rest[: wanted.get(state, 0)]:
            options = waiting[ticket_id]
            under = [o for o in options if o["cost"] < threshold] or options[:1]
            plan.append((ticket_id, state, under[len(plan) % len(under)]))
        rest = rest[wanted.get(state, 0):]
    done: dict[str, int] = {}
    for ticket_id, state, option in sorted(plan, key=lambda p: (ORDER.index(p[1]), p[0])):
        try:
            _move_one(engine, ticket_id, state, option, 0 if state == "awaiting_approval" else 10**12, now)
            done[state] = done.get(state, 0) + 1
        except (tk.Conflict, tk.NotFound) as exc:  # for example nobody free: the ticket stays where it got to
            log.warning("sample ticket %s not moved to %s: %s", ticket_id, state, exc)
    return done
