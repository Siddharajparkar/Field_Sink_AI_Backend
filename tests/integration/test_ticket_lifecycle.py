"""Ticket lifecycle on a real PostgreSQL: tasks 170, 144, 175b, 176, 176b, 177, 191, 192, 323, 331, 332, 622."""
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app.db.rls import RlsContext
from app.db.session import make_engine
from app.modules.tickets import service as tk
from tests.integration.test_database import init_roles
from tests.support import database_url_for_role, run_alembic

T0 = datetime(2026, 12, 16, 9, 0, tzinfo=UTC)
MINUTES = {"critical": 15, "high": 60, "medium": 240, "low": 480}


@pytest.fixture
def engine(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    eng = make_engine(scratch_db)
    with eng.begin() as c:
        for sql in [
            "INSERT INTO svc.product_models VALUES ('m1','Chiller X','chiller')",
            "INSERT INTO svc.customers VALUES ('c1','Acme'),('c2','Beta')",
            "INSERT INTO svc.sites VALUES ('s1','c1','Pune',18.52,73.85)",
            "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','SN1')",
            "INSERT INTO svc.depots VALUES ('d1','Pune',18.5,73.8),('d2','Mumbai',19.07,72.87)",
            ("INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e1','d2','Far'),('e2','d1','Near'),"
             "('e3','d1','Busy'),('e4','d1','NoCert'),('e5','d2','Spare')"),
            ("INSERT INTO svc.engineer_skills VALUES ('e1','m1','2027-12-31'),('e2','m1','2027-12-31'),"
             "('e3','m1','2027-12-31'),('e4','m1','2025-01-01'),('e5','m1','2027-12-31')"),
            "INSERT INTO svc.customer_contacts (contact_id, customer_id, name) VALUES ('ct1','c1','Ann')",
            "INSERT INTO app.roles VALUES ('customer','c')",
            "INSERT INTO app.users (user_id, role, name, contact_id) VALUES ('u-c1','customer','Ann','ct1')",
        ]:
            c.execute(text(sql))
    yield eng
    eng.dispose()


def new_ticket(engine, priority="high"):
    return tk.create_ticket(engine, "c1", "a1", "Chiller not cooling", priority)["ticket_id"]


def to_offered(engine, cost=100.0):
    tid = new_ticket(engine)
    tk.triage(engine, tid, priority="high")
    out = tk.route_by_cost(engine, tid, cost, 2.0, 500.0, MINUTES, T0)
    return tid, out


def status(engine, tid):
    return tk.get_ticket(engine, RlsContext.system(), tid)["status"]


def test_ticket_creation_and_timeline(engine):
    tid = new_ticket(engine)
    assert status(engine, tid) == "new"
    items, more = tk.timeline(engine, RlsContext.system(), tid, 10, 0)
    assert [i["type"] for i in items] == ["ticket.created", "ticket.product"] and not more  # the machine is recorded


def test_wrong_move_is_refused(engine):
    tid = new_ticket(engine)
    with pytest.raises(tk.Conflict):
        tk.approve_escalated(engine, tid)  # new -> offered by lead is not in the spec


def test_cheap_job_goes_straight_to_offered(engine):
    tid, out = to_offered(engine, cost=100.0)
    assert out["status"] == "offered" and out["approval_id"] is None and status(engine, tid) == "offered"


def test_expensive_job_needs_approval_with_priority_due_time(engine):
    _, out = to_offered(engine, cost=900.0)
    assert out["status"] == "awaiting_approval"
    approvals, _ = tk.list_approvals(engine, "pending", 10, 0)
    assert approvals[0]["est_cost"] == 900.0 and approvals[0]["due_at"] == "2026-12-16T10:00:00Z"  # high: 60 min


def test_critical_has_the_fast_lane():
    assert tk.approval_due("critical", MINUTES, T0) == T0 + timedelta(minutes=15)
    assert tk.approval_due("unknown", MINUTES, T0) == T0 + timedelta(minutes=240)


def test_approve_makes_the_work_order_open_and_rejecting_cancels(engine):
    tid, out = to_offered(engine, cost=900.0)
    done = tk.decide_approval(engine, out["approval_id"], "approve", "ok", "u-lead", T0)
    assert done["status"] == "approved" and status(engine, tid) == "approved"
    with pytest.raises(tk.Conflict):
        tk.decide_approval(engine, out["approval_id"], "approve", None, "u-lead", T0)
    tid2, out2 = to_offered(engine, cost=900.0)
    tk.decide_approval(engine, out2["approval_id"], "reject", "too high", "u-lead", T0)
    assert status(engine, tid2) == "cancelled"
    with pytest.raises(tk.Conflict):
        tk.decide_approval(engine, "nope", "maybe", None, "u", T0)


def test_overdue_approval_escalates_and_lead_can_take_over(engine):
    tid, _ = to_offered(engine, cost=900.0)
    assert tk.escalate_overdue_approvals(engine, T0 + timedelta(minutes=30)) == []
    assert tk.escalate_overdue_approvals(engine, T0 + timedelta(minutes=61)) == [tid]
    assert status(engine, tid) == "escalated"
    tk.approve_escalated(engine, tid, "approved")
    assert status(engine, tid) == "approved"


def test_offer_goes_to_nearest_free_certified_engineer_and_skips_expired_cert(engine):
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, 30, T0)
    assert offer["engineer_id"] == "e2" and offer["expires_at"] == "2026-12-16T09:30:00Z"  # e4 has no valid cert


