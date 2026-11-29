"""Sync module routes: offline batch replay. Phase 0: every op is reported as applied."""
from fastapi import APIRouter

from app.core.contract import guard
from app.core.fixtures import NOW

router = APIRouter(tags=["sync"])


@router.post("/sync/batch", operation_id="syncBatch", dependencies=guard("syncBatch"))
def sync_batch(body: dict):
    results = [{"op_id": item.get("op_id", ""), "outcome": "applied"} for item in body.get("items", [])]
    return {"server_time": NOW, "results": results}
