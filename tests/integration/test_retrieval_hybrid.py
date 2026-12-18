"""Hybrid retrieval (tasks 162 and 550) on a real PostgreSQL with pgvector: access rules, active documents, fusion."""
import psycopg
import pytest
from sqlalchemy import text

from app.core.config_service import MemoryConfigStore
from app.db.rls import RlsContext, rls_transaction
from app.db.session import make_engine
from app.modules.retrieval.service import hybrid_search, search
from app.providers.embedder.fake import FakeEmbedder
from app.providers.vectorstore.interface import VectorDoc
from app.providers.vectorstore.pgvector import PgVectorStore
from tests.integration.test_database import init_roles
from tests.support import database_url_for_role, make_config, run_alembic

EMBED = FakeEmbedder()
CUSTOMER = RlsContext(role="customer", user_id="u1", customer_id="c1")
ENGINEER = RlsContext(role="engineer", user_id="u2", engineer_id="e1")
LEAD = RlsContext(role="lead", user_id="u3")

# chunk id -> (doc, text, acl_role, product)
CHUNKS = {
    "man-x100:4.2:0": ("man-x100", "Clean the condenser coil with low pressure water", "public", "x100"),
    "man-x100:5.1:0": ("man-x100", "Replace the fan motor when the bearing noise is loud", "public", "x100"),
    "man-y200:2.1:0": ("man-y200", "Condenser coil replacement for the y200 chiller", "public", "y200"),
    "sop-lock:1.1:0": ("sop-lock", "Apply lock-out before opening any panel on the compressor", "engineer", "x100"),
    "sop-gas:1.1:0": ("sop-gas", "Refrigerant handling limits are for the lead only", "lead", "x100"),
    "old-x100:4.2:0": ("old-x100", "Old condenser coil procedure with strong acid", "public", "x100"),
}
DOCS = {  # doc id -> (doc_type, status)
    "man-x100": ("manual", "active"), "man-y200": ("manual", "active"), "sop-lock": ("sop", "active"),
    "sop-gas": ("sop", "active"), "old-x100": ("manual", "inactive"),
}


@pytest.fixture
def kb(scratch_db):
    init_roles(scratch_db)
    assert run_alembic(scratch_db, "upgrade", "head").returncode == 0
    with psycopg.connect(scratch_db, autocommit=True) as conn:  # the admin login bypasses the policies
        for doc_id, (doc_type, status) in DOCS.items():
            acl = next(a for _, (d, _, a, _) in CHUNKS.items() if d == doc_id)
            conn.execute("INSERT INTO kb.documents (doc_id, doc_type, title, status, acl_role, product_id, version) "
                         "VALUES (%s, %s, %s, %s, %s, 'x100', '1')", (doc_id, doc_type, doc_id.upper(), status, acl))
    ingest = make_engine(database_url_for_role(scratch_db, "ingest"))
    PgVectorStore(ingest).upsert([
        VectorDoc(cid, EMBED.embed([txt])[0], {"text": txt, "doc_id": doc, "section_ref": cid.split(":")[1],
                                               "content_hash": cid, "acl_role": acl, "product_id": product})
        for cid, (doc, txt, acl, product) in CHUNKS.items()])
    ingest.dispose()
    engine = make_engine(database_url_for_role(scratch_db, "app"))
    yield engine, scratch_db
    engine.dispose()


def ids(hits):
    return [h.chunk_id for h in hits]


def run(engine, ctx, query, **kw):
    return search(engine, ctx, query, EMBED, **kw)


def test_the_gold_chunk_comes_first_for_a_matching_question(kb):
    engine, _ = kb
    hits = run(engine, CUSTOMER, "Clean the condenser coil with low pressure water")
    assert hits[0].chunk_id == "man-x100:4.2:0"
    assert set(hits[0].sources) == {"keyword", "vector"}  # both lists found it, so it beats the rest
    assert hits[0].vector_similarity == pytest.approx(1.0, abs=1e-3)


