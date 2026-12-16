import pytest

from app.core.audit import MemoryAuditWriter
from app.db.rls import RlsContext
from app.modules.mock_sms.work_order_controls import WorkOrderConflict
from app.modules.tool_gateway import service as gateway


class FakeConfigService:
    def __init__(self, threshold=100):

        self.threshold = threshold

    def get(self, key):

        if key == "approval.cost_threshold":
            return self.threshold

        raise KeyError(key)


@pytest.fixture
def gateway_setup(monkeypatch):

    writer = MemoryAuditWriter()

    monkeypatch.setattr(
        gateway,
        "get_audit_writer",
        lambda: writer,
    )

    monkeypatch.setattr(
        gateway,
        "get_config_service",
        lambda: FakeConfigService(),
    )

    gateway.reset_gateway_state()

    yield writer

    gateway.reset_gateway_state()


def test_valid_payload_is_accepted():

    gateway.validate_payload(
        "create_ticket",
        {
            "customer_id": "C-001",
            "asset_id": "A-001",
            "summary": "Pump failure",
        },
    )


def test_invalid_payload_is_rejected():

    with pytest.raises(gateway.ToolValidationError):
        gateway.validate_payload(
            "create_ticket",
            {
                "customer_id": "C-001",
                "asset_id": "A-001",
            },
        )


def test_unknown_tool_is_rejected():

    with pytest.raises(gateway.ToolGatewayError):
        gateway.validate_payload("unknown_tool", {})


def test_engineer_cannot_create_ticket(gateway_setup):

    with pytest.raises(gateway.ToolAuthorizationError):
        gateway.execute_write(
            "create_ticket",
            {
                "customer_id": "C-001",
                "asset_id": "A-001",
                "summary": "Pump failure",
            },
            actor=RlsContext(role="engineer"),
            idempotency_key="ticket-denied-1",
            operation=lambda: {"ticket_id": "T-001"},
        )


def test_create_ticket_records_audit(gateway_setup):

    writer = gateway_setup

    result = gateway.execute_write(
        "create_ticket",
        {
            "customer_id": "C-001",
            "asset_id": "A-001",
            "summary": "Pump failure",
        },
        actor=RlsContext(role="lead"),
        idempotency_key="ticket-create-1",
        operation=lambda: {"ticket_id": "T-001"},
        snapshot=lambda: {"status": "not_created"},
        inverse_op={"operation": "delete_ticket"},
    )

    assert result["ticket_id"] == "T-001"

    assert len(writer.entries) == 1

    entry = writer.entries[0]

    assert entry.action == "tool_gateway.create_ticket"

    assert entry.entity == "T-001"

    assert entry.before == {"status": "not_created"}

    assert entry.after == {"ticket_id": "T-001"}

    assert entry.inverse_op == {"operation": "delete_ticket"}


def test_idempotency_does_not_execute_write_twice(gateway_setup):

    calls = []

    def operation():

        calls.append(1)

        return {"ticket_id": "T-002"}

    kwargs = {
        "tool_name": "create_ticket",
        "payload": {
            "customer_id": "C-002",
            "asset_id": "A-002",
            "summary": "Motor issue",
        },
        "actor": RlsContext(role="lead"),
        "idempotency_key": "ticket-replay-1",
        "operation": operation,
    }

    first = gateway.execute_write(**kwargs)

    second = gateway.execute_write(**kwargs)

    assert first == second

    assert len(calls) == 1

    assert len(gateway_setup.entries) == 1


def test_reusing_idempotency_key_with_different_payload_fails(
    gateway_setup,
):

    actor = RlsContext(role="lead")

    gateway.execute_write(
        "create_ticket",
        {
            "customer_id": "C-001",
            "asset_id": "A-001",
            "summary": "First issue",
        },
        actor=actor,
        idempotency_key="ticket-conflict-1",
        operation=lambda: {"ticket_id": "T-001"},
    )

    with pytest.raises(WorkOrderConflict):
        gateway.execute_write(
            "create_ticket",
            {
                "customer_id": "C-002",
                "asset_id": "A-002",
                "summary": "Different issue",
            },
            actor=actor,
            idempotency_key="ticket-conflict-1",
            operation=lambda: {"ticket_id": "T-002"},
        )


def test_empty_idempotency_key_is_rejected(gateway_setup):

    with pytest.raises(gateway.ToolValidationError):
        gateway.execute_write(
            "create_ticket",
            {
                "customer_id": "C-001",
                "asset_id": "A-001",
                "summary": "Pump failure",
            },
            actor=RlsContext(role="lead"),
            idempotency_key="",
            operation=lambda: {"ticket_id": "T-001"},
        )


def test_work_order_cost_above_threshold_requires_approval(
    gateway_setup,
):

    with pytest.raises(WorkOrderConflict):
        gateway.execute_write(
            "create_work_order",
            {
                "ticket_id": "T-001",
                "est_cost": 500,
                "engineer_id": None,
                "est_hours": None,
                "approval_ref": None,
            },
            actor=RlsContext(role="lead"),
            idempotency_key="work-order-high-cost-1",
            operation=lambda: {"wo_id": "WO-001"},
        )


def test_work_order_with_approval_is_allowed(gateway_setup):

    writer = gateway_setup

    result = gateway.execute_write(
        "create_work_order",
        {
            "ticket_id": "T-001",
            "est_cost": 500,
            "engineer_id": None,
            "est_hours": None,
            "approval_ref": "APR-001",
        },
        actor=RlsContext(role="lead"),
        idempotency_key="work-order-approved-1",
        operation=lambda: {"wo_id": "WO-001"},
    )

    assert result["wo_id"] == "WO-001"

    assert len(writer.entries) == 1


def test_update_status_allows_engineer(gateway_setup):

    result = gateway.execute_write(
        "update_work_order_status",
        {
            "wo_id": "WO-001",
            "status": "in_progress",
        },
        actor=RlsContext(role="engineer"),
        idempotency_key="work-order-status-1",
        operation=lambda: {
            "wo_id": "WO-001",
            "status": "in_progress",
            "version": 2,
        },
    )

    assert result["status"] == "in_progress"

    assert result["version"] == 2
