"""The ticket.created webhook (task 124, contract C9): check the HMAC signature, then queue a triage job.

This file holds the logic only. It is not mounted on a URL yet because the receiving path is not in the
contract; ask M1 for the path before adding the route (the route would call `accept`).
The secret comes from the environment variable TICKET_WEBHOOK_SECRET; its value is never written anywhere.
"""
import hashlib
import hmac
import json
import time
from collections.abc import Callable

SIGNATURE_HEADER = "X-FieldServe-Signature"
TIMESTAMP_HEADER = "X-FieldServe-Timestamp"
MAX_AGE_SECONDS = 300


class WebhookRejected(ValueError):
    """Bad signature, old timestamp or wrong payload. Never say which part of the secret was wrong."""


def sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def verify(secret: str, body: bytes, signature: str | None, timestamp: str | None,
           now: Callable[[], float] = time.time) -> None:
    if not secret:
        raise WebhookRejected("webhook is not configured")
    try:
        age = abs(now() - float(timestamp or ""))
    except ValueError as exc:
        raise WebhookRejected("bad timestamp") from exc
    if age > MAX_AGE_SECONDS:
        raise WebhookRejected("old timestamp")
    if not signature or not hmac.compare_digest(signature, sign(secret, body)):
        raise WebhookRejected("bad signature")


def accept(secret: str, body: bytes, signature: str | None, timestamp: str | None, enqueue: Callable[[str, dict], str],
           now: Callable[[], float] = time.time) -> str:
    """Verify, check the payload, queue `triage_ticket`. Returns the job id."""
    verify(secret, body, signature, timestamp, now)
    try:
        payload = json.loads(body)
    except ValueError as exc:
        raise WebhookRejected("body is not JSON") from exc
    if not isinstance(payload, dict) or payload.get("event") != "ticket.created" or not payload.get("ticket_id"):
        raise WebhookRejected("wrong payload")
    return enqueue("triage_ticket", {"ticket_id": str(payload["ticket_id"])})
