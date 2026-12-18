"""Priority follows the response time left and the cost; the visit pack has tools and depots."""
from datetime import timedelta

from sqlalchemy import text

from app.core import deps
from app.modules.agents import facts
from app.modules.tickets import service_level
from tests.integration.test_ticket_api import api  # noqa: F401  (the fixture)


def test_time_left_and_cost_raise_priority(api):  # noqa: F811
    _client, engine, _hdr = api
    with engine.begin() as c:
        c.execute(text("DELETE FROM svc.contracts"))
        c.execute(text("INSERT INTO svc.contracts (contract_id, customer_id, asset_id, response_hours) "
                       "VALUES ('ct', 'c-1', 'a1', 24)"))
        c.execute(text("INSERT INTO svc.tickets (ticket_id, customer_id, asset_id, summary, status, priority) "
                       "VALUES ('T-P', 'c-1', 'a1', 's', 'new', 'medium')"))
    due = service_level.response_due(engine, "T-P")

    def level(hours_left, cost=10):
        return service_level.pressure(engine, "T-P", cost, 1000, now=due - timedelta(hours=hours_left))

    assert [level(20), level(5), level(1), level(-3)] == ["", "high", "critical", "critical"]
    assert level(20, cost=5000) == "high"
    assert facts.visit_extras(engine, {"model_id": "m"}, "e-1", [])[1] == {}
    assert deps.get_config_service().get("visit_pack.tools")
