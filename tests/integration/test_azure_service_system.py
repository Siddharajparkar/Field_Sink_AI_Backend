"""The Azure service system reads and writes the real FieldServe tables (a scratch PostgreSQL stands in for Azure's)."""
from sqlalchemy import text

from app.providers.service_system.azure import AzureServiceSystem
from tests.integration.test_ticket_lifecycle import engine  # noqa: F401  (a fixture)


def test_a_ticket_created_through_the_port_is_a_real_ticket(engine):  # noqa: F811
    system = AzureServiceSystem(engine)
    ticket = system.create_ticket("c1", "a1", "Chiller not cooling")
    assert system.get_ticket(ticket["ticket_id"])["summary"] == "Chiller not cooling"
    assert system.get_ticket("nope") is None
    asset = system.get_asset("a1")
    assert asset["serial_no"] == "SN1" and asset["model_name"] == "Chiller X" and asset["customer_id"] == "c1"
    assert system.get_asset("nope") is None
    with engine.begin() as c:
        c.execute(text("INSERT INTO svc.work_orders (wo_id, ticket_id, status) VALUES ('wo-9', :t, 'open')"), {"t": ticket["ticket_id"]})
    assert system.get_work_order("wo-9")["ticket_id"] == ticket["ticket_id"]
    assert system.get_work_order("nope") is None
