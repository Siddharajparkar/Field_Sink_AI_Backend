"""B6: the visit pack lists the parts the estimate counted, and earlier repairs say who did what."""
from sqlalchemy import text

from app.modules.agents import facts
from app.modules.retrieval import cases
from app.modules.tickets import service as tk
from tests.integration.test_ticket_lifecycle import MINUTES, T0, engine, new_ticket  # noqa: F401


def test_parts_the_estimate_counted_are_in_the_visit_pack_even_without_a_fault_link(engine):  # noqa: F811
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.parts (part_id, part_no, name, unit_cost) VALUES ('p9','FAN-9','Fan motor',120)"))
        c.execute(text("INSERT INTO svc.stock (depot_id, part_id, qty) VALUES ('d1','p9',3)"))
    tid = new_ticket(engine)
    tk.triage(engine, tid, priority="high")  # no fault found: the catalogue links no parts
    out = tk.route_by_cost(engine, tid, 120.0, 2.0, 500.0, MINUTES, T0, parts=[{"part_no": "FAN-9", "qty": 2}])
    with engine.connect() as c:
        wo = c.execute(text("SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t"), {"t": tid}).scalar_one()
    with engine.begin() as c:
        c.execute(text("UPDATE svc.work_orders SET engineer_id = 'e2' WHERE wo_id = :w"), {"w": wo})
    found = facts.job_facts(engine, wo, "e2")
    assert [(p["part_no"], p["qty"], int(p["in_stock"])) for p in found["parts"]] == [("FAN-9", 2, 3)]
    assert out["wo_id"] == wo


def test_earlier_repairs_say_who_fixed_it_and_what_was_done(engine):  # noqa: F811
    tid = new_ticket(engine)
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title) VALUES ('f1','m1','E1','No cooling')"))
        c.execute(text("INSERT INTO svc.root_causes (root_cause_id, fault_id, description) VALUES ('r1','f1','Worn fan belt')"))
        c.execute(text("INSERT INTO svc.parts (part_id, part_no, name) VALUES ('p1','BELT-1','Fan belt')"))
        c.execute(text("INSERT INTO svc.work_orders (wo_id, ticket_id, engineer_id, status) VALUES ('wo-old', :t, 'e2', 'closed')"),
                  {"t": tid})
        c.execute(text("INSERT INTO svc.work_order_parts (wo_id, part_id, qty) VALUES ('wo-old','p1',2)"))
        c.execute(text("INSERT INTO svc.work_orders_history (history_id, asset_id, fault_id, root_cause_id, fix, hours, closed_at) "
                       "VALUES ('hist-wo-old','a1','f1','r1','Replaced the fan belt', 1.5, now())"))
        c.execute(text("INSERT INTO svc.work_orders_history (history_id, asset_id, fault_id, fix, hours, closed_at) "
                       "VALUES ('imported-1','a1','f1','Cleaned the filter', 1, now() - interval '1 day')"))
    seen = cases.seen_before(engine, "f1", "m1", tid)
    first, older = seen["past_repairs"]
    assert (first["engineer_name"], first["fix"], first["root_cause"], first["parts_used"], first["ticket_id"]) == (
        "Near", "Replaced the fan belt", "Worn fan belt", ["Fan belt x2"], tid)
    assert older["engineer_name"] is None and older["fix"] == "Cleaned the filter"  # imported rows have no work order
    assert seen["times"] == 2
