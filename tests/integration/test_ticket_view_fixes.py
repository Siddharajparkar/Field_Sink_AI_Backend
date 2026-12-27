"""What tickets and jobs show: the person, the company and the site; no engineer on a job that is only offered; a name
in "Fixed before" whenever one can be found; and the set-up and travel part of a visit."""
from sqlalchemy import text

from app.db.rls import RlsContext
from app.modules.agents import facts
from app.modules.retrieval import cases
from app.modules.tickets import service as tk
from tests.integration.test_ticket_lifecycle import T0, accepted_job, engine, new_ticket, to_offered  # noqa: F401


def test_a_ticket_says_who_it_is_for_their_company_and_the_site(engine):  # noqa: F811
    with engine.begin() as c:
        c.execute(text("INSERT INTO app.users (user_id, role, name) VALUES ('u-raj', 'customer', 'Raj Mehta')"))
    older = new_ticket(engine)  # raised with no record of who: the customer's contact
    raised = tk.create_ticket(engine, "c1", "a1", "Chiller not cooling", "high", raised_by="u-raj")["ticket_id"]
    shown = {t["ticket_id"]: t for t in tk.list_tickets(engine, RlsContext.system(), None, None, 50, 0)[0]}
    assert shown[older]["customer_name"] == "Ann" and shown[raised]["customer_name"] == "Raj Mehta"
    for t in shown.values():
        assert t["customer_org"] == "Acme" and t["site_address"] == "Pune"
    one = tk.get_ticket(engine, RlsContext.system(), raised)
    assert (one["customer_name"], one["customer_org"], one["site_address"]) == ("Raj Mehta", "Acme", "Pune")


def test_the_engineers_job_has_the_person_the_company_and_the_site(engine):  # noqa: F811
    accepted_job(engine)
    job = tk.list_engineer_jobs(engine, "e2", 10, 0)[0][0]
    assert (job["customer_name"], job["customer_org"], job["site_address"]) == ("Ann", "Acme", "Pune")


def test_an_offered_ticket_has_no_engineer_yet_only_who_it_is_offered_to(engine):  # noqa: F811
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, 30, T0)
    shown = tk.get_ticket(engine, RlsContext.system(), tid)
    assert "engineer_name" not in shown and shown["offered_to"]  # one name is enough: it is still not allocated
    tk.accept_offer(engine, offer["offer_id"], "e2", T0)
    after = tk.get_ticket(engine, RlsContext.system(), tid)
    assert after["engineer_name"] == "Near" and "offered_to" not in after


def test_fixed_before_finds_the_engineer_from_an_accepted_offer_and_never_returns_a_blank(engine):  # noqa: F811
    _tid, wo = accepted_job(engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title) VALUES ('f1','m1','E1','Warm')"))
        c.execute(text("INSERT INTO svc.work_orders_history (history_id, asset_id, fault_id, fix, hours, closed_at) "
                       "VALUES (:h, 'a1', 'f1', 'Cleaned the coil', 1.5, now())"), {"h": f"hist-{wo}"})
        c.execute(text("UPDATE svc.work_orders SET engineer_id = NULL WHERE wo_id = :w"), {"w": wo})
    assert cases.seen_before(engine, "f1", "m1", "none")["past_repairs"][0]["engineer_name"] == "Near"  # the accepted offer
    with engine.begin() as c:  # a name of only spaces is no name
        c.execute(text("UPDATE svc.engineers SET name = '   ' WHERE engineer_id = 'e2'"))
        c.execute(text("UPDATE svc.work_orders_history SET engineer_id = 'e2'"))
    assert cases.seen_before(engine, "f1", "m1", "none")["past_repairs"][0]["engineer_name"] is None


def test_a_visit_has_set_up_time_and_the_road_to_the_site(engine):  # noqa: F811
    _tid, wo = accepted_job(engine)
    job = facts.job_facts(engine, wo, "e2")["job"]
    trip = facts.trip(engine, job, "e2")
    assert trip["setup_minutes"] == 20  # the default of visit.setup_minutes
    # depot d1 (18.50, 73.80) to site s1 (18.52, 73.85): about 5.6 km in a straight line, 1.3 times that by road
    assert 6.5 < trip["travel_km"] < 8.5 and trip["travel_minutes"] == round(trip["travel_km"] / 40 * 60)
    with engine.begin() as c:
        c.execute(text("UPDATE svc.sites SET lat = NULL"))
    assert "travel_km" not in facts.trip(engine, job, "e2")  # no position, no guess
