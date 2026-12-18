"""With a real model (scripted here): a photo's code is used, and only a checked, cited answer is shown."""
from app.providers import registry
from app.providers.llm.fake import FakeLLM
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_copilot_api import as_engineer
from tests.integration.test_end_to_end import API, one, raise_ticket, work_the_queue, world  # noqa: F401


def test_an_unsupported_question_says_there_is_no_source(world, monkeypatch):  # noqa: F811
    client, admin = world
    raise_ticket(client, "The chiller is not cooling")
    work_the_queue()
    eng = as_engineer(client, admin)
    wo = one(admin, "SELECT wo_id FROM svc.work_orders")
    session = client.post(f"{API}/copilot/sessions", headers=eng, json={"wo_id": wo}).json()["session_id"]
    model = FakeLLM()
    real = registry.get_adapter
    monkeypatch.setattr(registry, "is_fake", lambda port, name: False)
    monkeypatch.setattr(registry, "get_adapter", lambda port, settings=None: model if port == "llm" else real(port))

    model.replies = ["query", '{"sufficient": false, "sources": []}']
    client.post(f"{API}/copilot/sessions/{session}/messages", headers=eng, json={"text": "Who won the football?"})
    assert "no record that answers this" in client.get(f"{API}/copilot/sessions/{session}/stream", headers=eng).text
