"""Copilot fix path (tasks 182 to 184) with a scripted Fake LLM. No network and no database."""
import json
import struct

import pytest

from app.db.rls import RlsContext
from app.modules.agents.graphs.copilot import verify, vision
from app.modules.agents.graphs.copilot.fix_path import (
    BLOCKED,
    NO_SOURCE,
    UNAVAILABLE,
    build_fix_graph,
)
from app.modules.agents.graphs.copilot.tools import KnowledgeTools, ToolNotAllowed
from app.modules.agents.tracing import MemoryAgentTracer, run_graph
from app.providers.llm.fake import FakeLLM

ENGINEER = RlsContext(role="engineer", user_id="u-eng")
ENOUGH = json.dumps({"sufficient": True, "sources": [2, 1]})
HITS = [
    {"chunk_id": "man:1:0", "doc_id": "man", "section_ref": "1", "doc_type": "manual", "score": 0.03,
     "text": "Fault E126: the enable line is open. Check connector J4 and reconnect the enable line."},
    {"chunk_id": "man:2:0", "doc_id": "man", "section_ref": "2", "doc_type": "manual", "score": 0.02,
     "text": "Switch off the mains and wait 5 minutes before you open the cover."},
]
GOOD = "- Switch off the mains and wait 5 minutes. [S1]\n- Check connector J4 for fault E126. [S2]"


class Tools:
    def __init__(self, hits=HITS, error=False):
        self.hits, self.error, self.queries = hits, error, []

    def search(self, query, product_id=None, top_k=None):
        self.queries.append((query, product_id, top_k))
        if self.error:
            raise RuntimeError("down")
        return [dict(h) for h in self.hits]


def run(replies, tools=None, state=None, **kwargs):
    llm, tools = FakeLLM(replies), tools or Tools()
    graph = build_fix_graph(llm, tools, kwargs.pop("ctx", ENGINEER), **kwargs)
    return graph.invoke(state or {"input": "E126 and the belt does not start", "ticket_id": "t-1"}), llm, tools


def test_a_cited_answer_with_citations_in_label_order():
    out, llm, tools = run(["E126 belt does not start", ENOUGH, GOOD])
    assert out["status"] == "answered"
    assert out["path"] == ["vision_extract", "search", "sufficiency", "cited_answer"]
    assert out["output"] == GOOD
    # the judge picked source 2 first, so [S1] is chunk man:2:0
    assert [c["chunk_id"] for c in out["citations"]] == ["man:2:0", "man:1:0"]
    assert out["citations"][0]["quote"].startswith("Switch off the mains")
    assert tools.queries[0][0] == "E126 belt does not start"
    assert len(llm.calls) == 3


def test_labels_are_renumbered_to_match_the_citation_list():
    out, *_ = run(["q", json.dumps({"sufficient": True, "sources": [1, 2]}), "Wait 5 minutes. [S2]"])
    assert out["output"] == "Wait 5 minutes. [S1]"
    assert [c["chunk_id"] for c in out["citations"]] == ["man:2:0"]


def test_a_code_the_rewrite_dropped_is_searched_anyway():
    _out, _, tools = run(["belt does not start", ENOUGH, GOOD])
    assert tools.queries[0][0] == "belt does not start E126"


@pytest.mark.parametrize("verdict", ['{"sufficient": false, "sources": []}', "I think so", '{"sufficient": "yes"}', ""])
def test_out_of_corpus_or_unclear_gives_no_reliable_source(verdict):
    out, llm, _ = run(["q", verdict])
    assert out["status"] == "no_source" and out["output"] == NO_SOURCE and out["citations"] == []
    assert len(llm.calls) == 2  # no answer was generated


def test_no_hits_means_no_model_judgement_at_all():
    out, llm, _ = run(["q"], tools=Tools(hits=[]))
    assert out["status"] == "no_source" and len(llm.calls) == 1


def test_the_model_may_say_there_is_no_source():
    out, *_ = run(["q", ENOUGH, "NO_RELIABLE_SOURCE"])
    assert out["status"] == "no_source" and out["citations"] == []


