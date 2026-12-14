"""In-app notifier: the notification is a row in app.notifications that the app shows (decision D-043).

No email, no text message and no external service. The frontend reads it with GET /notifications and the stream.
Needs DATABASE_URL. Selecting it is ADAPTERS__NOTIFIER=inapp.
"""
import uuid

from sqlalchemy import Engine, text

from app.providers.notifier.interface import NotificationMessage

IS_FAKE = False


class InAppNotifier:
    def __init__(self, engine: Engine):
        self.engine = engine

    def send(self, message: NotificationMessage) -> None:
        with self.engine.begin() as conn:
            conn.execute(
                text("INSERT INTO app.notifications (notification_id, user_id, kind, text) "
                     "VALUES (:id, :user_id, :kind, :text)"),
                {"id": uuid.uuid4().hex, "user_id": message.user_id, "kind": message.kind, "text": message.text})


def create() -> InAppNotifier:
    from app.core.deps import get_engine

    engine = get_engine()
    if engine is None:
        raise RuntimeError("The in-app notifier needs DATABASE_URL.")
    return InAppNotifier(engine)
