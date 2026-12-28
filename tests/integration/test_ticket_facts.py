"""What a ticket shows: the machine, the real closing time, who put it on hold, and who fixed this fault before."""
from datetime import timedelta

from sqlalchemy import text

from app.db.rls import RlsContext
from app.modules.agents import copilot_support
from app.modules.retrieval import cases
from app.modules.tickets import rework
from app.modules.tickets import service as tk
from tests.integration.test_ticket_lifecycle import T0, accepted_job, engine, new_ticket, status  # noqa: F401

LATER = T0 + timedelta(days=3)


def test_the_machine_is_in_the_ticket_and_the_job(engine):  # noqa: F811
    tid, _wo = accepted_job(engine)
    ticket = tk.get_ticket(engine, RlsContext.system(), tid)
    assert ticket["product_name"] == "Chiller X" and ticket["serial_no"] == "SN1"
    assert "Product: Chiller X / Serial SN1" in ticket["description"]
    job = tk.list_engineer_jobs(engine, "e2", 10, 0)[0][0]
    assert job["product_name"] == "Chiller X" and job["serial_no"] == "SN1"
    assert "ticket.product" in [i["type"] for i in tk.timeline(engine, RlsContext.system(), tid, 20, 0)[0]]


def test_a_closed_ticket_shows_when_it_closed(engine):  # noqa: F811
    tid, wo = accepted_job(engine)
    assert "closed_at" not in tk.get_ticket(engine, RlsContext.system(), tid)
    tk.start_job(engine, wo, "e2", T0)
    tk.request_review(engine, wo, "e2", 48, None, T0)
    tk.review(engine, wo, "c1", 5, None, True, T0)
    shown = tk.get_ticket(engine, RlsContext.system(), tid)
    assert shown["status"] == "closed" and shown["closed_at"].startswith("20")
    with engine.begin() as c:  # a later event on the ticket (a note, a reopen) must not move the closing time
        c.execute(text("INSERT INTO svc.ticket_events (event_id, ticket_id, type, payload, at) "
                       "VALUES ('ev-later', :t, 'note', '{}', now() + interval '5 days')"), {"t": tid})
    assert tk.get_ticket(engine, RlsContext.system(), tid)["closed_at"] == shown["closed_at"]


def test_the_lead_sees_every_ticket_on_hold_and_who_holds_it(engine):  # noqa: F811
    held, wo = accepted_job(engine)
    other = new_ticket(engine)
    tk.hold_job(engine, wo, "e2", "waiting for a part", "Waiting for a compressor", T0)
    lead = RlsContext.system()
    rows, _ = tk.list_tickets(engine, lead, None, None, 50, 0, True)
    assert [r["ticket_id"] for r in rows] == [held]
    hold = rows[0]["hold"]
    assert hold["category"] == "waiting for a part" and hold["reason"] == "Waiting for a compressor" and hold["engineer_name"] == "Near"
    everything, _ = tk.list_tickets(engine, lead, None, None, 50, 0)
    assert {r["ticket_id"] for r in everything} == {held, other}  # the filter is only a view: nothing else changes
    assert "hold" not in next(r for r in everything if r["ticket_id"] == other)
    tk.resume_job(engine, wo, "e2", LATER)
    assert tk.list_tickets(engine, lead, None, None, 50, 0, True)[0] == []


def test_fixed_before_names_the_engineer(engine):  # noqa: F811
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.work_orders_history (history_id, asset_id, fix, hours, closed_at, engineer_id) "
                       "VALUES ('WO-1','a1','Cleaned the coil',1.5, now(), 'e2')"))
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title) VALUES ('f1','m1','E1','Warm')"))
        c.execute(text("UPDATE svc.work_orders_history SET fault_id = 'f1'"))
    seen = cases.seen_before(engine, "f1", "m1", "none")
    assert seen["past_repairs"][0]["engineer_name"] == "Near"


def test_the_engineer_sees_jobs_handed_back_and_jobs_the_lead_moved(engine):  # noqa: F811
    handed, wo1 = accepted_job(engine)
    tk.hand_back(engine, wo1, "e2", "other", "Too far from the depot", T0)
    moved, _wo2 = accepted_job(engine)
    tk.lead_reassign(engine, moved, "e1", "Knows the site", now=T0)
    items, more = tk.engineer_reassignments(engine, "e2", 20, 0)
    by_ticket = {i["ticket_id"]: i for i in items}
    assert not more and by_ticket[handed]["kind"] == "handed_back" and by_ticket[handed]["reason"] == "Too far from the depot"
    assert by_ticket[moved]["kind"] == "moved" and by_ticket[moved]["reason"] == "Knows the site"
    assert by_ticket[moved]["product_name"] == "Chiller X" and by_ticket[moved]["serial_no"] == "SN1"
    assert tk.engineer_reassignments(engine, "e3", 20, 0)[0] == []  # nobody else sees them


def test_a_photo_that_was_read_when_it_came_in_is_not_read_again(engine):  # noqa: F811
    tid, wo = accepted_job(engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title) VALUES ('f9','m1','E126','X')"))
        c.execute(text("INSERT INTO app.uploads (upload_id, ticket_id, kind, status, blob_path) "
                       "VALUES ('up1', :t, 'photo', 'stored', 'nowhere/up1.jpg')"), {"t": tid})
        c.execute(text("INSERT INTO app.upload_analysis (upload_id, ticket_id, adapter, status, caption, ocr_text, "
                       "error_codes, unknown_codes) VALUES ('up1', :t, 'azure', 'read', 'A display', 'E126', "
                       "'[\"E126\"]', '[\"E999\"]')"), {"t": tid})

    class NeverCalled:  # the model must not be asked: the blob does not even exist
        def __getattr__(self, name):
            raise AssertionError("the photo was read again")

    codes, note, words = copilot_support.read_photo(engine, NeverCalled(), wo, "up1")
    assert codes == ["E126", "E999"] and "E999" in note and "A display" in words
    with engine.begin() as c:
        row = c.execute(text("SELECT 1 FROM svc.work_orders WHERE wo_id = :w"), {"w": wo}).first()
        assert row
        context = rework.context_of(c, type("R", (), {"from_wo_id": wo, "ticket_id": tid, "round": 2,
                                                       "customer_text": "still noisy", "stars": 2, "brief": None}))
    assert context["photos"][0]["error_codes"] == ["E126"]
    assert "Earlier photo shows: A display Error code E126." in rework.as_text(context, 2000)
