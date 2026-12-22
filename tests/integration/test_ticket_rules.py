"""Ticket rules (B4): open-ticket limits, feedback only while the work awaits the customer, job on hold, lead hold."""
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.modules.tickets import service as tk
from tests.integration.test_ticket_lifecycle import T0, accepted_job, engine, to_offered  # noqa: F401


def status(engine, wo):  # noqa: F811
    with engine.connect() as c:
        return c.execute(text("SELECT status FROM svc.work_orders WHERE wo_id = :w"), {"w": wo}).scalar_one()


def test_one_open_ticket_per_machine_and_fault_and_ten_per_customer(engine, real_open_limits):  # noqa: F811
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title) VALUES ('f1','m1','E1','a'),('f2','m1','E2','b')"))
        c.execute(text("INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) "
                       "SELECT 'x' || g, 's1', 'm1', 'SX' || g FROM generate_series(1, 12) g"))
    first = tk.create_ticket(engine, "c1", "a1", "Not cooling", fault_id="f1")
    with pytest.raises(tk.OpenLimit) as same:
        tk.create_ticket(engine, "c1", "a1", "Not cooling again", fault_id="f1")
    assert same.value.ticket_id == first["ticket_id"]
    with pytest.raises(tk.OpenLimit):  # no fault named: counts as the same
        tk.create_ticket(engine, "c1", "a1", "Strange noise")
    tk.create_ticket(engine, "c1", "a1", "A different fault", fault_id="f2")  # another fault, another ticket
    for n in range(1, 9):
        tk.create_ticket(engine, "c1", f"x{n}", "Fault")
    with pytest.raises(tk.OpenLimit) as many:
        tk.create_ticket(engine, "c1", "x9", "One too many")
    assert many.value.ticket_id is None and "10 open" in str(many.value)
    with engine.begin() as c:  # closing one frees a place
        c.execute(text("UPDATE svc.tickets SET status = 'closed' WHERE ticket_id = :t"), {"t": first["ticket_id"]})
    tk.create_ticket(engine, "c1", "x9", "Now allowed")


def test_feedback_only_between_the_engineers_finish_and_the_customers_close(engine):  # noqa: F811
    tid, wo = accepted_job(engine)
    with pytest.raises(tk.Conflict):  # nothing is done yet
        tk.add_feedback(engine, tid, "c1", 5, "great")
    tk.start_job(engine, wo, "e2", now=T0)
    with pytest.raises(tk.Conflict):
        tk.add_feedback(engine, tid, "c1", 5, None)
    tk.request_review(engine, wo, "e2", 48, now=T0)
    assert tk.add_feedback(engine, tid, "c1", 4, "good")["rating"] == 4
    tk.review(engine, wo, "c1", 5, None, True, now=T0 + timedelta(hours=1))
    with pytest.raises(tk.Conflict):  # closed by the customer: no more feedback
        tk.add_feedback(engine, tid, "c1", 1, "late")


def test_an_engineer_puts_a_job_on_hold_and_resumes_it(engine):  # noqa: F811
    tid, wo = accepted_job(engine)
    told = []
    notify = lambda user, kind, message: told.append((kind, message))
    with pytest.raises(tk.Conflict):
        tk.hold_job(engine, wo, "e2", "waiting for a part", "", now=T0)  # a reason is needed
    with pytest.raises(tk.Conflict):
        tk.hold_job(engine, wo, "e2", "no such category", "x", now=T0)
    with pytest.raises(tk.Conflict):
        tk.hold_job(engine, wo, "e1", "waiting for a part", "x", now=T0)  # someone else's job
    tk.hold_job(engine, wo, "e2", "waiting for a part", "Compressor part ordered", now=T0, notify=notify)
    assert status(engine, wo) == "on_hold"
    with pytest.raises(tk.Conflict):  # a held job cannot be started or finished
        tk.start_job(engine, wo, "e2", now=T0)
    with pytest.raises(tk.Conflict):
        tk.hold_job(engine, wo, "e2", "other", "again", now=T0)
    with engine.connect() as c:  # the customer's timeline shows it is on hold, not why
        shown = c.execute(text(tk._CUSTOMER_TIMELINE), {"t": tid, "n": 50, "o": 0}).all()
    held = next(r for r in shown if r.type == "job.on_hold")
    assert held.payload == {}
    tk.resume_job(engine, wo, "e2", now=T0, notify=notify)
    assert status(engine, wo) in ("assigned", "scheduled")
    tk.start_job(engine, wo, "e2", now=T0)
    tk.hold_job(engine, wo, "e2", "safety concern", "Gas smell", now=T0)  # also while the visit is going on
    tk.resume_job(engine, wo, "e2", now=T0)
    assert status(engine, wo) == "in_progress"
    with pytest.raises(tk.Conflict):
        tk.resume_job(engine, wo, "e2", now=T0)  # not on hold any more


