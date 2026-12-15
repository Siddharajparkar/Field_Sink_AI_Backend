import pytest

from app.modules.mock_sms.work_order_controls import (

    InMemoryWriteLedger,

    MissingIdempotencyKey,

    WorkOrderConflict,

    WorkOrderPreconditionFailed,

    enforce_cost_threshold,

)


def test_cost_below_threshold_is_allowed():

    enforce_cost_threshold(49999, 50000, None)


def test_cost_at_threshold_requires_approval():

    with pytest.raises(WorkOrderConflict):

        enforce_cost_threshold(50000, 50000, None)


def test_cost_above_threshold_requires_approval():

    with pytest.raises(WorkOrderConflict):

        enforce_cost_threshold(50001, 50000, None)


def test_approval_reference_allows_high_cost():

    enforce_cost_threshold(50000, 50000, "APR-001")


def test_missing_threshold_fails_closed():

    with pytest.raises(RuntimeError):

        enforce_cost_threshold(100, None, None)


def test_idempotency_replays_previous_result():

    ledger = InMemoryWriteLedger()

    calls = []

    def operation():

        calls.append(1)

        return {"wo_id": "WO-001"}

    first = ledger.execute("key-1", {"cost": 100}, operation)

    second = ledger.execute("key-1", {"cost": 100}, operation)

    assert first == second

    assert len(calls) == 1


def test_idempotency_rejects_different_payload():

    ledger = InMemoryWriteLedger()

    ledger.execute("key-1", {"cost": 100}, lambda: {"ok": True})

    with pytest.raises(WorkOrderConflict):

        ledger.execute("key-1", {"cost": 200}, lambda: {"ok": True})


def test_idempotency_requires_key():

    with pytest.raises(MissingIdempotencyKey):

        InMemoryWriteLedger().execute(

            "", {"cost": 100}, lambda: {"ok": True}

        )


def test_version_increments():

    ledger = InMemoryWriteLedger()

    current = {"wo_id": "WO-001", "version": 1}

    updated = ledger.update_versioned(

        "WO-001", 1, {"status": "IN_PROGRESS"}, current

    )

    assert updated["version"] == 2

    assert updated["status"] == "IN_PROGRESS"


def test_stale_version_is_rejected():

    ledger = InMemoryWriteLedger()

    current = {"wo_id": "WO-001", "version": 1}

    updated = ledger.update_versioned(

        "WO-001", 1, {"status": "IN_PROGRESS"}, current

    )

    with pytest.raises(WorkOrderPreconditionFailed):

        ledger.update_versioned(

            "WO-001", 1, {"status": "CLOSED"}, updated

        )
 