"""AI reassignment (B1): the model chooses, every way an offer ends goes to another engineer, the lead sees why."""
import json
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.db.rls import RlsContext
from app.modules.agents import dispatch
from app.modules.tickets import service as tk
from app.providers.llm.fake import FakeLLM
from tests.integration.test_ticket_lifecycle import T0, engine, status, to_offered  # noqa: F401


def pending(engine):  # noqa: F811
    with engine.connect() as c:
        return c.execute(text("SELECT * FROM app.offers WHERE status = 'pending'")).all()


def model_says(monkeypatch, *replies):
    from app.providers import registry as providers

    llm = FakeLLM(list(replies))
    real = providers.get_adapter
    monkeypatch.setattr(providers, "get_adapter", lambda port: llm if port == "llm" else real(port))


def test_the_models_choice_is_offered_with_its_reason_and_an_invented_one_is_refused(engine, monkeypatch):  # noqa: F811
    tid, _ = to_offered(engine)
    model_says(monkeypatch, json.dumps({"engineer_id": "nobody", "why": "made up"}),
               json.dumps({"engineer_id": "e1", "why": "Knows this machine."}))
    offer = tk.make_offer(engine, tid, now=T0)
    assert offer["engineer_id"] == "e1"
    row = pending(engine)[0]
    assert row.chosen_why == "Knows this machine." and row.expires_at - T0 == timedelta(minutes=1440)
    assert tk.make_offer(engine, tid, now=T0)["offer_id"] == offer["offer_id"]  # asked again: still one offer
    assert len(pending(engine)) == 1


def test_a_critical_job_waits_one_hour_and_no_usable_answer_goes_to_the_lead(engine, monkeypatch):  # noqa: F811
    tid, _ = to_offered(engine)
    with engine.begin() as c:
        c.execute(text("UPDATE svc.tickets SET priority = 'critical' WHERE ticket_id = :t"), {"t": tid})
    monkeypatch.setattr("app.modules.tickets.schedule.on_shift_hours", lambda now, cfg: False)  # at night
    with engine.begin() as c:
        c.execute(text("INSERT INTO app.roles VALUES ('lead','l')"))
        c.execute(text("INSERT INTO app.users (user_id, role, name) VALUES ('u-l1','lead','Lead One')"))
    told = []
    tk.make_offer(engine, tid, now=T0, notify=lambda user, kind, message: told.append(message))
    assert pending(engine)[0].expires_at - T0 == timedelta(minutes=60)  # offered at night too, and the lead is told
    assert any("outside working hours" in m for m in told)
    other, _ = to_offered(engine)
    model_says(monkeypatch, "I do not know", "still not JSON", "no")
    assert tk.make_offer(engine, other, now=T0) is None and status(engine, other) == "escalated"


def test_the_model_sees_earlier_reasons_and_no_names(engine, monkeypatch):  # noqa: F811
    tid, _ = to_offered(engine)
    first = tk.make_offer(engine, tid, now=T0)
    seen = {}

    def choose(engine_, ticket_id, candidates):
        seen["job"], seen["candidates"] = dispatch._job(engine_, ticket_id), candidates
        return candidates[0]["engineer_id"], "next"

    tk.reject_offer(engine, first["offer_id"], first["engineer_id"], "The site is too far for me", now=T0,
                    category="too far", assign=lambda t: tk.make_offer(engine, t, now=T0, choose=choose))
    assert seen["job"]["earlier_attempts"][0]["reason"] == "The site is too far for me"
    assert first["engineer_id"] not in [c["engineer_id"] for c in seen["candidates"]]
    assert "name" not in seen["candidates"][0] and pending(engine)[0].engineer_id != first["engineer_id"]


def test_declining_needs_a_known_category_and_a_reason(engine):  # noqa: F811
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, now=T0)
    for category, reason in (("too far", "  "), ("because", "no")):
        with pytest.raises(tk.Conflict):
            tk.reject_offer(engine, offer["offer_id"], offer["engineer_id"], reason, now=T0, category=category)
    assert len(pending(engine)) == 1


