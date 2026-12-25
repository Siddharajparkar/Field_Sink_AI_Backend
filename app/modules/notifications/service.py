"""notifications module logic. Other modules call these functions, never this module's tables.

Without a database (development) the notices are kept in memory and also go out through the notifier port.
With a database they are rows of app.notifications (decision D-043), so they survive a restart and every
process sees them.
"""
import asyncio
import json
import logging
import threading
import time
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime
from functools import lru_cache

from sqlalchemy import Engine
from sqlalchemy import text as sql_text

from app.core import notice_context
from app.core.deps import on_reset
from app.modules.auth.service import users_with_role
from app.modules.notifications.models import Kind, Notification
from app.providers import registry
from app.providers.notifier.interface import NotificationMessage

log = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, notifier=None, clock: Callable[[], datetime] = lambda: datetime.now(UTC),
                 engine: Engine | None = None):
        self._engine = engine
        self._items: list[Notification] = []
        self._lock = threading.Lock()
        self._notifier = notifier
        self._clock = clock

    def create(self, user_id: str, kind: Kind, text: str, payload: dict | None = None) -> Notification:
        about = notice_context.ticket.get()
        payload = {**(payload or {}), **({"ticket_id": about} if about and "ticket_id" not in (payload or {}) else {})}
        if self._engine is not None and payload.get("ticket_id") and "wo_id" not in payload:
            with self._engine.connect() as conn:  # an engineer's screens are opened by work order
                wo_id = conn.execute(sql_text("SELECT wo_id FROM svc.work_orders WHERE ticket_id = :t "
                                              "ORDER BY created_at DESC LIMIT 1"), {"t": payload["ticket_id"]}).scalar()
            payload = {**payload, **({"wo_id": wo_id} if wo_id else {})}
        note = Notification(notification_id=f"n-{uuid.uuid4().hex[:12]}", user_id=user_id, kind=kind, text=text,
                            payload=payload, created_at=self._clock())
        if self._engine is not None:
            with self._engine.begin() as conn:
                conn.execute(sql_text("INSERT INTO app.notifications (notification_id, user_id, kind, text, created_at, "
                                      "payload) VALUES (:i, :u, :k, :t, :c, CAST(:p AS jsonb))"),
                             {"i": note.notification_id, "u": user_id, "k": kind, "t": note.text, "c": note.created_at,
                              "p": json.dumps(payload)})
            self._email(note)
            return note
        with self._lock:
            self._items.append(note)
        if self._notifier is not None:
            self._notifier.send(NotificationMessage(user_id=user_id, kind=kind, text=text))
        return note

    def _email(self, note: Notification) -> None:
        """An outbound notifier (ADAPTERS__NOTIFIER=azure) also sends the notice; the stored notice is already safe."""
        if self._notifier is None:
            return
        try:
            self._notifier.send(NotificationMessage(user_id=note.user_id, kind=note.kind, text=note.text))
        except Exception:
            log.warning("the outbound notice to %s could not be sent", note.user_id, exc_info=True)

    def notify_role(self, role: str, kind: Kind, text: str, payload: dict | None = None) -> list[Notification]:
        return [self.create(u["user_id"], kind, text, payload) for u in users_with_role(role)]

    def _rows(self, user_id: str, order: str, unread_only: bool = False, offset: int = 0) -> list[Notification]:
        sql = ("SELECT notification_id, user_id, kind, text, payload, read_at, created_at FROM app.notifications "
               "WHERE user_id = :u" + (" AND read_at IS NULL" if unread_only else "") +
               f" ORDER BY created_at {order}, notification_id {order} OFFSET :o")
        with self._engine.connect() as conn:
            rows = conn.execute(sql_text(sql), {"u": user_id, "o": offset}).all()
        return [Notification(notification_id=r.notification_id, user_id=r.user_id, kind=r.kind, text=r.text, payload=r.payload or {},
                             read=r.read_at is not None, created_at=r.created_at) for r in rows]

    def list_for(self, user_id: str, unread_only: bool = False) -> list[Notification]:
        if self._engine is not None:
            return self._rows(user_id, "DESC", unread_only)
        with self._lock:
            mine = [n for n in self._items if n.user_id == user_id and not (unread_only and n.read)]
        return list(reversed(mine))

    def mark_read(self, user_id: str, notification_id: str) -> Notification | None:
        if self._engine is not None:
            with self._engine.begin() as conn:
                conn.execute(sql_text("UPDATE app.notifications SET read_at = COALESCE(read_at, now()) "
                                  "WHERE notification_id = :i AND user_id = :u"), {"i": notification_id, "u": user_id})
            return next((n for n in self._rows(user_id, "DESC") if n.notification_id == notification_id), None)
        with self._lock:
            for i, n in enumerate(self._items):
                if n.notification_id == notification_id and n.user_id == user_id:
                    self._items[i] = n.model_copy(update={"read": True})
                    return self._items[i]
        return None

    def after(self, user_id: str, cursor: int) -> tuple[list[Notification], int]:
        """This user's notifications from position `cursor` on (oldest first), and the next cursor."""
        if self._engine is not None:
            new = self._rows(user_id, "ASC", offset=cursor)
            return new, cursor + len(new)
        with self._lock:
            return [n for n in self._items[cursor:] if n.user_id == user_id], len(self._items)

    # ---- the three events ----
    def ticket_done(self, user_id: str, ticket_id: str) -> Notification:
        return self.create(user_id, "ticket_done", f"Ticket {ticket_id} is done.", {"ticket_id": ticket_id})

    def approval_needed(self, ticket_id: str, approval_id: str) -> list[Notification]:
        return self.notify_role("lead", "approval_needed", f"Ticket {ticket_id} needs your approval.",
                                {"ticket_id": ticket_id, "approval_id": approval_id})

    def escalation(self, ticket_id: str, reason: str) -> list[Notification]:
        return self.notify_role("lead", "escalation", f"Ticket {ticket_id} was escalated: {reason}",
                                {"ticket_id": ticket_id, "reason": reason})


@lru_cache
def get_service() -> NotificationService:
    from app.core.deps import get_engine

    engine = get_engine()
    # with a database the bell is the stored notice; an outbound notifier (azure) is added to it, never replaces it
    outbound = engine is None or registry.selected()["notifier"] not in ("fake", "inapp")
    return NotificationService(registry.get_adapter("notifier") if outbound else None, engine=engine)


on_reset(get_service.cache_clear)




def sse(seq: int, event: str, data: dict) -> str:
    return f"id: {seq}\nevent: {event}\ndata: {json.dumps(data)}\n\n"


async def stream(service: NotificationService, user_id: str, wait: float, poll: float = 0.5,
                 ping_every: float = 15.0) -> AsyncIterator[str]:
    """Unread notifications first, then new ones as they arrive, for `wait` seconds. Ends with `done`."""
    last = -1
    backlog, cursor = service.after(user_id, 0)
    for note in backlog:
        if not note.read:
            last += 1
            yield sse(last, "notification", note.model_dump(mode="json"))
    deadline = time.monotonic() + wait
    next_ping = time.monotonic() + ping_every
    while time.monotonic() < deadline:
        await asyncio.sleep(poll)
        new, cursor = service.after(user_id, cursor)
        for note in new:
            last += 1
            yield sse(last, "notification", note.model_dump(mode="json"))
        if time.monotonic() >= next_ping:
            next_ping += ping_every
            yield sse(last, "ping", {})
    yield sse(last + 1, "done", {})
