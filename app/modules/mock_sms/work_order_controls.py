"""Database-independent safety controls for Mock SMS work-order writes.

The in-memory ledger is for development and testing only.

Production requires durable database-backed idempotency and versioning.

"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from typing import Any


class WorkOrderConflict(ValueError):

    """A write conflicts with the current state (HTTP 409)."""

    status_code = 409


class WorkOrderPreconditionFailed(WorkOrderConflict):

    """The expected work-order version is stale."""


class MissingIdempotencyKey(ValueError):

    """A write request did not supply an idempotency key."""


@dataclass(frozen=True)

class IdempotentResult:

    request_hash: str

    response: dict[str, Any]


class InMemoryWriteLedger:

    """Thread-safe, process-local idempotency and version ledger."""

    def __init__(self) -> None:

        self._lock = threading.RLock()

        self._idempotency: dict[str, IdempotentResult] = {}

        self._versions: dict[str, int] = {}

    @staticmethod

    def request_hash(payload: dict[str, Any]) -> str:

        canonical = json.dumps(

            payload,

            sort_keys=True,

            separators=(",", ":"),

            default=str,

        )

        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def execute(

        self,

        key: str,

        payload: dict[str, Any],

        operation: Callable[[], dict[str, Any]],

    ) -> dict[str, Any]:

        if not isinstance(key, str) or not key.strip():

            raise MissingIdempotencyKey(

                "Idempotency-Key is required for work-order writes"

            )

        digest = self.request_hash(payload)

        with self._lock:

            previous = self._idempotency.get(key)

            if previous:

                if previous.request_hash != digest:

                    raise WorkOrderConflict(

                        "Idempotency-Key was already used with a different request"

                    )

                return deepcopy(previous.response)

            result = operation()

            if not isinstance(result, dict):

                raise TypeError("Write operation must return a dictionary")

            self._idempotency[key] = IdempotentResult(

                digest,

                deepcopy(result),

            )

            return deepcopy(result)

    def update_versioned(

        self,

        entity_id: str,

        expected_version: int,

        changes: dict[str, Any],

        current: dict[str, Any],

    ) -> dict[str, Any]:

        if not entity_id:

            raise ValueError("entity_id is required")

        if (

            isinstance(expected_version, bool)

            or not isinstance(expected_version, int)

            or expected_version < 1

        ):

            raise ValueError("expected_version must be a positive integer")

        with self._lock:

            actual = self._versions.setdefault(

                entity_id,

                int(current.get("version", 1)),

            )

            if expected_version != actual:

                raise WorkOrderPreconditionFailed(

                    f"Stale work-order version: expected {expected_version}, "

                    f"current version is {actual}"

                )

            updated = {

                **deepcopy(current),

                **deepcopy(changes),

                "version": actual + 1,

            }

            self._versions[entity_id] = actual + 1

            return updated


def enforce_cost_threshold(

    est_cost: float,

    threshold: float | None,

    approval_ref: str | None,

) -> None:

    """Reject estimates at or above the configured threshold without approval."""

    if (

        isinstance(est_cost, bool)

        or not isinstance(est_cost, (int, float))

        or est_cost < 0

    ):

        raise ValueError("est_cost must be a non-negative number")

    if threshold is None:

        raise RuntimeError(

            "approval.cost_threshold is not configured; refusing work-order write"

        )

    if (

        isinstance(threshold, bool)

        or not isinstance(threshold, (int, float))

        or threshold < 0

    ):

        raise RuntimeError(

            "approval.cost_threshold must be a non-negative number"

        )

    if est_cost >= threshold and not (

        isinstance(approval_ref, str) and approval_ref.strip()

    ):

        raise WorkOrderConflict(

            "Work-order estimate is at or above the approval threshold; "

            "approval_ref is required"

        )


# Local development/testing only. Not a production persistence mechanism.

local_write_ledger = InMemoryWriteLedger()
 