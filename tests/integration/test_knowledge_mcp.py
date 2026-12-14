"""knowledge-mcp with a database (tasks 393 and the logic of 164): acting-as, access rules, candidates stay hidden."""
import asyncio
import json

import psycopg
import pytest

from app.modules.mcp.acting_as import acting_as, current
from app.modules.mcp.registry import build_server
from app.modules.mcp.servers.knowledge import server as knowledge_module
from app.modules.retrieval.service import similar_cases
from tests.integration.test_retrieval_hybrid import CHUNKS, CUSTOMER, ENGINEER, LEAD, kb  # noqa: F401


@pytest.fixture
def mcp(kb, monkeypatch):  # noqa: F811
    engine, url = kb
    monkeypatch.setattr(knowledge_module, "get_engine", lambda: engine)
    with psycopg.connect(url, autocommit=True) as conn:
        for sql in [
            "INSERT INTO svc.product_models (model_id, name) VALUES ('m1', 'Model 1'), ('m2', 'Model 2')",
            "INSERT INTO svc.customers (customer_id, name) VALUES ('c1', 'One')",
            "INSERT INTO svc.sites (site_id, customer_id) VALUES ('s1', 'c1')",
            "INSERT INTO svc.assets (asset_id, site_id, model_id, serial_no) VALUES ('a1','s1','m1','x1'), ('a2','s1','m2','x2')",
            ("INSERT INTO svc.work_orders_history (history_id, asset_id, fault_id, fix, hours) VALUES "
             "('h1','a1','E126','Reconnect the enable line', 2.0), ('h2','a2','E126','Replace the interlock', 3.5), "
             "('h3','a1','E999','Other fault', 1.0), ('h4','a1','E126', NULL, 1.0)"),
            ("INSERT INTO app.resolved_cases (case_id, fingerprint, status, fault_id, fix, hours) VALUES "
             "('rc-active','fp1','active','E126','Check the enable relay', 1.5), "
             "('rc-cand','fp2','candidate','E126','Unreviewed idea', 1.0), "
             "('rc-demoted','fp3','demoted','E126','Bad advice', 1.0)"),
        ]:
            conn.execute(sql)
    return engine, url, build_server("knowledge")


def call(server, tool, args):
    result = asyncio.run(server.call_tool(tool, args))
    assert not result.is_error, result.content[0].text
    return json.loads(result.content[0].text)


def fails(server, tool, args):
    with pytest.raises(Exception, match="Error executing tool") as err:
        asyncio.run(server.call_tool(tool, args))
    return str(err.value)


def test_a_call_with_no_acting_as_reads_public_knowledge_only(mcp):
    _, _, server = mcp
    assert current().role == "anonymous"
    ids = {h["chunk_id"] for h in call(server, "search_documents", {"query": "lock-out refrigerant condenser coil"})["hits"]}
    assert ids and ids <= {"man-x100:4.2:0", "man-x100:5.1:0", "man-y200:2.1:0"}
    fails(server, "get_section", {"chunk_id": "sop-lock:1.1:0"})  # restricted to engineers


def test_each_role_sees_what_it_may_and_a_forbidden_section_looks_missing(mcp):
    _, _, server = mcp
    with acting_as(ENGINEER):
        assert call(server, "get_section", {"chunk_id": "sop-lock:1.1:0"})["section_ref"] == "1.1"
        forbidden = fails(server, "get_section", {"chunk_id": "sop-gas:1.1:0"})
        missing = fails(server, "get_section", {"chunk_id": "nope:1:0"})
        assert forbidden == missing  # the same answer: nothing shows that the restricted section exists
    with acting_as(CUSTOMER):
        hits = call(server, "search_documents", {"query": CHUNKS["sop-lock:1.1:0"][1]})["hits"]
        assert "sop-lock:1.1:0" not in {h["chunk_id"] for h in hits}
    with acting_as(LEAD):
        hits = call(server, "search_documents", {"query": CHUNKS["sop-gas:1.1:0"][1], "doc_types": ["sop"]})["hits"]
        assert hits[0]["chunk_id"] == "sop-gas:1.1:0" and hits[0]["score"] > 0


def test_similar_work_orders_rank_by_model_and_never_return_candidates(mcp):
    engine, _, server = mcp
    with acting_as(ENGINEER):
        cases = call(server, "similar_work_orders", {"fault_id": "E126", "model_id": "m1"})["cases"]
    assert [c["case_id"] for c in cases] == ["h1", "rc-active", "h2"]  # same model, resolved case, other model
    assert [c["score"] for c in cases] == [1.0, 0.9, 0.7]
    ids = {c["case_id"] for c in cases}
    assert not ids & {"rc-cand", "rc-demoted", "h4", "h3"}  # candidate, demoted, no fix, other fault
    assert [c["case_id"] for c in similar_cases(engine, ENGINEER, "E126", None, top_k=2)] == ["rc-active", "h1"]
    assert similar_cases(engine, ENGINEER, "NO-SUCH-FAULT") == []


def test_a_proposed_entry_is_a_candidate_and_stays_out_of_every_search(mcp):
    _engine, url, server = mcp
    fails(server, "propose_kb_entry", {"title": "t", "body": "b", "ticket_id": "t1"})  # anonymous may not propose
    args = {"title": "Check relay K2", "body": "Swap relay K2 when E126 repeats", "ticket_id": "t1"}
    with acting_as(ENGINEER):
        first = call(server, "propose_kb_entry", args)
        again = call(server, "propose_kb_entry", args)
        assert first["status"] == "candidate" and first["case_id"] == again["case_id"]  # same proposal, same case
        hits = call(server, "search_documents", {"query": "Swap relay K2 when E126 repeats"})["hits"]
        assert not [h for h in hits if "relay K2" in h["text"]]
        cases = call(server, "similar_work_orders", {"fault_id": "E126"})["cases"]
        assert first["case_id"] not in {c["case_id"] for c in cases}
    with psycopg.connect(url) as conn:
        assert conn.execute("SELECT status FROM app.resolved_cases WHERE case_id = %s", (first["case_id"],)).fetchone() == ("candidate",)
        assert conn.execute("SELECT count(*) FROM kb.chunks WHERE chunk_text ILIKE %s", ("%relay K2%",)).fetchone() == (0,)


def test_acting_as_is_restored_after_the_block(mcp):
    with acting_as(LEAD):
        assert current().role == "lead"
    assert current().role == "anonymous"


def test_bad_input_to_the_logic_is_a_clear_error(mcp):
    from app.db.rls import RlsContext
    engine, _, _ = mcp
    with pytest.raises(ValueError, match="top_k"):
        similar_cases(engine, ENGINEER, "E126", top_k=0)
    with pytest.raises(ValueError, match="role"):
        similar_cases(engine, RlsContext(role=""), "E126")