def test_accept_assigns_and_schedules_and_other_engineer_cannot_accept(engine):
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, 30, T0)
    with pytest.raises(tk.Conflict):
        tk.accept_offer(engine, offer["offer_id"], "e1", T0)
    listed, _ = tk.list_engineer_jobs(engine, "e2", 10, 0)  # the engineer finds the offer in the job list
    assert listed[0]["offer_id"] == offer["offer_id"] and listed[0]["offer_expires_at"] == "2026-12-16T09:30:00Z"
    assert tk.list_engineer_jobs(engine, "e1", 10, 0)[0] == []  # nobody else sees it
    assert tk.accept_offer(engine, offer["offer_id"], "e2", T0)["status"] == "accepted"
    assert status(engine, tid) == "scheduled"
    jobs, _ = tk.list_engineer_jobs(engine, "e2", 10, 0)
    assert jobs[0]["status"] == "scheduled" and jobs[0]["engineer_id"] == "e2" and "offer_id" not in jobs[0]


def test_accept_after_timeout_is_refused(engine):
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, 30, T0)
    with pytest.raises(tk.Conflict):
        tk.accept_offer(engine, offer["offer_id"], "e2", T0 + timedelta(minutes=31))


def test_reject_moves_to_next_engineer_and_third_refusal_escalates(engine):
    tid, _ = to_offered(engine)
    tk.make_offer(engine, tid, 30, T0)
    seen = []
    for _ in range(3):
        with engine.connect() as c:
            current = c.execute(text("SELECT offer_id, engineer_id FROM app.offers WHERE status = 'pending'")).one()
        seen.append(current.engineer_id)
        tk.reject_offer(engine, current.offer_id, current.engineer_id, "busy", 30, T0)
    assert len(set(seen)) == 3 and status(engine, tid) == "escalated"
    items, _ = tk.timeline(engine, RlsContext.system(), tid, 50, 0)
    assert sum(i["type"] == "offer.rejected" for i in items) == 3


def test_unanswered_offer_expires_and_next_engineer_gets_it(engine):
    tid, _ = to_offered(engine)
    first = tk.make_offer(engine, tid, 30, T0)
    assert tk.expire_offers(engine, 30, T0 + timedelta(minutes=10)) == 0
    assert tk.expire_offers(engine, 30, T0 + timedelta(minutes=31)) == 1
    with engine.connect() as c:
        row = c.execute(text("SELECT engineer_id FROM app.offers WHERE status = 'pending'")).one()
    assert row.engineer_id != first["engineer_id"]


def accepted_job(engine):
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, 30, T0)
    tk.accept_offer(engine, offer["offer_id"], "e2", T0)
    with engine.connect() as c:
        wo = c.execute(text("SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t"), {"t": tid}).scalar_one()
    return tid, wo


def test_full_finish_and_customer_review_closes(engine):
    tid, wo = accepted_job(engine)
    with pytest.raises(tk.Conflict):
        tk.start_job(engine, wo, "e1", T0)  # another engineer
    tk.start_job(engine, wo, "e2", T0)
    assert status(engine, tid) == "in_progress"
    with pytest.raises(tk.Conflict):
        tk.draft_log(engine, wo, "e2")  # no notes yet
    tk.save_notes(engine, wo, "e2", "Cleaned   the coil.\nChecked pressure.")
    draft = tk.draft_log(engine, wo, "e2")
    assert draft["summary"] == "Cleaned the coil. Checked pressure."
    assert tk.confirm_log(engine, wo, "e2", {**draft, "hours": 1.5})["hours"] == 1.5
    sent = []
    out = tk.request_review(engine, wo, "e2", 48, lambda u, k, m: sent.append((u, k)), T0)
    assert out["deadline_at"] == "2026-12-18T09:00:00Z" and sent == [("u-c1", "review.requested")]
    assert status(engine, tid) == "awaiting_review"
    with pytest.raises(PermissionError):
        tk.review(engine, wo, "c2", 5, None, True, T0)
    tk.review(engine, wo, "c1", 5, "great", True, T0)
    assert status(engine, tid) == "closed"


def test_review_not_fixed_reopens_the_job(engine):
    tid, wo = accepted_job(engine)
    tk.start_job(engine, wo, "e2", T0)
    tk.request_review(engine, wo, "e2", 48, None, T0)
    tk.review(engine, wo, "c1", 2, "still noisy", False, T0)
    assert status(engine, tid) == "triaged"  # a new round: triage and dispatch run again (see test_rework.py)
    with engine.connect() as c:
        assert c.execute(text("SELECT status FROM svc.work_orders WHERE wo_id = :w"), {"w": wo}).scalar_one() == "reworked"