def test_each_role_sees_only_what_it_may_read(kb):
    engine, _ = kb
    question = "lock-out compressor panel refrigerant handling lead condenser"
    assert not {"sop-lock:1.1:0", "sop-gas:1.1:0"} & set(ids(run(engine, CUSTOMER, question)))
    engineer = set(ids(run(engine, ENGINEER, question)))
    assert "sop-lock:1.1:0" in engineer and "sop-gas:1.1:0" not in engineer
    assert {"sop-lock:1.1:0", "sop-gas:1.1:0"} <= set(ids(run(engine, LEAD, question)))


def test_a_chunk_that_matches_exactly_is_still_hidden_from_the_wrong_role(kb):
    engine, _ = kb
    exact = CHUNKS["sop-lock:1.1:0"][1]  # same text: both lists would rank it first for a person who may read it
    assert "sop-lock:1.1:0" not in ids(run(engine, CUSTOMER, exact))
    assert ids(run(engine, ENGINEER, exact))[0] == "sop-lock:1.1:0"


def test_an_inactive_document_never_reaches_any_role(kb):
    engine, _ = kb
    old = CHUNKS["old-x100:4.2:0"][1]
    for ctx in (CUSTOMER, ENGINEER, LEAD, RlsContext.system()):
        assert "old-x100:4.2:0" not in ids(run(engine, ctx, old)), ctx.role


def test_deactivating_a_document_removes_it_on_the_next_search(kb):
    engine, url = kb
    text_ = CHUNKS["man-x100:5.1:0"][1]
    assert ids(run(engine, CUSTOMER, text_))[0] == "man-x100:5.1:0"
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("UPDATE kb.documents SET status = 'inactive' WHERE doc_id = 'man-x100'")
    assert not {"man-x100:5.1:0", "man-x100:4.2:0"} & set(ids(run(engine, CUSTOMER, text_)))


def test_a_chunk_that_is_not_indexed_is_not_returned(kb):
    engine, url = kb
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("UPDATE kb.chunks SET index_status = 'stale' WHERE chunk_id = 'man-x100:5.1:0'")
    assert "man-x100:5.1:0" not in ids(run(engine, CUSTOMER, CHUNKS["man-x100:5.1:0"][1]))


def test_product_and_document_type_filters(kb):
    engine, _ = kb
    question = "condenser coil"
    assert ids(run(engine, CUSTOMER, question, product_id="y200")) == ["man-y200:2.1:0"]
    assert set(ids(run(engine, LEAD, "lock-out refrigerant", doc_types=["sop"]))) == {"sop-lock:1.1:0", "sop-gas:1.1:0"}
    assert run(engine, CUSTOMER, question, product_id="no-such-product") == []


def test_top_k_is_respected_and_the_order_is_stable(kb):
    engine, _ = kb
    first = ids(run(engine, LEAD, "condenser coil", top_k=2))
    assert len(first) == 2
    assert first == ids(run(engine, LEAD, "condenser coil", top_k=2))


def test_min_score_drops_vector_only_matches_but_keeps_keyword_matches(kb):
    engine, _ = kb
    target = CHUNKS["man-x100:5.1:0"][1]
    vector = EMBED.embed([target])[0]
    with rls_transaction(engine, CUSTOMER) as conn:
        all_hits = hybrid_search(conn, CUSTOMER, "zzzz", vector, top_k=8, min_score=0.0)
        strict = hybrid_search(conn, CUSTOMER, "zzzz", vector, top_k=8, min_score=0.5)
        keyword = hybrid_search(conn, CUSTOMER, "bearing", vector, top_k=8, min_score=0.5)
    assert len(all_hits) > 1 and all(h.sources == ("vector",) for h in all_hits)
    assert ids(strict) == ["man-x100:5.1:0"]
    assert "man-x100:5.1:0" in ids(keyword)