def test_no_answer_reminds_once_then_moves_on_after_the_time_for_its_priority(engine):  # noqa: F811
    tid, _ = to_offered(engine)
    first = tk.make_offer(engine, tid, now=T0)
    sent = []
    notify = lambda user, kind, message: sent.append(message)
    assert tk.remind_offers(engine, 30, T0 + timedelta(hours=1), notify) == 0
    assert tk.remind_offers(engine, 30, T0 + timedelta(minutes=1420), notify) == 1
    assert tk.remind_offers(engine, 30, T0 + timedelta(minutes=1430), notify) == 0
    assert tk.expire_offers(engine, now=T0 + timedelta(hours=23), notify=notify) == 0
    assert tk.expire_offers(engine, now=T0 + timedelta(hours=25), notify=notify) == 1
    assert pending(engine)[0].engineer_id != first["engineer_id"]


def test_an_accepted_job_is_handed_back_and_offered_again_until_the_visit_starts(engine):  # noqa: F811
    tid, _ = to_offered(engine)
    offer = tk.make_offer(engine, tid, now=T0)
    tk.accept_offer(engine, offer["offer_id"], offer["engineer_id"], T0)
    tk.hand_back(engine, offer["wo_id"], offer["engineer_id"], "on leave or unwell", "I am unwell", now=T0)
    again = pending(engine)[0]
    assert again.engineer_id != offer["engineer_id"] and status(engine, tid) == "offered"
    with pytest.raises(tk.Conflict):  # it is no longer theirs
        tk.start_job(engine, offer["wo_id"], offer["engineer_id"], T0)
    tk.accept_offer(engine, again.offer_id, again.engineer_id, T0)
    tk.start_job(engine, offer["wo_id"], again.engineer_id, T0)
    with pytest.raises(tk.Conflict):
        tk.hand_back(engine, offer["wo_id"], again.engineer_id, "other", "too late", now=T0)


def test_the_lead_sees_the_whole_chain_and_can_choose_another_engineer(engine):  # noqa: F811
    tid, _ = to_offered(engine)
    first = tk.make_offer(engine, tid, now=T0)
    tk.reject_offer(engine, first["offer_id"], first["engineer_id"], "Fully booked", now=T0, category="busy")
    second = pending(engine)[0]
    other = next(e for e in ("e1", "e2", "e3") if e not in (first["engineer_id"], second.engineer_id))
    with pytest.raises(tk.Conflict):
        tk.lead_reassign(engine, tid, "e4", "no valid certificate", now=T0)
    assert other in [e["engineer_id"] for e in tk.eligible_engineers(engine, tid, T0)]
    tk.lead_reassign(engine, tid, other, "Knows the site", now=T0)
    assert [p.engineer_id for p in pending(engine)] == [other]
    items, _ = tk.reassignment_history(engine, 10, 0)
    chain = items[0]["offers"]
    assert items[0]["ticket_id"] == tid and [o["status"] for o in chain] == ["rejected", "withdrawn", "pending"]
    assert chain[0]["reason"] == "Fully booked" and chain[2]["chosen_why"] == "Chosen by the lead: Knows the site"


def test_the_customer_sees_that_offers_happened_but_not_who_or_why(engine):  # noqa: F811
    tid, _ = to_offered(engine)
    first = tk.make_offer(engine, tid, now=T0)
    tk.reject_offer(engine, first["offer_id"], first["engineer_id"], "Private reason", now=T0, category="other")
    items, _ = tk.timeline(engine, RlsContext(role="customer", customer_id="c1"), tid, 50, 0)
    offers = [i for i in items if i["type"].startswith("offer.")]
    assert offers and all(i["payload"] == {} for i in offers) and "Private reason" not in json.dumps(items)
