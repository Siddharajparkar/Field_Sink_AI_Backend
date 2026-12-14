"""Learning loop and fast path on a real PostgreSQL: tasks 560 to 565, 194b, 624, 625, 628, 630 to 633."""
import json

import psycopg
import pytest

from app.db.session import make_engine
from app.modules.feedback import service as feedback
from app.modules.learning import service as learning
from app.modules.retrieval import cases
from app.modules.retrieval.fastpath import service as fastpath
from app.modules.retrieval.service import search, similar_cases
from app.providers.embedder.fake import FakeEmbedder
from app.providers.llm.fake import FakeLLM
from tests.integration.test_database import init_roles
from tests.integration.test_retrieval_hybrid import CUSTOMER, ENGINEER
from tests.support import database_url_for_role, make_config, run_alembic

EMBED = FakeEmbedder()


class WordEmbedder:
    """Counts words, so a reworded sentence stays close (the Fake embedder is a hash and cannot show that)."""

    def embed(self, texts):
        out = []
        for value in texts:
            vector = [0.0] * 256
            for word in value.lower().split():
                vector[sum(map(ord, word.strip(".,+"))) % 256] += 1.0
            out.append(vector)
        return out
VISIT = {"symptoms": "belt does not start", "root_cause": "Connector J4 loose, reported by Asha Verma +91 98765 43210",
         "fix_steps": ["Switch off the mains", "Reseat connector J4"], "hours": 1.5}


