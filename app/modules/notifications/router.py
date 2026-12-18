"""Notifications routes: list, create, mark read, and a live SSE stream."""
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.core.contract import contract_roles
from app.core.fixtures import cursor_param, limit_param, paginate
from app.core.security import Claims
from app.modules.notifications import service
from app.modules.notifications.models import NotificationCreate

router = APIRouter(tags=["notifications"])

LIST_ROLES = contract_roles("listNotifications")
STREAM_ROLES = contract_roles("streamNotifications")
CREATE_ROLES = contract_roles("createNotification")
READ_ROLES = contract_roles("markNotificationRead")


@router.get("/notifications", operation_id="listNotifications")
def list_notifications(unread: bool = Query(False), limit: int = Depends(limit_param),
                       cursor: str | None = Depends(cursor_param), claims: Claims = Depends(LIST_ROLES)):
    notes = service.get_service().list_for(claims.sub, unread_only=unread)
    return paginate([n.model_dump(mode="json") for n in notes], limit, cursor)


@router.post("/notifications", operation_id="createNotification", status_code=201,
             dependencies=[Depends(CREATE_ROLES)])
def create_notification(body: NotificationCreate):
    return service.get_service().create(body.user_id, body.kind, body.text, body.payload).model_dump(mode="json")


@router.post("/notifications/{id}/read", operation_id="markNotificationRead")
def mark_notification_read(id: str, claims: Claims = Depends(READ_ROLES)):
    note = service.get_service().mark_read(claims.sub, id)
    if note is None:
        raise HTTPException(404, f"Unknown notification: {id}")
    return note.model_dump(mode="json")


@router.get("/notifications/stream", operation_id="streamNotifications")
def stream_notifications(wait: int = Query(0, ge=0, le=60), claims: Claims = Depends(STREAM_ROLES)):
    """wait = seconds to stay open for new notifications. The client reconnects when it ends."""
    body = service.stream(service.get_service(), claims.sub, wait)
    return StreamingResponse(body, media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
