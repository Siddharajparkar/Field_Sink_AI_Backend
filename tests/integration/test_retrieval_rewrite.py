"""Query rewrite inside the search (task 550), on a real PostgreSQL with pgvector."""
import psycopg
import pytest

from app.modules.retrieval.service import run_search, search
from app.providers.llm.fake import FakeLLM
from tests.integration.test_retrieval_hybrid import CUSTOMER, EMBED, kb  # noqa: F401  (the seeded knowledge base)


class Boom:
    def complete(self, messages, *, model=None):
        raise TimeoutError("down")


HISTORY = [{"role": "user", "content": "The X100 outdoor fan is very loud"}]


def test_the_rewrite_finds_what_the_raw_question_cannot(kb):  # noqa: F811
    engine, _ = kb
    raw = "it hums like that again"  # shares no word with the manuals
    plain = {h.chunk_id: h for h in search(engine, CUSTOMER, raw, EMBED)}
    assert "keyword" not in getattr(plain.get("man-x100:5.1:0"), "sources", ())  # at best a random vector match
    llm = FakeLLM(["Replace the fan motor when the bearing noise is loud"])
    res = run_search(engine, CUSTOMER, raw, EMBED, llm=llm, history=HISTORY)
    assert res.hits[0].chunk_id == "man-x100:5.1:0"
    assert set(res.hits[0].sources) == {"keyword", "vector"}
    assert res.rewrite.rewritten and res.query_used.startswith("Replace the fan motor")


def test_the_words_the_person_typed_still_count(kb):  # noqa: F811
    engine, _ = kb
    llm = FakeLLM(["cooling problem"])  # a poor rewrite that drops the fault word
    res = run_search(engine, CUSTOMER, "bearing", EMBED, llm=llm)
    assert "man-x100:5.1:0" in [h.chunk_id for h in res.hits]


def test_a_failing_model_does_not_stop_the_search(kb):  # noqa: F811
    engine, _ = kb
    res = run_search(engine, CUSTOMER, "condenser coil", EMBED, llm=Boom())
    assert res.rewrite.reason == "error" and not res.rewrite.rewritten
    assert res.hits and res.query_used == "condenser coil"


def test_a_rewrite_cannot_widen_what_a_role_may_read(kb):  # noqa: F811
    engine, _ = kb
    llm = FakeLLM(["lock-out compressor panel refrigerant handling limits"])  # asks for restricted text
    res = run_search(engine, CUSTOMER, "help", EMBED, llm=llm)
    assert not {"sop-lock:1.1:0", "sop-gas:1.1:0"} & {h.chunk_id for h in res.hits}


def test_a_deactivated_document_stays_out_after_a_rewrite(kb):  # noqa: F811
    engine, url = kb
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("UPDATE kb.documents SET status = 'inactive' WHERE doc_id = 'man-x100'")
    llm = FakeLLM(["Replace the fan motor when the bearing noise is loud"])
    res = run_search(engine, CUSTOMER, "noise again", EMBED, llm=llm)
    assert "man-x100:5.1:0" not in [h.chunk_id for h in res.hits]


def test_the_log_records_the_question_and_whether_a_rewrite_was_used(kb):  # noqa: F811
    engine, url = kb
    run_search(engine, CUSTOMER, "noise again", EMBED, llm=FakeLLM(["fan motor bearing"]))
    run_search(engine, CUSTOMER, "condenser coil", EMBED)
    with psycopg.connect(url) as conn:
        rows = conn.execute("SELECT query, tier FROM app.retrieval_logs ORDER BY at, query").fetchall()
    assert sorted(rows) == [("condenser coil", "hybrid"), ("noise again", "hybrid+rewrite")]


def test_no_llm_means_no_rewrite(kb):  # noqa: F811
    engine, _ = kb
    assert run_search(engine, CUSTOMER, "condenser coil", EMBED).rewrite is None
    with pytest.raises(ValueError):
        run_search(engine, CUSTOMER, "x", EMBED, top_k=0)
