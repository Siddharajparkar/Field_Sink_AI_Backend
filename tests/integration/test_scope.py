"""Each assistant keeps to its own job and equipment (B2): one line otherwise."""
import json

from sqlalchemy import text

from app.core.deps import get_config_service
from app.modules.agents import scope
from app.providers import registry as providers
from app.providers.llm.fake import FakeLLM
from tests.integration.test_ticket_lifecycle import engine, new_ticket  # noqa: F401


def setup(engine):  # noqa: F811
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.product_models (model_id, name) VALUES ('m-other', 'Washer 9000')"))
        model = c.execute(text("SELECT model_id FROM svc.assets WHERE asset_id = 'a1'")).scalar_one()
        for fault, code, m in (("f-own", "E300", model), ("f-else", "E777", "m-other")):
            c.execute(text("INSERT INTO svc.fault_codes (fault_id, model_id, code, title) VALUES (:f, :m, :c, 't')"),
                      {"f": fault, "m": m, "c": code})
    tid, other = new_ticket(engine), new_ticket(engine)
    return tid, other, {"ticket_id": tid, "wo_id": "wo-x", "model_id": model, "model_name": "Chiller"}


def judge(monkeypatch, *replies):
    llm = FakeLLM(list(replies))
    real = providers.get_adapter
    monkeypatch.setattr(providers, "get_adapter", lambda port: llm if port == "llm" else real(port))


def test_records_stop_other_tickets_unknown_codes_and_other_machines(engine, monkeypatch):  # noqa: F811
    tid, other, job = setup(engine)
    for message, expected in ((f"what happened on {other}?", "other_ticket"), ("status of TKT-26-09001", "other_ticket"),
                              ("what does error E999 mean", "unknown_code"), ("and E777?", "unknown_code"),
                              ("my Washer 9000 leaks", "other_product")):
        judge(monkeypatch, '{"scope": "in"}')
        assert scope.engineer(engine, message, job, []) == expected, message
    judge(monkeypatch, '{"scope": "in"}')
    assert scope.engineer(engine, f"what next on {tid}, error E300?", job, []) is None


def test_the_model_judges_the_rest_and_the_answer_is_one_configured_line(engine, monkeypatch):  # noqa: F811
    _, _, job = setup(engine)
    judge(monkeypatch, json.dumps({"scope": "other_product"}), "nonsense")
    assert scope.engineer(engine, "my Toyota engine is overheating", job, []) == "other_product"
    assert scope.engineer(engine, "which parts do I need", job, []) is None  # no usable verdict: the answer goes on
    for audience in ("engineer", "customer"):
        for line in get_config_service().require(f"bot.refusals_{audience}").values():
            assert "\n" not in line and len(line) < 90
    assert scope.refusal("customer", "something new") == get_config_service().require("bot.refusals_customer")["unrelated"]
