"""With a real model (scripted here): a photo's code is used, and only a checked, cited answer is shown."""
from app.providers import registry
from app.providers.llm.fake import FakeLLM
from tests.integration.test_auth_db import api  # noqa: F401  (world needs it)
from tests.integration.test_copilot_api import as_engineer
from tests.integration.test_end_to_end import API, one, raise_ticket, work_the_queue, world  # noqa: F401


def _talk(world, monkeypatch):  # noqa: F811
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

    def ask(text, replies):
        model.replies = list(replies)
        client.post(f"{API}/copilot/sessions/{session}/messages", headers=eng, json={"text": text})
        return client.get(f"{API}/copilot/sessions/{session}/stream", headers=eng).text

    return ask, model


def test_when_the_manuals_do_not_settle_it_the_model_answers_like_a_colleague(world, monkeypatch):  # noqa: F811
    ask, _ = _talk(world, monkeypatch)
    said = ask("what is an issue ?", ['{"scope": "in"}', "query",  # no manuals here: the search finds nothing, so no sufficiency check
                                       "Looks like the chiller is not cooling. Is the fan turning?"])
    assert "Is the fan turning?" in said and "no record that answers this" not in said


def test_when_the_model_fails_the_engineer_still_gets_the_job_facts(world, monkeypatch):  # noqa: F811
    ask, model = _talk(world, monkeypatch)

    def broken(messages, *, model=None):
        raise TimeoutError("model down")

    model.complete = broken
    said = ask("which parts do I need", [])
    assert "The assistant is slow right now" in said and "Parts" in said


def test_the_next_question_is_answered_with_the_conversation_in_mind(world, monkeypatch):  # noqa: F811
    ask, model = _talk(world, monkeypatch)
    ask("what is an issue ?", ['{"scope": "in"}', "query", "The chiller is not cooling."])
    ask("solution to this issue ?", ['{"scope": "in"}', "query", "Check the fan first."])
    last = model.calls[-1]
    assert any(m["role"] == "assistant" and "The chiller is not cooling." in m["content"] for m in last)
    assert any(m["role"] == "user" and "what is an issue" in m["content"] for m in last)
