"""First come, first served: a new job goes to every qualified engineer who is free; the first to accept gets it."""
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text

from app.db.rls import RlsContext
from app.modules.tickets import service as tk
from tests.integration.test_ticket_lifecycle import T0, engine, status, to_offered  # noqa: F401  (engine is a fixture)

QUALIFIED = {"e1", "e2", "e3", "e5"}  # e4's certificate has run out


def rows(db, sql, **args):
    with db.connect() as c:
        return c.execute(text(sql), args).all()


def pending(db):
    return {r.engineer_id for r in rows(db, "SELECT engineer_id FROM app.offers WHERE status = 'pending'")}


def test_a_new_job_goes_to_every_qualified_free_engineer(engine, fcfs_offers):  # noqa: F811
    tid, _ = to_offered(engine)
    first = tk.make_offer(engine, tid, 30, T0)
    assert first["mode"] == "fcfs" and pending(engine) == QUALIFIED
    assert tk.make_offer(engine, tid, 30, T0)["offer_id"] in {r.offer_id for r in rows(engine, "SELECT offer_id FROM app.offers")}
    assert len(rows(engine, "SELECT 1 FROM app.offers")) == 4  # asked again: no second wave
    assert rows(engine, "SELECT scheduled_at FROM svc.work_orders")[0].scheduled_at is None  # nothing is booked yet
    for engineer in QUALIFIED:  # the job is on each engineer's own board, marked as open to all
        jobs, _ = tk.list_engineer_jobs(engine, engineer, 10, 0)
        assert jobs[0]["offer_mode"] == "fcfs" and jobs[0]["offer_id"]
    assert tk.list_engineer_jobs(engine, "e4", 10, 0)[0] == []
    ticket = tk.get_ticket(engine, RlsContext.system(), tid)
    assert sorted(ticket["offered_to"]) == ["Busy", "Far", "Near", "Spare"]  # the lead sees who was asked
    events = [i["type"] for i in tk.timeline(engine, RlsContext.system(), tid, 50, 0)[0]]
    assert "offer.broadcast" in events


def test_the_first_to_accept_gets_the_job_and_the_others_lose_it(engine, fcfs_offers):  # noqa: F811
    tid, _ = to_offered(engine)
    tk.make_offer(engine, tid, 30, T0)
    mine = {r.engineer_id: r.offer_id for r in rows(engine, "SELECT engineer_id, offer_id FROM app.offers")}
    told = []
    assert tk.accept_offer(engine, mine["e2"], "e2", T0, notify=lambda u, k, m: told.append(k))["status"] == "accepted"
    assert status(engine, tid) == "scheduled"
    wo = rows(engine, "SELECT engineer_id, status FROM svc.work_orders")[0]
    assert wo.engineer_id == "e2" and wo.status == "scheduled"
    assert pending(engine) == set()
    assert {r.engineer_id for r in rows(engine, "SELECT engineer_id FROM app.offers WHERE status = 'withdrawn'")} == QUALIFIED - {"e2"}
    assert len(rows(engine, "SELECT 1 FROM app.offers WHERE status = 'accepted'")) == 1
    for other in QUALIFIED - {"e2"}:
        assert tk.list_engineer_jobs(engine, other, 10, 0)[0] == []  # gone from their boards
        with pytest.raises(tk.Conflict, match="already taken by another engineer"):
            tk.accept_offer(engine, mine[other], other, T0)
    assert "offer.taken" in [i["type"] for i in tk.timeline(engine, RlsContext.system(), tid, 50, 0)[0]]
    assert tk.get_ticket(engine, RlsContext.system(), tid)["engineer_name"] == "Near"


