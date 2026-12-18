"""Fake notifier: remembers what was sent."""
from app.providers.notifier.interface import NotificationMessage

IS_FAKE = True


class FakeNotifier:
    def __init__(self):
        self.sent: list[NotificationMessage] = []

    def send(self, message: NotificationMessage) -> None:
        self.sent.append(message)


def create() -> FakeNotifier:
    return FakeNotifier()
