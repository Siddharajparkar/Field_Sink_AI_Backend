"""Notifier port: tell a user something (in-app, email, ...)."""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class NotificationMessage:
    user_id: str
    kind: str
    text: str


class NotifierPort(Protocol):
    def send(self, message: NotificationMessage) -> None: ...
