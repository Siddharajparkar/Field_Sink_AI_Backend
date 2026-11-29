"""Where one-time-code challenges are kept. Only the HASH of a code is ever stored."""
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Protocol

from sqlalchemy import Engine, text


@dataclass(frozen=True)
class Challenge:
    challenge_id: str
    identifier: str  # phone number or email
    purpose: str  # login or signoff
    code_hash: str
    expires_at: datetime
    created_at: datetime
    attempts: int = 0
    consumed_at: datetime | None = None
    user_id: str | None = None
    wo_id: str | None = None


class OtpStore(Protocol):
    def add(self, challenge: Challenge) -> None: ...

    def get(self, challenge_id: str) -> Challenge | None: ...

    def latest(self, identifier: str, purpose: str, wo_id: str | None = None) -> Challenge | None: ...

    def increment_attempts(self, challenge_id: str) -> None: ...

    def consume(self, challenge_id: str, at: datetime) -> None: ...

    def supersede(self, identifier: str, purpose: str, wo_id: str | None, at: datetime) -> None: ...

    def count_since(self, identifier: str, since: datetime) -> int: ...


class MemoryOtpStore:
    def __init__(self):
        self.items: dict[str, Challenge] = {}

    def add(self, challenge):
        self.items[challenge.challenge_id] = challenge

    def get(self, challenge_id):
        return self.items.get(challenge_id)

    def latest(self, identifier, purpose, wo_id=None):
        found = [c for c in self.items.values()
                 if c.identifier == identifier and c.purpose == purpose and c.wo_id == wo_id]
        return max(found, key=lambda c: c.created_at, default=None)

    def increment_attempts(self, challenge_id):
        c = self.items[challenge_id]
        self.items[challenge_id] = replace(c, attempts=c.attempts + 1)

    def consume(self, challenge_id, at):
        self.items[challenge_id] = replace(self.items[challenge_id], consumed_at=at)

    def supersede(self, identifier, purpose, wo_id, at):
        for cid, c in list(self.items.items()):
            if (c.identifier, c.purpose, c.wo_id) == (identifier, purpose, wo_id) and c.consumed_at is None:
                self.items[cid] = replace(c, consumed_at=at)

    def count_since(self, identifier, since):
        return sum(1 for c in self.items.values() if c.identifier == identifier and c.created_at >= since)


_COLS = "challenge_id, identifier, purpose, code_hash, expires_at, created_at, attempts, consumed_at, user_id, wo_id"


class PgOtpStore:
    """app.otp_challenges"""

    def __init__(self, engine: Engine):
        self.engine = engine

    def add(self, c):
        with self.engine.begin() as conn:
            conn.execute(text(f"INSERT INTO app.otp_challenges ({_COLS}) VALUES "
                              "(:challenge_id, :identifier, :purpose, :code_hash, :expires_at, :created_at, "
                              ":attempts, :consumed_at, :user_id, :wo_id)"), c.__dict__)

    def _one(self, sql, **params):
        with self.engine.connect() as conn:
            row = conn.execute(text(sql), params).first()
        return Challenge(**row._mapping) if row else None

    def get(self, challenge_id):
        return self._one(f"SELECT {_COLS} FROM app.otp_challenges WHERE challenge_id = :id", id=challenge_id)

    def latest(self, identifier, purpose, wo_id=None):
        return self._one(
            f"SELECT {_COLS} FROM app.otp_challenges WHERE identifier = :i AND purpose = :p "
            "AND wo_id IS NOT DISTINCT FROM :w ORDER BY created_at DESC LIMIT 1", i=identifier, p=purpose, w=wo_id)

    def increment_attempts(self, challenge_id):
        with self.engine.begin() as conn:
            conn.execute(text("UPDATE app.otp_challenges SET attempts = attempts + 1 WHERE challenge_id = :id"),
                         {"id": challenge_id})

    def consume(self, challenge_id, at):
        with self.engine.begin() as conn:
            conn.execute(text("UPDATE app.otp_challenges SET consumed_at = :at WHERE challenge_id = :id"),
                         {"id": challenge_id, "at": at})

    def supersede(self, identifier, purpose, wo_id, at):
        with self.engine.begin() as conn:
            conn.execute(text("UPDATE app.otp_challenges SET consumed_at = :at WHERE identifier = :i "
                              "AND purpose = :p AND wo_id IS NOT DISTINCT FROM :w AND consumed_at IS NULL"),
                         {"at": at, "i": identifier, "p": purpose, "w": wo_id})

    def count_since(self, identifier, since):
        with self.engine.connect() as conn:
            return conn.execute(text("SELECT count(*) FROM app.otp_challenges WHERE identifier = :i "
                                     "AND created_at >= :s"), {"i": identifier, "s": since}).scalar_one()
