"""SLM routing: triage uses the triage_model deployment, budget falls back correctly."""
from app.modules.agents.graphs.triage.graph import build as build_triage
from app.modules.agents.tracing import metered
from app.providers.llm.fake import FakeLLM
from app.providers.llm.interface import LLMResult

FAN = {"fault_id": "f1", "code": "E101", "title": "Unit not cooling", "severity": "high", "hours": [1, 3],
       "parts": [{"part_no": "FAN-1", "name": "Fan", "qty": 2, "unit_cost": 120.5}]}
LEAK = {"fault_id": "f2", "code": "E300", "title": "Water leaking", "severity": "low", "hours": [1], "parts": []}


class RecordingLLM:
    """Records the model argument of each call."""
    deployment = "fsai-chat"

    def __init__(self):
        self.calls: list[str | None] = []

    def complete(self, messages, *, model=None):
        self.calls.append(model)
        return LLMResult(text='{"fault_id": "f1"}', tokens_in=10, tokens_out=5)


def test_triage_graph_passes_model_to_llm():
    llm = RecordingLLM()
    graph = build_triage(llm, model="fsai-slm")
    graph.invoke({"summary": "odd noise", "faults": [FAN, LEAK], "labour_rate": 40, "max_retries": 0})
    assert llm.calls and all(m == "fsai-slm" for m in llm.calls)


def test_triage_graph_without_model_passes_none():
    llm = RecordingLLM()
    graph = build_triage(llm)
    graph.invoke({"summary": "odd noise", "faults": [FAN, LEAK], "labour_rate": 40, "max_retries": 0})
    assert llm.calls and all(m is None for m in llm.calls)


def test_budget_fallback_skips_when_already_on_mini(monkeypatch):
    """When the caller already uses the mini model and budget is exceeded, return empty (rule-based)."""
    llm = FakeLLM()
    m = metered(llm)
    from app.modules.agents import budget, tracing
    from app.modules.agents.tracing import MemoryAgentTracer, _Run, _run

    class StubConfig:
        def get(self, key):
            return {"agents.mini_model": "fsai-slm"}.get(key)

    monkeypatch.setattr(budget, "over_limit", lambda tid, graph=None: "today")
    monkeypatch.setattr(budget, "tell_leads", lambda w: None)
    monkeypatch.setattr(tracing, "get_config_service", StubConfig)
    tracer = MemoryAgentTracer()
    token = _run.set(_Run(tracer, "r1", None, "t-1"))
    try:
        result = m.complete([{"role": "user", "content": "hi"}], model="fsai-slm")
        assert result.text == "" and result.tokens_in == 0
    finally:
        _run.reset(token)


def test_budget_fallback_switches_to_mini_when_on_main(monkeypatch):
    """When the caller uses the main model and budget is exceeded, switch to mini."""
    llm = RecordingLLM()
    m = metered(llm)
    from app.modules.agents import budget, tracing
    from app.modules.agents.tracing import MemoryAgentTracer, _Run, _run

    class StubConfig:
        def get(self, key):
            return {"agents.mini_model": "fsai-slm"}.get(key)

    monkeypatch.setattr(budget, "over_limit", lambda tid, graph=None: "today")
    monkeypatch.setattr(budget, "tell_leads", lambda w: None)
    monkeypatch.setattr(tracing, "get_config_service", StubConfig)
    tracer = MemoryAgentTracer()
    token = _run.set(_Run(tracer, "r1", None, "t-1"))
    try:
        result = m.complete([{"role": "user", "content": "hi"}])
        assert result.tokens_in > 0
        assert llm.calls == ["fsai-slm"]
    finally:
        _run.reset(token)
