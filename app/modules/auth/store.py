"""M2-owned authentication persistence adapters.

Production uses app.users, app.refresh_tokens and app.login_attempts. Dev/test without
DATABASE_URL uses an in-memory store populated from the safe fixture set.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from threading import RLock
from typing import Any

from fastapi import HTTPException
from sqlalchemy import text

from app.core.deps import get_engine
from app.core.fixtures import load
from app.core.settings import get_settings


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class MemoryAuthStore:
    def __init__(self, users: list[dict[str, Any]] | None = None):
        self.users = [dict(row) for row in (users if users is not None else load("users"))]
        self.refresh_tokens: dict[str, dict[str, Any]] = {}
        self.login_attempts: dict[str, dict[str, Any]] = {}
        self._lock = RLock()

    def find_user_by_email(self, email: str) -> dict[str, Any] | None:
        row = next((u for u in self.users if (u.get("email") or "").casefold() == email.casefold()), None)
        return dict(row) if row else None

    def find_customer(self, email: str, phone: str) -> dict[str, Any] | None:
        row = next((u for u in self.users if u.get("role") == "customer"
                    and (u.get("email") or "").casefold() == email.casefold()
                    and u.get("phone") == phone and u.get("active", True)), None)
        return dict(row) if row else None

    def find_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        row = next((u for u in self.users if u.get("user_id") == user_id and u.get("active", True)), None)
        return dict(row) if row else None

    def user_by_role(self, role: str) -> dict[str, Any] | None:
        row = next((u for u in self.users if u.get("role") == role and u.get("active", True)), None)
        return dict(row) if row else None

    def is_locked(self, identifier_hash: str, now: datetime | None = None) -> bool:
        now = now or datetime.now(UTC)
        with self._lock:
            row = self.login_attempts.get(identifier_hash)
            if not row or not row.get("locked_at"):
                return False
            until = row.get("locked_until")
            if until is None or until > now:
                return True
            self.login_attempts.pop(identifier_hash, None)
            return False

    def record_failure(self, identifier_hash: str, threshold: int, lockout_minutes: int | None) -> bool:
        now = datetime.now(UTC)
        with self._lock:
            row = self.login_attempts.setdefault(identifier_hash, {"failed_attempts": 0, "locked_at": None,
                                                                      "locked_until": None})
            row["failed_attempts"] += 1
            if row["failed_attempts"] >= threshold and row["locked_at"] is None:
                row["locked_at"] = now
                row["locked_until"] = (now + timedelta(minutes=lockout_minutes) if lockout_minutes else None)
            return row["locked_at"] is not None and (row["locked_until"] is None or row["locked_until"] > now)

    def clear_failures(self, identifier_hash: str) -> None:
        with self._lock:
            self.login_attempts.pop(identifier_hash, None)

    def store_refresh_token(self, token_hash: str, user_id: str, expires_at: datetime) -> None:
        with self._lock:
            self.refresh_tokens[token_hash] = {"user_id": user_id, "expires_at": expires_at, "revoked": False}

    def rotate_refresh_token(self, old_hash: str, new_hash: str, user_id: str, expires_at: datetime) -> bool:
        now = datetime.now(UTC)
        with self._lock:
            old = self.refresh_tokens.get(old_hash)
            if not old or old["user_id"] != user_id or old["revoked"] or old["expires_at"] <= now:
                return False
            old["revoked"] = True
            self.refresh_tokens[new_hash] = {"user_id": user_id, "expires_at": expires_at, "revoked": False}
            return True

    def revoke_refresh_token(self, token_hash: str, user_id: str) -> None:
        with self._lock:
            row = self.refresh_tokens.get(token_hash)
            if row and row["user_id"] == user_id:
                row["revoked"] = True


class PgAuthStore:
    def __init__(self, engine):
        self.engine = engine

    def find_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(text("""SELECT u.user_id, u.role, u.name, u.email, u.phone, u.password_hash, u.active, u.contact_id,
                                             cc.customer_id
                                      FROM app.users u LEFT JOIN svc.customer_contacts cc ON cc.contact_id=u.contact_id
                                      WHERE lower(u.email)=lower(:email) AND u.active IS TRUE"""),
                               {"email": email}).mappings().first()
        return dict(row) if row else None

    def find_customer(self, email: str, phone: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(text("""SELECT u.user_id, u.role, u.name, u.email, u.phone, u.active, u.contact_id, cc.customer_id
                                      FROM app.users u LEFT JOIN svc.customer_contacts cc ON cc.contact_id=u.contact_id
                                      WHERE lower(u.email)=lower(:email) AND u.phone=:phone
                                      AND u.role='customer' AND u.active IS TRUE"""),
                               {"email": email, "phone": phone}).mappings().first()
        return dict(row) if row else None

    def find_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(text("""SELECT u.user_id, u.role, u.name, u.email, u.phone, u.active, u.contact_id, cc.customer_id
                                      FROM app.users u LEFT JOIN svc.customer_contacts cc ON cc.contact_id=u.contact_id
                                      WHERE u.user_id=:user_id AND u.active IS TRUE"""),
                               {"user_id": user_id}).mappings().first()
        return dict(row) if row else None

    def user_by_role(self, role: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(text("""SELECT u.user_id, u.role, u.name, u.email, u.phone, u.active, u.contact_id, cc.customer_id
                                      FROM app.users u LEFT JOIN svc.customer_contacts cc ON cc.contact_id=u.contact_id
                                      WHERE u.role=:role AND u.active IS TRUE
                                      ORDER BY u.user_id LIMIT 1"""), {"role": role}).mappings().first()
        return dict(row) if row else None

    def is_locked(self, identifier_hash: str, now: datetime | None = None) -> bool:
        with self.engine.begin() as conn:
            row = conn.execute(text("""SELECT locked_at, locked_until FROM app.login_attempts
                                      WHERE identifier_hash=:identifier_hash"""),
                               {"identifier_hash": identifier_hash}).mappings().first()
            if not row or row["locked_at"] is None:
                return False
            if row["locked_until"] is None or row["locked_until"] > (now or datetime.now(UTC)):
                return True
            conn.execute(text("DELETE FROM app.login_attempts WHERE identifier_hash=:identifier_hash"),
                         {"identifier_hash": identifier_hash})
            return False

    def record_failure(self, identifier_hash: str, threshold: int, lockout_minutes: int | None) -> bool:
        with self.engine.begin() as conn:
            row = conn.execute(text("""INSERT INTO app.login_attempts AS la
                (identifier_hash, failed_attempts, updated_at)
                VALUES (:identifier_hash, 1, now())
                ON CONFLICT (identifier_hash) DO UPDATE SET
                  failed_attempts=la.failed_attempts + 1,
                  locked_at=CASE WHEN la.failed_attempts + 1 >= :threshold
                    THEN COALESCE(la.locked_at, now()) ELSE la.locked_at END,
                  locked_until=CASE WHEN la.failed_attempts + 1 >= :threshold
                    AND CAST(:lockout_minutes AS integer) IS NOT NULL
                    THEN now() + make_interval(mins => CAST(:lockout_minutes AS integer))
                    ELSE la.locked_until END,
                  updated_at=now()
                RETURNING locked_at, locked_until"""),
                {"identifier_hash": identifier_hash, "threshold": threshold,
                 "lockout_minutes": lockout_minutes}).mappings().first()
        now = datetime.now(UTC)
        return bool(row and row["locked_at"] and (row["locked_until"] is None or row["locked_until"] > now))

    def clear_failures(self, identifier_hash: str) -> None:
        with self.engine.begin() as conn:
            conn.execute(text("DELETE FROM app.login_attempts WHERE identifier_hash=:identifier_hash"),
                         {"identifier_hash": identifier_hash})

    def store_refresh_token(self, token_hash: str, user_id: str, expires_at: datetime) -> None:
        from uuid import uuid4
        with self.engine.begin() as conn:
            conn.execute(text("""INSERT INTO app.refresh_tokens(token_id,user_id,token_hash,expires_at)
                                VALUES (:token_id,:user_id,:token_hash,:expires_at)"""),
                         {"token_id": str(uuid4()), "user_id": user_id, "token_hash": token_hash,
                          "expires_at": expires_at})

    def rotate_refresh_token(self, old_hash: str, new_hash: str, user_id: str, expires_at: datetime) -> bool:
        from uuid import uuid4
        with self.engine.begin() as conn:
            old = conn.execute(text("""UPDATE app.refresh_tokens SET revoked_at=now()
                WHERE token_hash=:old_hash AND user_id=:user_id AND revoked_at IS NULL
                  AND expires_at > now() RETURNING token_id"""),
                {"old_hash": old_hash, "user_id": user_id}).first()
            if old is None:
                return False
            conn.execute(text("""INSERT INTO app.refresh_tokens(token_id,user_id,token_hash,expires_at)
                                VALUES (:token_id,:user_id,:token_hash,:expires_at)"""),
                         {"token_id": str(uuid4()), "user_id": user_id, "token_hash": new_hash,
                          "expires_at": expires_at})
            return True

    def revoke_refresh_token(self, token_hash: str, user_id: str) -> None:
        with self.engine.begin() as conn:
            conn.execute(text("""UPDATE app.refresh_tokens SET revoked_at=now()
                WHERE token_hash=:token_hash AND user_id=:user_id AND revoked_at IS NULL"""),
                {"token_hash": token_hash, "user_id": user_id})


_memory_store = MemoryAuthStore()


def get_auth_store():
    engine = get_engine()
    if engine is not None:
        return PgAuthStore(engine)
    if get_settings().app_profile == "production":
        raise HTTPException(503, "Authentication database is not configured")
    return _memory_store


def reset_memory_auth_store() -> None:
    global _memory_store
    _memory_store = MemoryAuthStore()
