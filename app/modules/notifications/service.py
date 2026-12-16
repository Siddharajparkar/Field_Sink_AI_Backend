"""notifications module logic. Other modules call these functions, never this module's tables.

Phase 0: an in-memory store. Each new notification also goes out through the notifier port.
"""
import asyncio
import json
import threading
import time
import uuid
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime
from functools import lru_cache

from app.modules.auth.service import users_with_role
from app.modules.notifications.models import Kind, Notification
from app.providers import registry
from app.providers.notifier.interface import NotificationMessage


class NotificationService:
    def __init__(self, notifier=None, clock: Callable[[], datetime] = lambda: datetime.now(UTC)):
        self._items: list[Notification] = []
        self._lock = threading.Lock()
        self._notifier = notifier
        self._clock = clock

    def create(self, user_id: str, kind: Kind, text: str, payload: dict | None = None) -> Notification:
        note = Notification(notification_id=f"n-{uuid.uuid4().hex[:12]}", user_id=user_id, kind=kind, text=text,
                            payload=payload or {}, created_at=self._clock())
        with self._lock:
            self._items.append(note)
        if self._notifier is not None:
            self._notifier.send(NotificationMessage(user_id=user_id, kind=kind, text=text))
        return note

    def notify_role(self, role: str, kind: Kind, text: str, payload: dict | None = None) -> list[Notification]:
        return [self.create(u["user_id"], kind, text, payload) for u in users_with_role(role)]

    def list_for(self, user_id: str, unread_only: bool = False) -> list[Notification]:
        with self._lock:
            mine = [n for n in self._items if n.user_id == user_id and not (unread_only and n.read)]
        return list(reversed(mine))

    def mark_read(self, user_id: str, notification_id: str) -> Notification | None:
        with self._lock:
            for i, n in enumerate(self._items):
                if n.notification_id == notification_id and n.user_id == user_id:
                    self._items[i] = n.model_copy(update={"read": True})
                    return self._items[i]
        return None

    def after(self, user_id: str, cursor: int) -> tuple[list[Notification], int]:
        """This user's notifications from position `cursor` on (oldest first), and the next cursor."""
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


class _SelectedNotifier:
    """The notifier chosen in the settings, looked up on every send (the service itself lives as long as the app)."""

    def send(self, message: NotificationMessage) -> None:
        registry.get_adapter("notifier").send(message)


@lru_cache
def get_service() -> NotificationService:
    return NotificationService(_SelectedNotifier())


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