def test_two_engineers_accepting_at_the_same_moment_give_one_winner(engine, fcfs_offers):  # noqa: F811
    tid, _ = to_offered(engine)
    tk.make_offer(engine, tid, 30, T0)
    mine = {r.engineer_id: r.offer_id for r in rows(engine, "SELECT engineer_id, offer_id FROM app.offers")}
    gate = threading.Barrier(4)

    def accept(engineer):
        gate.wait()
        try:
            return tk.accept_offer(engine, mine[engineer], engineer, T0)["status"]
        except tk.Conflict as exc:
            return str(exc)

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(accept, ["e1", "e2", "e3", "e5"]))
    assert results.count("accepted") == 1
    assert all("already taken" in r for r in results if r != "accepted")
    assert len(rows(engine, "SELECT 1 FROM app.offers WHERE status = 'accepted'")) == 1
    assert len(rows(engine, "SELECT 1 FROM svc.work_orders WHERE engineer_id IS NOT NULL")) == 1


def test_a_decline_ends_only_that_engineers_offer(engine, fcfs_offers):  # noqa: F811
    tid, _ = to_offered(engine)
    tk.make_offer(engine, tid, 30, T0)
    mine = {r.engineer_id: r.offer_id for r in rows(engine, "SELECT engineer_id, offer_id FROM app.offers")}
    tk.reject_offer(engine, mine["e1"], "e1", "busy", 30, T0, category="other")
    assert pending(engine) == QUALIFIED - {"e1"} and status(engine, tid) == "offered"


def test_when_everyone_declines_the_lead_decides(engine, fcfs_offers):  # noqa: F811
    tid, _ = to_offered(engine)
    tk.make_offer(engine, tid, 30, T0)
    for r in rows(engine, "SELECT engineer_id, offer_id FROM app.offers"):
        tk.reject_offer(engine, r.offer_id, r.engineer_id, "busy", 30, T0, category="other")
    assert status(engine, tid) == "escalated"  # nobody left to ask: no guessing, a person decides


def test_when_nobody_answers_the_model_offers_it_again_to_one_who_did_not_say_no(engine, fcfs_offers):  # noqa: F811
    tid, _ = to_offered(engine)
    tk.make_offer(engine, tid, 30, T0)
    assert tk.expire_offers(engine, 30, T0 + tk.timedelta(minutes=31)) == 4
    again = rows(engine, "SELECT engineer_id, mode FROM app.offers WHERE status = 'pending'")
    assert len(again) == 1 and again[0].mode == "ranked" and again[0].engineer_id in QUALIFIED
    assert status(engine, tid) == "offered"


def test_with_only_one_qualified_engineer_the_offer_is_direct(engine, fcfs_offers):  # noqa: F811
    with engine.begin() as c:
        c.execute(text("DELETE FROM svc.engineer_skills WHERE engineer_id <> 'e2'"))
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, 30, T0)
    assert offer["mode"] == "ranked" and offer["engineer_id"] == "e2" and pending(engine) == {"e2"}


def test_the_setting_can_keep_the_model_choice_for_the_first_offer(engine, fcfs_offers, monkeypatch):  # noqa: F811
    monkeypatch.setattr(tk, "first_offer_mode", lambda: "ranked")
    tid, _ = to_offered(engine)
    assert tk.make_offer(engine, tid, 30, T0)["mode"] == "ranked" and len(pending(engine)) == 1


def test_if_the_winner_hands_the_job_back_those_who_were_too_late_can_be_asked_again(engine, fcfs_offers):  # noqa: F811
    tid, _ = to_offered(engine)
    tk.make_offer(engine, tid, 30, T0)
    mine = {r.engineer_id: r.offer_id for r in rows(engine, "SELECT engineer_id, offer_id FROM app.offers")}
    tk.accept_offer(engine, mine["e2"], "e2", T0)
    wo = rows(engine, "SELECT wo_id FROM svc.work_orders")[0].wo_id
    tk.hand_back(engine, wo, "e2", "other", "Cannot make it", T0)
    again = rows(engine, "SELECT engineer_id, mode FROM app.offers WHERE status = 'pending'")
    assert len(again) == 1 and again[0].mode == "ranked" and again[0].engineer_id in QUALIFIED - {"e2"}
