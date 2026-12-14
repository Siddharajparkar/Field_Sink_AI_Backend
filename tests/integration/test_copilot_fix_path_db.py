"""The fix path through the real knowledge-mcp server and PostgreSQL: the caller's rights reach the search."""
import json

import pytest

from app.modules.agents.graphs.copilot.fix_path import build_fix_graph
from app.modules.agents.graphs.copilot.tools import KnowledgeTools
from app.modules.mcp.servers.knowledge import server as knowledge_module
from app.providers.llm.fake import FakeLLM
from tests.integration.test_retrieval_hybrid import CHUNKS, ENGINEER, kb  # noqa: F401


@pytest.fixture
def engine(kb, monkeypatch):  # noqa: F811
    monkeypatch.setattr(knowledge_module, "get_engine", lambda: kb[0])
    return kb[0]


def test_engineer_gets_a_cited_answer_and_never_sees_a_lead_only_section(engine):
    question = CHUNKS["sop-lock:1.1:0"][1]
    llm = FakeLLM([question, '{"sufficient": true, "sources": [1]}', f"{question} [S1]"])
    out = build_fix_graph(llm, KnowledgeTools(ENGINEER), ENGINEER).invoke({"input": question})
    assert out["status"] == "answered", out
    assert out["citations"][0]["chunk_id"].count(":") == 2
    shown = json.dumps(llm.calls)
    assert CHUNKS["sop-gas:1.1:0"][1] not in shown  # lead-only text never reaches the model