def test_no_review_in_time_closes_flagged(engine):
    tid, wo = accepted_job(engine)
    tk.start_job(engine, wo, "e2", T0)
    tk.request_review(engine, wo, "e2", 48, None, T0)
    assert tk.close_unreviewed(engine, T0 + timedelta(hours=47)) == []
    assert tk.close_unreviewed(engine, T0 + timedelta(hours=49)) == [tid]
    assert status(engine, tid) == "closed"
    items, _ = tk.timeline(engine, RlsContext.system(), tid, 50, 0)
    closed = [i for i in items if i["type"] == "status.closed"]  # by type: real and test clocks mix in the order
    assert len(closed) == 1 and closed[0]["payload"]["flag"] == "no review"


def test_fix_failed_needs_a_reason_and_is_logged(engine):
    tid, wo = accepted_job(engine)
    tk.start_job(engine, wo, "e2", T0)
    with pytest.raises(tk.Conflict):
        tk.report_fix_failed(engine, wo, "e2", "  ", None)
    tk.report_fix_failed(engine, wo, "e2", "Followed the steps, fault stayed", "Replaced the sensor", T0 + timedelta(hours=1))
    items, _ = tk.timeline(engine, RlsContext.system(), tid, 50, 0)
    logged = [i for i in items if i["type"] == "fix.failed"]  # by type: real and test clocks mix in the order
    assert len(logged) == 1 and logged[0]["payload"]["actual_fix"] == "Replaced the sensor"


def test_customer_sees_only_own_tickets_and_board_groups_by_status(engine):
    new_ticket(engine)
    app_engine = make_engine(database_url_for_role(engine.url.render_as_string(hide_password=False), "app"))  # RLS applies to this login
    assert len(tk.list_tickets(app_engine, RlsContext(role="customer", customer_id="c1"), None, None, 10, 0)[0]) == 1
    assert tk.list_tickets(app_engine, RlsContext(role="customer", customer_id="c2"), None, None, 10, 0)[0] == []
    app_engine.dispose()
    cols = tk.board(engine, RlsContext(role="lead"))["columns"]
    assert [c["status"] for c in cols] == ["new"]
    with pytest.raises(tk.NotFound):
        tk.get_ticket(engine, RlsContext(role="lead"), "t-none")


def test_notices_reach_the_right_people(engine):
    with engine.begin() as c:
        c.execute(text("INSERT INTO app.roles VALUES ('lead','l')"))
        c.execute(text("INSERT INTO app.users (user_id, role, name) VALUES ('u-l1','lead','Lead One')"))
    sent = []
    notify = lambda u, k, m: sent.append((u, k))
    tid = new_ticket(engine)
    tk.triage(engine, tid)
    out = tk.route_by_cost(engine, tid, 900.0, 2.0, 500.0, MINUTES, T0, notify)
    assert sent == [("u-l1", "approval_needed")]
    tk.escalate_overdue_approvals(engine, T0 + timedelta(minutes=300), notify)
    assert sent[-1] == ("u-l1", "escalation") and out["approval_id"]
    tid2, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid2, 30, T0, notify)
    while offer is not None:  # each refusal passes the offer on; the third one escalates
        with engine.connect() as c:
            pending = c.execute(text("SELECT offer_id, engineer_id FROM app.offers WHERE status = 'pending'")).first()
        if pending is None:
            break
        tk.reject_offer(engine, pending.offer_id, pending.engineer_id, "busy", 30, T0, notify)
    assert sent[-1] == ("u-l1", "escalation") and status(engine, tid2) == "escalated"
    tid3, wo = accepted_job(engine)
    tk.start_job(engine, wo, "e2", T0)
    tk.request_review(engine, wo, "e2", 48, None, T0)
    tk.review(engine, wo, "c1", 5, None, True, T0, notify)
    assert sent[-1] == ("u-l1", "ticket_done") and status(engine, tid3) == "closed"


def test_the_offered_engineer_is_told_about_the_offer(engine):
    with engine.begin() as c:
        c.execute(text("INSERT INTO app.roles VALUES ('engineer','e') ON CONFLICT DO NOTHING"))
        for e in c.execute(text("SELECT engineer_id FROM svc.engineers")).scalars().all():
            c.execute(text("INSERT INTO app.users (user_id, role, name, engineer_id) VALUES (:u, 'engineer', 'E', :e)"),
                      {"u": f"u-{e}", "e": e})
    tid, _ = to_offered(engine)
    sent = []
    notify = lambda u, k, m: sent.append((u, k))
    first = tk.make_offer(engine, tid, 30, T0, notify)
    assert sent == [(f"u-{first['engineer_id']}", "job_assigned")]
    sent.clear()
    tk.reject_offer(engine, first["offer_id"], first["engineer_id"], "busy", 30, T0, notify)  # the next one is offered it
    with engine.connect() as c:
        second = c.execute(text("SELECT engineer_id FROM app.offers WHERE status = 'pending'")).scalar()
    assert second != first["engineer_id"] and sent == [(f"u-{second}", "job_assigned")]
