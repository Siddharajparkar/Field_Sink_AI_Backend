"""Answer quality: the judge's reply is read safely, and the scores count flagged answers."""
from types import SimpleNamespace

from app.modules.agents.tracing import (
    MemoryAgentTracer,
    _NodeUsage,
    _Run,
    _run,
    _usage,
    note,
    traced,
)
from app.modules.retrieval import answer_quality
from app.providers.llm.interface import LLMResult


class Scripted:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, messages, *, model=None):
        self.calls.append(messages)
        return LLMResult(text=self.replies.pop(0), tokens_in=10, tokens_out=5)


def chunk(text):
    return SimpleNamespace(text=text, section_ref="3.2")


QUESTION = {"ticket_id": "T-1", "question": "E12 compressor fault: what is the procedure?"}
SOURCE = "E12 means the compressor is overheating. Turn the power off and wait 10 minutes."


def run(llm, judge_llm=None, hits=None):
    found = [chunk(SOURCE)] if hits is None else hits
    return answer_quality.evaluate(None, None, llm, [QUESTION], judge_llm=judge_llm, searcher=lambda q: found,
                                   answer_prompt="answer", judge_prompt="judge")


def test_judge_reply_is_read_and_a_broken_one_is_not_judged():
    good = '{"faithful": true, "unsupported": [], "answers_the_question": true}'
    assert answer_quality.parse_verdict(good) == {"faithful": True, "unsupported": [], "answers_the_question": True}
    liar = '{"faithful": true, "unsupported": ["wait 5 minutes"], "answers_the_question": true}'
    assert answer_quality.parse_verdict(liar)["faithful"] is False  # an unsupported statement always wins
    assert answer_quality.parse_verdict("looks fine to me") is None
    assert answer_quality.parse_verdict('{"faithful": true') is None


def test_a_faithful_answer_scores_clean():
    answer = "Turn the power off and wait 10 minutes. [S1]"
    verdict = '{"faithful": true, "unsupported": [], "answers_the_question": true}'
    report = run(Scripted(answer, verdict))
    assert (report["answered"], report["faithfulness_rate"], report["hallucination_rate"]) == (1, 1.0, 0.0)
    assert report["tokens"] == 30 and report["flagged"] == []


def test_an_invented_number_is_flagged_by_the_rules_even_if_the_judge_misses_it():
    answer = "Turn the power off and wait 20 minutes. [S1]"
    verdict = '{"faithful": true, "unsupported": [], "answers_the_question": true}'
    report = run(Scripted(answer, verdict))
    assert report["rule_check_fail_rate"] == 1.0 and report["hallucination_rate"] == 1.0
    assert report["flagged"] == ["T-1"]


def test_an_unsupported_statement_found_by_the_judge_is_flagged():
    answer = "Turn the power off and wait 10 minutes. [S1]"
    verdict = '{"faithful": false, "unsupported": ["wait 10 minutes"], "answers_the_question": true}'
    report = run(Scripted(answer, verdict))
    assert report["faithfulness_rate"] == 0.0 and report["hallucination_rate"] == 1.0


def test_no_passages_or_no_reliable_source_is_not_a_hallucination():
    assert run(Scripted(), hits=[])["no_source_rate"] == 1.0
    said_no = run(Scripted("NO_RELIABLE_SOURCE"))
    assert (said_no["answered"], said_no["no_source_rate"], said_no["hallucination_rate"]) == (0, 1.0, 0.0)


def test_a_node_can_add_notes_to_its_trace_row():
    tracer = MemoryAgentTracer()
    tracer.start_run("r1", "copilot", None, None)
    run_token = _run.set(_Run(tracer, "r1", None))
    try:
        traced("cited_answer", lambda state: note(verifier="passed", attempts=2) or state)({})
        traced("plain", lambda state: state)({})
    finally:
        _run.reset(run_token)
    with_notes, without = tracer.steps
    assert with_notes["notes"] == {"verifier": "passed", "attempts": 2}
    assert "notes" not in without
    assert _usage.get() is None and isinstance(_NodeUsage().notes, dict)


def test_note_outside_a_run_does_nothing():
    note(verifier="passed")
