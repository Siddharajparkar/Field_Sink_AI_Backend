"""Azure Communication Services Email adapter for the notifier port, over plain HTTPS (httpx, no extra package).

What it does: every notification the app creates (the same text the bell shows) is also sent as an email to that user.
The bell keeps working: the notification is stored first, the email is an addition, and a failed email is logged and
never stops the job that raised the notification.

Select it with ADAPTERS__NOTIFIER=azure. Needs an Azure Communication Services resource with an Email Communication
Service and a verified sender domain connected to it. Environment variables (names only):
  AZURE_COMMUNICATION_CONNECTION_STRING   endpoint=https://<resource>.communication.azure.com/;accesskey=<key>
  AZURE_EMAIL_SENDER                      the sender address of the verified domain, for example donotreply@<domain>
Optional: AZURE_EMAIL_TIMEOUT_SECONDS (default 10).
In Key Vault the connection string is kept as azure-communication-connection-string.

The address comes from app.users.email of the notified user (users without an email are skipped). The email says what
the notification says: no ticket text beyond it is added.
"""
import base64
import hashlib
import hmac
import logging
import os
from datetime import UTC, datetime
from urllib.parse import urlsplit

import httpx
from sqlalchemy import Engine, text

from app.providers.notifier.interface import NotificationMessage

log = logging.getLogger(__name__)
IS_FAKE = False
API_VERSION = "2023-03-31"
DEFAULT_TIMEOUT_SECONDS = 10.0


def parse_connection_string(value: str) -> tuple[str, str]:
    """(endpoint, access key) from 'endpoint=...;accesskey=...'."""
    parts = dict(p.split("=", 1) for p in value.split(";") if "=" in p)
    endpoint = parts.get("endpoint", "").rstrip("/")
    key = parts.get("accesskey", "")
    if not endpoint or not key:
        raise RuntimeError("AZURE_COMMUNICATION_CONNECTION_STRING needs endpoint=... and accesskey=...")
    return endpoint, key


def sign(method: str, url: str, body: bytes, key: str, now: datetime | None = None) -> dict[str, str]:
    """The HMAC-SHA256 headers Azure Communication Services asks for."""
    now = now or datetime.now(UTC)
    parts = urlsplit(url)
    date = now.strftime("%a, %d %b %Y %H:%M:%S GMT")
    content_hash = base64.b64encode(hashlib.sha256(body).digest()).decode()
    path = parts.path + (f"?{parts.query}" if parts.query else "")
    to_sign = f"{method.upper()}\n{path}\n{date};{parts.netloc};{content_hash}"
    signature = base64.b64encode(hmac.new(base64.b64decode(key), to_sign.encode(), hashlib.sha256).digest()).decode()
    return {"x-ms-date": date, "x-ms-content-sha256": content_hash,
            "Authorization": f"HMAC-SHA256 SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature={signature}",
            "Content-Type": "application/json"}


class AzureEmailNotifier:
    def __init__(self, client: httpx.Client, endpoint: str, key: str, sender: str, engine: Engine | None):
        self.client, self.endpoint, self.key, self.sender, self.engine = client, endpoint, key, sender, engine

    def _address(self, user_id: str) -> str | None:
        if self.engine is None:
            return None
        with self.engine.connect() as conn:
            return conn.execute(text("SELECT email FROM app.users WHERE user_id = :u AND active IS NOT FALSE"),
                                {"u": user_id}).scalar()

    def send(self, message: NotificationMessage) -> None:
        address = self._address(message.user_id)
        if not address:
            log.info("email skipped: user %s has no email address", message.user_id)
            return
        subject = "FieldServe: " + message.kind.replace("_", " ").replace(".", " ")
        body = json_bytes({"senderAddress": self.sender, "recipients": {"to": [{"address": address}]},
                           "content": {"subject": subject, "plainText": message.text}})
        url = f"{self.endpoint}/emails:send?api-version={API_VERSION}"
        try:
            resp = self.client.post(url, content=body, headers=sign("POST", url, body, self.key))
            resp.raise_for_status()
        except httpx.HTTPError:
            log.warning("email to user %s could not be sent", message.user_id, exc_info=True)


def json_bytes(value: dict) -> bytes:
    import json

    return json.dumps(value, separators=(",", ":")).encode()


def create() -> AzureEmailNotifier:
    from app.core.deps import get_engine

    connection, sender = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING"), os.environ.get("AZURE_EMAIL_SENDER")
    if not connection or not sender:
        raise RuntimeError("Set AZURE_COMMUNICATION_CONNECTION_STRING and AZURE_EMAIL_SENDER.")
    endpoint, key = parse_connection_string(connection)
    timeout = float(os.environ.get("AZURE_EMAIL_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT_SECONDS)
    return AzureEmailNotifier(httpx.Client(timeout=timeout), endpoint, key, sender, get_engine())
