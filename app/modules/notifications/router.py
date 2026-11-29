"""Notifications module routes: list and live stream. Phase 0: one fixed notification."""
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.core.contract import guard
from app.core.fixtures import NOW, cursor_param, limit_param, paginate

router = APIRouter(tags=["notifications"])

_NOTE = {"notification_id": "n-1", "kind": "ticket.status", "text": "Your ticket was triaged.", "read": False,
         "created_at": NOW}


@router.get("/notifications", operation_id="listNotifications", dependencies=guard("listNotifications"))
def list_notifications(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate([_NOTE], limit, cursor)


@router.get("/notifications/stream", operation_id="streamNotifications", dependencies=guard("streamNotifications"))
def stream_notifications():
    def body():
        yield f"id: 0\nevent: notification\ndata: {json.dumps(_NOTE)}\n\n"
        yield "id: 1\nevent: done\ndata: {}\n\n"

    return StreamingResponse(body(), media_type="text/event-stream")
