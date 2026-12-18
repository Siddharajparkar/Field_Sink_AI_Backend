"""The reranker slot (K11): the rules order, near-copies, and a model that fails or is slow."""
import time

from app.modules.retrieval.service import Chunk
from app.providers.llm.fake import FakeLLM
from app.providers.reranker.azure import ModelReranker
from app.providers.reranker.fake import KeepOrder
from app.providers.reranker.rules import RulesReranker


def hit(chunk_id, text, score=0.03, doc_type="manual", product_id=None, version=None):
    return Chunk(chunk_id=chunk_id, doc_id=chunk_id.split(":")[0], section_ref="1", text=text, doc_type=doc_type,
                 title="t", product_id=product_id, version=version, score=score)


HITS = [hit("a:1:0", "Clean the condenser coil every month", 0.033),
        hit("b:1:0", "Error E126 means the compressor did not start. Check the relay.", 0.031),
        hit("c:1:0", "Lock out the isolator before opening the panel", 0.030, doc_type="sop")]


def ids(hits):
    return [h.chunk_id for h in hits]


def test_no_reranker_keeps_the_search_order():
    assert ids(KeepOrder().rerank("E126", HITS, 2)) == ["a:1:0", "b:1:0"]


def test_the_typed_fault_code_comes_first():
    assert ids(RulesReranker().rerank("what does E126 mean", HITS, 3))[0] == "b:1:0"


def test_a_safety_question_prefers_the_procedure():
    assert ids(RulesReranker().rerank("is it safe to open the panel", HITS, 3))[0] == "c:1:0"


def test_the_right_product_wins_and_newer_bulletins_first():
    two = [hit("x:1:0", "Replace the fan", 0.031, product_id="other"), hit("y:1:0", "Replace the fan belt", 0.030,
                                                                          product_id="mine")]
    assert ids(RulesReranker().rerank("replace fan", two, 2, "mine"))[0] == "y:1:0"
    bulletins = [hit("old:1:0", "Firmware note one", 0.03, "bulletin", version="1"),
                 hit("new:1:0", "Firmware note two", 0.03, "bulletin", version="3")]
    assert ids(RulesReranker().rerank("firmware", bulletins, 2))[0] == "new:1:0"


def test_a_near_copy_of_a_better_passage_is_dropped():
    copies = [hit("a:1:0", "Clean the condenser coil every month with water", 0.033),
              hit("a2:1:0", "Clean the condenser coil every month with water.", 0.032),
              hit("b:1:0", "Check the relay", 0.031)]
    assert ids(RulesReranker().rerank("clean", copies, 3)) == ["a:1:0", "b:1:0"]


def test_the_model_scores_the_top_and_a_bad_answer_keeps_the_rules_order():
    model = ModelReranker(FakeLLM(["[1, 9, 2]"]))
    assert ids(model.rerank("which relay", HITS, 3))[0] == "b:1:0"
    rules_first = ids(RulesReranker().rerank("anything", HITS, 3))
    assert ids(ModelReranker(FakeLLM(["I think the second"])).rerank("anything", HITS, 3)) == rules_first


class SlowModel:
    def complete(self, messages, **kwargs):
        time.sleep(2)
        raise AssertionError("never used")


def test_a_slow_model_falls_back_to_the_rules():
    started = time.perf_counter()
    got = ModelReranker(SlowModel(), seconds=0.2).rerank("anything", HITS, 3)
    assert time.perf_counter() - started < 1.5 and ids(got) == ids(RulesReranker().rerank("anything", HITS, 3))