def test_the_leads_hold_keeps_an_approval_from_escalating(engine):  # noqa: F811
    tid, _ = to_offered(engine, cost=900.0)
    with engine.connect() as c:
        approval = c.execute(text("SELECT approval_id FROM app.approvals WHERE ticket_id = :t"), {"t": tid}).scalar_one()
    tk.decide_approval(engine, approval, "hold", "waiting for the customer", "u-lead", now=T0 + timedelta(minutes=1))
    assert tk.escalate_overdue_approvals(engine, now=T0 + timedelta(days=30)) == []  # held: never overdue
    with engine.connect() as c:
        assert c.execute(text("SELECT status FROM app.approvals WHERE approval_id = :a"), {"a": approval}).scalar_one() == "pending"
    assert tk.decide_approval(engine, approval, "approve", None, "u-lead", now=T0 + timedelta(days=31))["status"] == "approved"


def test_a_notice_carries_the_ticket_it_is_about(engine):  # noqa: F811
    from app.modules.notifications.service import NotificationService

    notices = NotificationService(engine=engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO app.roles VALUES ('lead','l')"))
        c.execute(text("INSERT INTO app.users (user_id, role, name) VALUES ('u-l1','lead','Lead One')"))
    tid, wo = accepted_job(engine)
    notify = lambda user, kind, message: notices.create(user, kind, message)
    tk.hold_job(engine, wo, "e2", "waiting for a part", "Part ordered", now=T0, notify=notify)
    lead = notices.list_for("u-l1")
    assert next(n.payload for n in lead if n.kind == "escalation") == {"ticket_id": tid, "wo_id": wo}
    assert notices.list_for("u-c1")[0].kind == "job_on_hold" and notices.list_for("u-c1")[0].payload == {"ticket_id": tid, "wo_id": wo}


def test_the_engineer_sees_open_jobs_solved_jobs_and_a_calendar(engine):  # noqa: F811
    from datetime import UTC, datetime

    _, wo = accepted_job(engine)
    assert [j["wo_id"] for j in tk.list_engineer_jobs(engine, "e2", 10, 0, "open")[0]] == [wo]
    assert tk.list_engineer_jobs(engine, "e2", 10, 0, "solved")[0] == []
    assert tk.list_engineer_jobs(engine, "e2", 10, 0)[0][0]["summary"] == "Chiller not cooling"
    with pytest.raises(tk.Conflict):
        tk.list_engineer_jobs(engine, "e2", 10, 0, "nonsense")
    zone = UTC
    with engine.begin() as c:
        c.execute(text("UPDATE svc.work_orders SET scheduled_at = :s WHERE wo_id = :w"),
                  {"s": datetime(2026, 12, 17, 6, 0, tzinfo=UTC), "w": wo})
    cal = tk.engineer_calendar(engine, "e2", datetime(2026, 12, 16).date(), datetime(2026, 12, 20).date(), zone)
    assert [(d["date"], [j["wo_id"] for j in d["jobs"]]) for d in cal["days"]] == [("2026-12-17", [wo])]
    assert tk.engineer_calendar(engine, "e2", datetime(2026, 12, 18).date(), datetime(2026, 12, 20).date(), zone)["days"] == []
    with engine.begin() as c:
        c.execute(text("UPDATE svc.work_orders SET status = 'closed' WHERE wo_id = :w"), {"w": wo})
    assert [j["wo_id"] for j in tk.list_engineer_jobs(engine, "e2", 10, 0, "solved")[0]] == [wo]
    assert tk.list_engineer_jobs(engine, "e2", 10, 0, "open")[0] == []
