"""The ticket a notification is about. Set while a notice is sent; the notification service stores it with the notice so
the app can open that ticket when the notice is tapped."""
from contextvars import ContextVar

ticket: ContextVar[str | None] = ContextVar("notice_ticket", default=None)