def test_row_level_security_still_hides_rows_if_the_query_filter_were_wrong(kb):
    engine, _ = kb
    vector = EMBED.embed([CHUNKS["sop-gas:1.1:0"][1]])[0]
    with rls_transaction(engine, CUSTOMER) as conn:  # the database thinks the caller is a customer ...
        hits = hybrid_search(conn, LEAD, "refrigerant handling", vector)  # ... while the query claims it is a lead
    assert "sop-gas:1.1:0" not in ids(hits)


def test_every_search_is_logged_and_the_config_supplies_the_defaults(kb):
    engine, url = kb
    cfg, _, _ = make_config(store=MemoryConfigStore())
    assert cfg.get("retrieval.top_k") == 8 and cfg.get("retrieval.min_score") == 0
    hits = search(engine, LEAD, "condenser coil", EMBED, config=cfg)
    assert 1 <= len(hits) <= 8
    with psycopg.connect(url) as conn:
        rows = conn.execute("SELECT query, tier, hits, latency_ms FROM app.retrieval_logs").fetchall()
    assert rows == [("condenser coil", "hybrid", len(hits), rows[0][3])] and rows[0][3] >= 0


def test_bad_input_is_a_clear_error(kb):
    engine, _ = kb
    with rls_transaction(engine, CUSTOMER) as conn:
        with pytest.raises(ValueError, match="1536"):
            hybrid_search(conn, CUSTOMER, "x", [0.1, 0.2])
        with pytest.raises(ValueError, match="top_k"):
            hybrid_search(conn, CUSTOMER, "x", EMBED.embed(["x"])[0], top_k=0)
    with pytest.raises(ValueError, match="role"):
        hybrid_search(None, RlsContext(role=""), "x", EMBED.embed(["x"])[0])


def test_no_search_has_a_write_effect_on_the_knowledge_base(kb):
    engine, url = kb
    with psycopg.connect(url) as conn:
        before = conn.execute("SELECT count(*) FROM kb.chunks").fetchone()[0]
    run(engine, LEAD, "condenser coil")
    # the app login cannot write kb.* at all
    with engine.connect() as conn, pytest.raises(Exception, match="permission denied"):
        conn.execute(text("DELETE FROM kb.chunks"))
    with psycopg.connect(url) as conn:
        assert conn.execute("SELECT count(*) FROM kb.chunks").fetchone()[0] == before


def test_the_retrieval_check_scores_ranks(kb):
    from app.modules.retrieval import quality

    engine, _ = kb
    questions = [{"ticket_id": "q1", "question": "Clean the condenser coil with low pressure water", "model_id": "x100",
                  "expected_doc": "man-x100", "expected_section": "4.2"},
                 {"ticket_id": "q2", "question": "nothing like this exists anywhere", "model_id": "x100",
                  "expected_doc": "nope", "expected_section": ""}]
    report = quality.check(engine, EMBED, questions)
    assert report["questions"] == 2 and report["top3_hit_rate"] == 0.5 and report["missed"] == ["q2"]
    assert report["rows"][0]["rank"] == 1 and report["rows"][0]["section_found"]
    assert "right document in top 3 50%" in quality.summary(report)
    # K10: citations, out-of-scope questions and time per tier
    assert report["rows"][0]["cites_cleanly"] and report["citation_pass_rate"] >= 0.5
    assert report["out_of_scope_no_source_rate"] == 1.0 and report["out_of_scope_answered"] == []
    assert set(report["tiers"]) == {"tier1", "tier2", "tier3"}
    assert "out-of-scope questions with no source: 100%" in quality.summary(report)


def test_the_held_out_questions_load():
    from app.modules.retrieval import quality

    questions = quality.load_questions()
    assert len(questions) == 60 and all(q["expected_doc"] for q in questions)
    assert len(quality.load_questions(limit=5)) == 5 and len(quality.load_questions(split="test")) == 12
