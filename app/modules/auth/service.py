"""Auth module logic. In Phase 0 users and roles come from the fixtures; the tables take over later.

Roles are DATA (fixtures/roles.json now, app.roles later). A new role is a new row, not new code.
"""
import threading
import uuid
from datetime import date, timedelta

from fastapi import Response

from app.core.deps import get_config_service
from app.core.fixtures import load
from app.core.passwords import verify_password
from app.core.security import Claims, make_token, set_refresh_cookie
from app.core.settings import Settings


def known_roles() -> dict[str, dict]:
    return {r["role"]: r for r in load("roles")}


def permissions_for(role: str) -> list[str]:
    return known_roles().get(role, {}).get("permissions", [])


_lock = threading.Lock()
_users: dict[str, dict] = {}
_certs: dict[str, dict] = {}


def _seeded() -> None:
    """Phase 0 store: users and certifications start from the fixtures and live in memory."""
    with _lock:
        if not _users:
            _users.update({u["user_id"]: u for u in load("users")})
            for e in load("engineers"):
                for m in e["skills"]:
                    cert_id = f"cert-{e['engineer_id']}-{m}"
                    _certs[cert_id] = {"cert_id": cert_id, "engineer_id": e["engineer_id"], "model_id": m,
                                       "expires_on": "2027-12-31"}


def reset_store() -> None:
    with _lock:
        _users.clear()
        _certs.clear()


def all_users() -> list[dict]:
    _seeded()
    return list(_users.values())


def get_user(user_id: str) -> dict | None:
    _seeded()
    return _users.get(user_id)


def users_with_role(role: str) -> list[dict]:
    return [u for u in all_users() if u["role"] == role and u.get("active", True)]


def save_user(data: dict, user_id: str | None = None) -> dict:
    _seeded()
    user = {**(_users.get(user_id) or {}), **data, "user_id": user_id or f"u-{uuid.uuid4().hex[:8]}"}
    _users[user["user_id"]] = user
    return user


def all_certifications() -> list[dict]:
    _seeded()
    return list(_certs.values())


def get_certification(cert_id: str) -> dict | None:
    _seeded()
    return _certs.get(cert_id)


def save_certification(data: dict, cert_id: str | None = None) -> dict:
    _seeded()
    cert = {**data, "cert_id": cert_id or f"cert-{uuid.uuid4().hex[:8]}"}
    _certs[cert["cert_id"]] = cert
    return cert


def certifications_for(engineer_id: str, on: date | None = None) -> list[dict]:
    """Certifications that are still valid on the given day (today by default)."""
    on = on or date.today()
    return [c for c in all_certifications()
            if c["engineer_id"] == engineer_id and date.fromisoformat(str(c["expires_on"])) >= on]


def is_certified(engineer_id: str, model_id: str, on: date | None = None) -> bool:
    return any(c["model_id"] == model_id for c in certifications_for(engineer_id, on))


def _same_email(a: str | None, b: str | None) -> bool:
    return bool(a) and bool(b) and a.strip().lower() == b.strip().lower()


def _same_phone(a: str | None, b: str | None) -> bool:
    digits = lambda v: "".join(ch for ch in (v or "") if ch.isalnum()).lower()
    return bool(digits(a)) and digits(a) == digits(b)


def authenticate(email: str, phone: str | None, password: str | None, role: str | None = None,
                 profile: str = "dev") -> dict | None:
    """Who is this? Customers: the registered phone AND email together. Staff: email and password. No code (D-023).

    Returns the user or None. Every refusal looks the same to the caller, so nobody can probe which contacts exist.
    Phase 0: users come from fixtures, and only outside production (the users table lookup is task 113).
    """
    if profile == "production":
        return None  # the fixture users must never log in on a real system
    user = next((u for u in load("users") if _same_email(u.get("email"), email)), None)
    is_customer = user is not None and user["role"] == "customer"
    if is_customer:
        ok = _same_phone(user.get("phone"), phone)
        verify_password(password or "", None)  # keep the time the same whatever the role
    else:
        ok = verify_password(password or "", (user or {}).get("password_hash"))
    if user is None or not ok or (role is not None and role != user["role"]):
        return None
    return user


def user_by_role(role: str) -> dict | None:
    return next((u for u in all_users() if u["role"] == role), None)


def user_from_claims(claims: Claims) -> dict:
    """The fixture user if there is one; otherwise what the token says (a role added as data)."""
    found = get_user(claims.sub)
    return found or {"user_id": claims.sub, "role": claims.role, "name": claims.name,
                     "customer_id": claims.customer_id, "engineer_id": claims.engineer_id}


def public_view(user: dict) -> dict:
    """A user as the API shows it: never the password hash."""
    return {k: v for k, v in user.items() if k != "password_hash"}


def me_view(user: dict) -> dict:
    return {**public_view(user), "permissions": permissions_for(user["role"])}


def token_response(user: dict, settings: Settings, response: Response) -> dict:
    """Access token in the body, refresh token only in an httpOnly cookie."""
    config = get_config_service()
    access_minutes = config.require("auth.access_token_minutes")
    refresh_days = config.require("auth.refresh_token_days")
    claims = Claims(sub=user["user_id"], role=user["role"], name=user["name"],
                    customer_id=user.get("customer_id"), engineer_id=user.get("engineer_id"))
    access = make_token(settings, claims, "access", timedelta(minutes=access_minutes))
    refresh = make_token(settings, claims, "refresh", timedelta(days=refresh_days))
    set_refresh_cookie(response, settings, refresh, refresh_days * 86400)
    return {"access_token": access, "token_type": "bearer", "expires_in": access_minutes * 60, "role": user["role"]}