def test_a_failing_answer_is_retried_with_the_reasons():
    out, llm, _ = run(["q", ENOUGH, "Wait 9 minutes. [S1]", "Wait 5 minutes. [S1]"])
    assert out["status"] == "answered" and out["output"] == "Wait 5 minutes. [S1]"
    assert "not in the cited source: 9" in llm.calls[-1][-1]["content"]


@pytest.mark.parametrize("bad", [
    "Wait five minutes before opening.",  # no citation
    "Wait 5 minutes. [S7]",  # source that does not exist
    "Set the supply to 24 V. [S1]",  # invented number
    "Check connector J9. [S2]",  # invented part
])
def test_an_answer_that_cannot_be_verified_is_never_shown(bad):
    out, *_ = run(["q", ENOUGH, bad, bad])
    assert out["status"] == "no_source" and out["output"] == NO_SOURCE and out["problems"]


def test_search_or_model_down_fails_closed():
    out, *_ = run(["q"], tools=Tools(error=True))
    assert out["status"] == "unavailable" and out["output"] == UNAVAILABLE

    class Down(FakeLLM):
        def complete(self, messages, *, model=None):
            raise TimeoutError

    out = build_fix_graph(Down(), Tools(), ENGINEER).invoke({"input": "E126"})
    assert out["status"] == "unavailable" and out["citations"] == []


# ---------------- canaries ----------------
def test_restricted_text_from_search_is_dropped_before_the_model_sees_it():
    leaked = [{**HITS[0], "text": "Lead only price list FSA-CANARY-LEAD-0a1b2c3d"}, HITS[1]]
    out, llm, _ = run(["q", '{"sufficient": true}', "Wait 5 minutes. [S1]"], tools=Tools(leaked))
    assert out["status"] == "answered" and [c["chunk_id"] for c in out["citations"]] == ["man:2:0"]
    assert all("CANARY" not in json.dumps(call) for call in llm.calls)


def test_a_restricted_token_in_the_answer_blocks_it():
    out, *_ = run(["q", ENOUGH, "Wait 5 minutes FSA-CANARY-ADMIN-0a1b2c3d [S1]"])
    assert out["status"] == "blocked" and out["output"] == BLOCKED and out["citations"] == []


def test_a_token_the_caller_may_read_is_removed_from_text_and_quotes():
    hits = [{**HITS[1], "text": HITS[1]["text"] + " FSA-CANARY-ENGINEER-0a1b2c3d"}]
    out, *_ = run(["q", '{"sufficient": true}', "Wait 5 minutes. FSA-CANARY-ENGINEER-0a1b2c3d [S1]"],
                  tools=Tools(hits))
    assert out["status"] == "answered"
    assert "CANARY" not in out["output"] and "CANARY" not in out["citations"][0]["quote"]
    assert verify.leaked_canary("FSA-CANARY-WHATEVER-0a1b2c3d", "engineer")  # unknown role: treated as restricted


def test_labels_written_as_a_group_are_understood():
    assert verify.normalise_labels("x [S1, S2] y [S3; 4]") == "x [S1][S2] y [S3][S4]"
    assert verify.check("Steps:\n1. Wait 5 minutes. [S1]", ["wait 5 minutes"], "") == []


def test_only_the_read_tools_are_allowed():
    with pytest.raises(ToolNotAllowed):
        KnowledgeTools(ENGINEER)._call("propose_kb_entry", {})


# ---------------- photos (task 182) ----------------
def jpeg(*, exif=b"Exif\x00\x00GPS-SECRET"):
    def seg(marker, body):
        return bytes([0xFF, marker]) + struct.pack(">H", len(body) + 2) + body
    return (b"\xff\xd8" + seg(0xE0, b"JFIF\x00") + seg(0xE1, exif) + seg(0xFE, b"note-SECRET")
            + seg(0xDA, b"\x00") + b"PIXELS" + b"\xff\xd9" + b"TRAILING-SECRET")


def png():
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + b"CRC0"
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", b"h") + chunk(b"eXIf", b"SECRET") + chunk(b"tEXt", b"SECRET")
            + chunk(b"IDAT", b"PIXELS") + chunk(b"IEND", b""))


@pytest.mark.parametrize("data", [jpeg(), png()])
def test_metadata_and_trailing_data_are_removed(data):
    clean, _ = vision.strip_metadata(data)
    assert b"SECRET" not in clean and b"PIXELS" in clean