@pytest.fixture
def db(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    admin = psycopg.connect(scratch_db, autocommit=True)
    for sql in [
        "INSERT INTO svc.product_models (model_id, name) VALUES ('m1', 'Scanner 1')",
        "INSERT INTO svc.fault_codes (fault_id, model_id, code) VALUES ('f1','m1','E126'), ('f2','m1','E200')",
        "INSERT INTO svc.parts (part_id, part_no) VALUES ('p1','P-10023')",
        "INSERT INTO svc.customers (customer_id, name) VALUES ('c1', 'Northgate Airport')",
        "INSERT INTO svc.customer_contacts (contact_id, customer_id, name) VALUES ('k1','c1','Asha Verma')",
        "INSERT INTO svc.sites (site_id, customer_id) VALUES ('s1', 'c1')",
        "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','x1')",
        "INSERT INTO svc.depots (depot_id) VALUES ('d1')",
        "INSERT INTO svc.engineers (engineer_id, depot_id, name) VALUES ('e1','d1','Ravi Nair')",
    ]:
        admin.execute(sql)
    engine = make_engine(database_url_for_role(scratch_db, "app"))
    ingest = make_engine(database_url_for_role(scratch_db, "ingest"))
    yield engine, ingest, admin
    admin.close()
    engine.dispose()
    ingest.dispose()


def close_work_order(admin, n, visit=VISIT, status="closed", fault="f1"):
    admin.execute("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, fault_id, status, summary) "
                  "VALUES (%s,'c1','a1',%s,'closed','stopped')", (f"t{n}", fault))
    admin.execute("INSERT INTO svc.work_orders (wo_id, ticket_id, engineer_id, status) VALUES (%s,%s,'e1',%s)",
                  (f"w{n}", f"t{n}", status))
    admin.execute("INSERT INTO app.visits (visit_id, wo_id) VALUES (%s,%s)", (f"v{n}", f"w{n}"))
    admin.execute("INSERT INTO app.visit_logs (log_id, visit_id, structured) VALUES (%s,%s,%s)",
                  (f"l{n}", f"v{n}", json.dumps(visit)))
    admin.execute("INSERT INTO svc.work_order_parts (wo_id, part_id) VALUES (%s,'p1')", (f"w{n}",))
    return f"w{n}"


def one(admin, sql, *args):
    return admin.execute(sql, args).fetchone()


def test_closing_enqueues_exactly_one_job(db):
    engine, _, admin = db
    assert learning.on_work_order_closed(engine, "w1")
    assert learning.on_work_order_closed(engine, "w1") is None
    assert one(admin, "SELECT count(*) FROM app.jobs WHERE type = 'learn_case'")[0] == 1


def test_a_case_is_built_without_personal_data_and_duplicates_are_only_linked(db):
    engine, _, admin = db
    first = learning.learn_from_work_order(engine, close_work_order(admin, 1), EMBED)
    assert first.outcome == "candidate"
    status, summary, fix = one(admin, "SELECT status, summary::text, fix FROM app.resolved_cases WHERE case_id = %s",
                               first.case_id)
    assert status == "candidate" and "P-10023" in summary and "Reseat connector J4" in fix
    for secret in ("Asha", "Verma", "98765"):
        assert secret not in summary
    assert learning.learn_from_work_order(engine, "w1", EMBED).outcome == "skipped"  # the same job twice

    exact = learning.learn_from_work_order(engine, close_work_order(admin, 2), EMBED)
    assert (exact.outcome, exact.case_id) == ("linked_duplicate", first.case_id)
    reworded = {**VISIT, "root_cause": VISIT["root_cause"] + " again"}
    near = learning.learn_from_work_order(engine, close_work_order(admin, 3, reworded), WordEmbedder())
    assert (near.outcome, near.case_id) == ("linked_duplicate", first.case_id), near
    other = {**VISIT, "root_cause": "Motor bearing seized", "fix_steps": ["Replace the drive motor"]}
    assert learning.learn_from_work_order(engine, close_work_order(admin, 4, other), WordEmbedder()).outcome == "candidate"
    assert one(admin, "SELECT counts FROM app.resolved_cases WHERE case_id = %s", first.case_id)[0] == 3
    assert one(admin, "SELECT count(*) FROM kb.chunks")[0] == 0  # a candidate is never indexed


@pytest.mark.parametrize("visit, status, reason", [
    ({"symptoms": "stopped"}, "closed", "no root cause or fix"),
    (VISIT, "in_progress", "not closed"),
])
def test_nothing_is_learned_without_facts_or_before_closing(db, visit, status, reason):
    engine, _, admin = db
    result = learning.learn_from_work_order(engine, close_work_order(admin, 1, visit, status), EMBED)
    assert result.outcome == "skipped" and reason in result.reason
    assert one(admin, "SELECT count(*) FROM app.resolved_cases")[0] == 0


def published_case(db, n=1, visit=VISIT):
    engine, ingest, admin = db
    case_id = learning.learn_from_work_order(engine, close_work_order(admin, n, visit), EMBED).case_id
    assert learning.set_status(engine, case_id, "active")
    learning.publish_case(engine, ingest, case_id, EMBED)
    return case_id


def test_only_a_gate_passed_case_is_published_and_then_found_by_engineers_only(db):
    engine, ingest, admin = db
    case_id = learning.learn_from_work_order(engine, close_work_order(admin, 1), EMBED).case_id
    with pytest.raises(ValueError):
        learning.publish_case(engine, ingest, case_id, EMBED)  # still a candidate
    assert not learning.set_status(engine, case_id, "demoted")  # not an allowed move from candidate
    assert learning.set_status(engine, case_id, "probation")

    class Down(FakeEmbedder):
        def embed(self, texts):
            raise TimeoutError

    with pytest.raises(TimeoutError):
        learning.publish_case(engine, ingest, case_id, Down())
    assert one(admin, "SELECT published_at FROM app.resolved_cases")[0] is None  # stays pending
    chunk_id = learning.publish_case(engine, ingest, case_id, EMBED)
    assert learning.publish_case(engine, ingest, case_id, EMBED) == chunk_id  # twice changes nothing
    assert one(admin, "SELECT count(*) FROM kb.chunks")[0] == 1
    assert [c.chunk_id for c in search(engine, ENGINEER, "reseat connector J4", EMBED)] == [chunk_id]
    assert search(engine, CUSTOMER, "reseat connector J4", EMBED) == []


def recommendation(admin, case_id, n, worked, ticket="t9", actual="Reseated connector J4"):
    admin.execute("INSERT INTO app.recommendations (rec_id, ticket_id, resolved_case_id, fix) "
                  "VALUES (%s,%s,%s,'Replace the relay')", (f"rec{n}", ticket, case_id))
    admin.execute("INSERT INTO app.recommendation_outcomes (outcome_id, rec_id, followed, worked, actual_fix) "
                  "VALUES (%s,%s,true,%s,%s)", (f"o{n}", f"rec{n}", worked, actual))
    return f"o{n}"


def test_one_failure_cautions_and_only_repeated_failures_demote(db):
    engine, _, admin = db
    case_id = published_case(db)
    first = feedback.score_outcome(engine, recommendation(admin, case_id, 1, False), attributed=True)
    assert first.caution and not first.demoted and first.failure == 1
    assert feedback.score_outcome(engine, "o1", attributed=True) is None  # never counted twice
    assert feedback.score_outcome(engine, recommendation(admin, case_id, 2, False), attributed=False) is None
    feedback.score_outcome(engine, recommendation(admin, case_id, 3, True), attributed=True)
    assert not feedback.score_outcome(engine, recommendation(admin, case_id, 4, False), attributed=True).demoted
    last = feedback.score_outcome(engine, recommendation(admin, case_id, 5, False), attributed=True)
    assert last.demoted and (last.success, last.failure) == (1, 3)


def test_advice_shows_what_worked_what_failed_and_what_was_tried(db):
    engine, _, admin = db
    case_id = published_case(db)
    again = cases.recommend(engine, ENGINEER, "f1", "m1", ticket_id="t2")
    assert again["case_id"] == case_id and again["parts"] == ["P-10023"]
    assert again["citation"]["chunk_id"] == f"case-{case_id}:fix:0"
    assert cases.recommend(engine, CUSTOMER, "f1", "m1") is None

    recommendation(admin, case_id, 1, False, ticket="t9", actual="Changed the fuse for Asha Verma +91 98765 43210")
    feedback.score_outcome(engine, "o1", attributed=True)
    advice = cases.case_advice(engine, ENGINEER, "f1", "m1", ticket_id="t9")
    assert advice["failed"][0]["case_id"] == case_id and "What worked instead" in advice["failed"][0]["note"]
    assert "did not work" in advice["already_tried"][0]["note"] and "98765" not in json.dumps(advice)
    assert cases.recommend(engine, ENGINEER, "f1", "m1", ticket_id="t9") is None  # never suggest it again


def test_lessons_need_the_engineers_facts_and_reject_an_invented_cause(db):
    engine, _, admin = db
    case_id = published_case(db)
    recommendation(admin, case_id, 1, False, ticket="t9")
    made = feedback.reflect_failure(engine, "t9", "Connector J4 was loose",
                                    FakeLLM(["The power supply capacitor burned out."]))
    assert made[0]["gate_results"]["model_rejected"] and "capacitor" not in made[0]["body"]
    assert "Connector J4 was loose" in made[0]["body"]
    assert feedback.reflect_failure(engine, "t9", "Connector J4 was loose", FakeLLM()) == []  # once per failure
    recommendation(admin, case_id, 2, False, ticket="t8", actual=None)
    held = feedback.reflect_failure(engine, "t8", None, FakeLLM())
    assert held[0]["body"] is None and "held" in held[0]["gate_results"]
    assert one(admin, "SELECT count(*) FROM app.lessons WHERE status <> 'candidate'")[0] == 0


def test_fast_path_returns_only_proven_cases_for_the_right_fault(db):
    engine, _, admin = db
    case_id = published_case(db)
    hit = fastpath.tier1(engine, ENGINEER, "m1", "f1", "the belt does not start", asset_id="a1")
    assert hit.tier == "fast1" and hit.case.case_id == case_id and hit.case.success_rate is None
    assert fastpath.tier1(engine, ENGINEER, "m1", "f2", "belt does not start") is None  # wrong fault code
    assert fastpath.tier1(engine, ENGINEER, "m1", "f1", "screen flickers purple") is None  # other symptoms
    assert fastpath.tier1(engine, CUSTOMER, "m1", "f1") is None

    body = one(admin, "SELECT chunk_text FROM kb.chunks")[0]
    hit2 = fastpath.tier2(engine, ENGINEER, body, EMBED, "m1", "f1", threshold=0.99)
    assert hit2.tier == "fast2" and hit2.case.case_id == case_id and hit2.similarity > 0.99
    assert fastpath.tier2(engine, ENGINEER, body, EMBED, "m1", "f2", threshold=0.5) is None
    assert fastpath.tier2(engine, ENGINEER, "unrelated words entirely", EMBED, "m1", "f1", threshold=0.9) is None

    config, _, _ = make_config()
    args = {"question": "belt does not start", "embedder": EMBED, "model_id": "m1", "fault_id": "f1"}
    assert fastpath.lookup(engine, ENGINEER, config, **args) is None  # the flag is off by default
    config, _, _ = make_config(flags__fastpath_enabled=True)
    assert fastpath.lookup(engine, ENGINEER, config, **args).tier == "fast1"
    assert one(admin, "SELECT count(*) FROM app.retrieval_logs WHERE tier = 'fast1'")[0] == 1

    assert fastpath.shadow(engine, ENGINEER, hit, "reseat connector J4", EMBED, ticket_id="t1")
    report = fastpath.shadow_report(engine)
    assert report[0]["tier"] == "fast1" and report[0]["runs"] == 1 and report[0]["disagreement"] == 0

    recommendation(admin, case_id, 1, False)
    feedback.score_outcome(engine, "o1", attributed=True)  # a caution flag closes the gate
    assert fastpath.tier1(engine, ENGINEER, "m1", "f1") is None
    assert fastpath.tier2(engine, ENGINEER, body, EMBED, "m1", "f1", threshold=0.5) is None


def test_a_changed_document_makes_dependent_cases_stale_and_hides_them(db):
    engine, ingest, admin = db
    admin.execute("INSERT INTO kb.documents (doc_id, doc_type, title, content_hash, status) "
                  "VALUES ('bul1','bulletin','B1','v1','active')")
    admin.execute("INSERT INTO kb.chunks (chunk_id, doc_id) VALUES ('bul1:1:0','bul1')")
    close = close_work_order(admin, 1)
    admin.execute("INSERT INTO app.recommendations (rec_id, ticket_id, kb_ref) VALUES ('r0','t1','bul1:1:0')")
    case_id = learning.learn_from_work_order(engine, close, EMBED).case_id
    learning.set_status(engine, case_id, "active")
    learning.publish_case(engine, ingest, case_id, EMBED)
    assert fastpath.mark_stale(engine, ingest) == []
    admin.execute("UPDATE kb.documents SET content_hash = 'v2' WHERE doc_id = 'bul1'")
    assert fastpath.mark_stale(engine, ingest) == [case_id]
    assert fastpath.tier1(engine, ENGINEER, "m1", "f1") is None
    assert similar_cases(engine, ENGINEER, "f1", "m1") == [] or all(
        c["case_id"] != case_id for c in similar_cases(engine, ENGINEER, "f1", "m1"))
    assert search(engine, ENGINEER, "reseat connector J4", EMBED, doc_types=["resolved_case"]) == []
    with pytest.raises(ValueError):
        learning.publish_case(engine, ingest, case_id, EMBED)
