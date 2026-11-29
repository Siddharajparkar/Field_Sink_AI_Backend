"""One-time-code service (login and customer sign-off).

Rules from the plan: a new random code every time (secure random source), only a hash is
stored, length, expiry and attempts come from config. There is no fixed code anywhere.
Tests read the code from the Fake delivery adapter, never from here.
"""
import hashlib
import hmac
import secrets
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from app.core.config_service import ConfigService
from app.core.otp.store import Challenge, OtpStore
from app.providers.otp_delivery.interface import OtpDeliveryPort

_process_secret = secrets.token_hex(32)


class OtpResult(StrEnum):
    OK = "ok"
    WRONG = "wrong"
    EXPIRED = "expired"
    LOCKED = "locked"
    ALREADY_USED = "already_used"
    NOT_FOUND = "not_found"


class RateLimitedError(RuntimeError):
    pass


def secret_for(configured: str | None) -> str:
    """The configured secret, or a random one per process (dev and tests only)."""
    return configured or _process_secret


class OtpService:
    def __init__(self, store: OtpStore, delivery: OtpDeliveryPort, config: ConfigService, secret: str,
                 now: Callable[[], datetime] = lambda: datetime.now(UTC)):
        self.store = store
        self.delivery = delivery
        self.config = config
        self._secret = secret.encode("utf-8")
        self._now = now

    def _hash(self, challenge_id: str, code: str) -> str:
        return hmac.new(self._secret, f"{challenge_id}:{code}".encode(), hashlib.sha256).hexdigest()

    def issue(self, identifier: str, purpose: str, *, user_id: str | None = None, wo_id: str | None = None) -> str:
        """Create a fresh code, send it, return the challenge id (never the code)."""
        length = self.config.require("otp.length")
        expiry = self.config.require("otp.expiry_seconds")
        now = self._now()
        limit = self.config.get("otp.rate_limit_per_hour")
        if limit is not None and self.store.count_since(identifier, now - timedelta(hours=1)) >= limit:
            raise RateLimitedError(identifier)
        self.store.supersede(identifier, purpose, wo_id, now)  # an older code stops working
        code = "".join(secrets.choice("0123456789") for _ in range(length))
        challenge_id = uuid.uuid4().hex
        self.store.add(Challenge(
            challenge_id=challenge_id, identifier=identifier, purpose=purpose,
            code_hash=self._hash(challenge_id, code), expires_at=now + timedelta(seconds=expiry),
            created_at=now, user_id=user_id, wo_id=wo_id))
        self.delivery.send(identifier, code, purpose)
        return challenge_id

    def verify(self, challenge_id: str, code: str) -> OtpResult:
        challenge = self.store.get(challenge_id)
        return self._check(challenge, code)

    def verify_latest(self, identifier: str, purpose: str, code: str, wo_id: str | None = None) -> OtpResult:
        return self._check(self.store.latest(identifier, purpose, wo_id), code)

    def _check(self, challenge: Challenge | None, code: str) -> OtpResult:
        if challenge is None:
            return OtpResult.NOT_FOUND
        now = self._now()
        if challenge.consumed_at is not None:
            return OtpResult.ALREADY_USED
        if now >= challenge.expires_at:
            return OtpResult.EXPIRED
        if challenge.attempts >= self.config.require("otp.max_attempts"):
            return OtpResult.LOCKED
        self.store.increment_attempts(challenge.challenge_id)
        expected = challenge.code_hash
        if hmac.compare_digest(expected, self._hash(challenge.challenge_id, code)):
            self.store.consume(challenge.challenge_id, now)
            return OtpResult.OK
        return OtpResult.WRONG