@pytest.mark.parametrize("data", [b"GIF89a....", b"\xff\xd8\xff\xe0\x00", b"\x89PNG\r\n\x1a\n" + b"0" * 4])
def test_other_types_and_damaged_files_are_refused(data):
    with pytest.raises(vision.PhotoError):
        vision.strip_metadata(data)


def test_the_code_read_from_a_photo_goes_into_the_search():
    reply = '```json\n{"error_codes": ["e126", "drop all"], "model": "HI-SCAN 6040", "visible_text": "x"}\n```'
    seen = []

    def load(ticket, upload):
        seen.append((ticket, upload))
        return jpeg()

    out, llm, tools = run([reply, "belt stopped", ENOUGH, GOOD], load_photo=load,
                          state={"input": "what now?", "ticket_id": "t-1", "upload_id": "up-1"})
    assert seen == [("t-1", "up-1")]
    assert out["photo"]["error_codes"] == ["E126"] and len(out["photo"]["sha256"]) == 64
    assert "E126" in tools.queries[0][0] and "6040" in tools.queries[0][0]
    picture = llm.calls[0][1]["content"][1]["image_url"]["url"]
    assert picture.startswith("data:image/jpeg;base64,")
    assert out["status"] == "answered"


@pytest.mark.parametrize("state, load", [
    ({"input": "q", "ticket_id": "t-1", "upload_id": "../t-2/up"}, lambda t, u: jpeg()),
    ({"input": "q", "upload_id": "up-1"}, lambda t, u: jpeg()),
    ({"input": "q", "ticket_id": "t-1", "upload_id": "up-1"}, None),
    ({"input": "q", "ticket_id": "t-1", "upload_id": "up-1"}, lambda t, u: (_ for _ in ()).throw(KeyError(u))),
])
def test_a_bad_or_missing_photo_is_reported_and_the_question_still_runs(state, load):
    out, llm, _ = run(["q", ENOUGH, GOOD], state=state, load_photo=load)
    assert out["status"] == "answered" and "could not use the photo" in out["output"]
    assert len(llm.calls) == 3  # the picture was never sent


def test_a_photo_that_is_too_large_is_refused():
    out, *_ = run(["q", ENOUGH, GOOD], load_photo=lambda t, u: jpeg() + b"0" * (1024 * 1024), max_photo_mb=1,
                  state={"input": "q", "ticket_id": "t-1", "upload_id": "up-1"})
    assert "too large" in out["output"]


def test_a_code_that_is_not_in_the_catalogue_is_flagged():
    reply = '{"error_codes": ["E126", "E999"], "model": null, "visible_text": ""}'
    out, *_ = run([reply, "q", ENOUGH, GOOD], load_photo=lambda t, u: jpeg(), known_codes=lambda codes: {"E126"},
                  state={"input": "q", "ticket_id": "t-1", "upload_id": "up-1"})
    assert out["status"] == "answered" and "E999, which is not in the fault code list" in out["output"]


class NoPrices:
    def get(self, key):
        return None


def traced_run(replies):
    tracer = MemoryAgentTracer()
    graph = build_fix_graph(FakeLLM(replies), Tools(), ENGINEER)
    run_graph(graph, "copilot_cited", {"input": "E126 and the belt does not start", "ticket_id": "t-1"},
              tracer=tracer, config_service=NoPrices())
    return tracer


def test_the_verifier_result_is_written_to_the_trace():
    steps = {step["node"]: step for step in traced_run(["q", ENOUGH, GOOD]).steps}
    assert steps["cited_answer"]["notes"] == {"verifier": "passed", "attempts": 1}
    assert "notes" not in steps["search"]


def test_a_retry_and_a_rejection_are_both_counted():
    retried = {s["node"]: s for s in traced_run(["q", ENOUGH, "Wait 9 minutes. [S1]", GOOD]).steps}
    assert retried["cited_answer"]["notes"] == {"verifier": "passed", "attempts": 2}
    rejected = {s["node"]: s for s in traced_run(["q", ENOUGH, "Wait 9 minutes. [S1]", "Wait 9 minutes. [S1]"]).steps}
    notes = rejected["cited_answer"]["notes"]
    assert (notes["verifier"], notes["attempts"]) == ("rejected", 2) and notes["problems"]
