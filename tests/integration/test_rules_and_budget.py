"""Safety and legal words send a ticket to the lead; a spent budget stops model calls; the weekly report counts."""
from sqlalchemy import text

from app.core import policy
from app.modules.agents import budget
from app.modules.agents.tracing import MemoryAgentTracer, MeteredLLM, run_graph
from app.providers.llm.fake import FakeLLM
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_end_to_end import (  # noqa: F401  (world is a fixture)
    API,
    STAFF,
    auth,
    login,
    one,
    raise_ticket,
    work_the_queue,
    world,
)


def test_a_safety_ticket_goes_to_the_lead_and_is_counted(world):  # noqa: F811
    client, admin = world
    ticket = raise_ticket(client, "There is smoke and a burning smell from the chiller")
    work_the_queue()
    assert one(admin, "SELECT status FROM svc.tickets") == "escalated"
    lead = auth(login(client, email="lead@example.invalid", password=STAFF["password"]))
    report = client.get(f"{API}/lead/reports/weekly", headers=lead)
    assert report.status_code == 200, report.text
    assert (report.json()["tickets_raised"], report.json()["sent_to_lead"]) == (1, 1)
    reasons = [i["reason"] for i in client.get(f"{API}/lead/exceptions", headers=lead).json()["items"]]
    assert reasons and reasons[0].startswith("Safety:"), (ticket, reasons)


def test_rules_match_whole_words_only():
    assert policy.matched("we will send a legal notice") == ("legal", "legal notice")
    assert policy.matched("the smokehouse cooler hums") is None


def test_a_spent_budget_stops_model_calls(world, monkeypatch):  # noqa: F811
    _client, admin = world
    with admin.begin() as c:
        c.execute(text("INSERT INTO app.agent_runs (run_id, graph, status, cost) VALUES ('r-1', 'intake', 'completed', 5)"))
    monkeypatch.setattr(budget, "get_config_service", lambda: {"budget.per_day": 100})
    assert budget.over_limit(None) is None
    monkeypatch.setattr(budget, "get_config_service", lambda: {"budget.per_day": 1})
    assert budget.over_limit(None) == "today"

    model = FakeLLM()
    replies = []

    class Graph:
        checkpointer = None

        def invoke(self, payload, config=None):
            replies.append(MeteredLLM(model).complete([{"role": "user", "content": "hi"}]).text)
            return {}

    run_graph(Graph(), "intake", {}, tracer=MemoryAgentTracer())
    assert replies == [""] and model.calls == []
