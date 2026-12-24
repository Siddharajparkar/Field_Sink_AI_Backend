"""Auth module logic. In Phase 0 users and roles come from the fixtures; the tables take over later.

Roles are DATA: rows of app.roles and app.role_permissions (without a database, the test fixtures). A new role is a
new row, not new code.
With DATABASE_URL users, certifications and refresh tokens live in PostgreSQL (pg_store.py); without it, in memory.
"""
import threading
import uuid
from datetime import UTC, date, datetime, timedelta

from fastapi import HTTPException, Response

from app.core.contract import operations
from app.core.deps import get_config_service, get_engine
from app.core.fixtures import load
from app.core.passwords import verify_password
from app.core.security import (
    REFRESH_COOKIE,
    Claims,
    make_token,
    read_token,
    set_refresh_cookie,
    token_id_of,
)
from app.core.settings import Settings
from app.modules.auth import pg_store


def known_roles() -> dict[str, dict]:
    if engine := get_engine():
        return pg_store.roles(engine)
    return {r["role"]: r for r in load("roles")}


def permissions_for(role: str) -> list[str]:
    return known_roles().get(role, {}).get("permissions", [])


_lock = threading.Lock()
_users: dict[str, dict] = {}
_certs: dict[str, dict] = {}
_tokens: dict[str, datetime | None] = {}  # memory mode: token id -> None while unused, else when it was spent
_failures: dict[str, list[datetime]] = {}  # failed logins per email, per process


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
        _tokens.clear()
        _failures.clear()


def all_users() -> list[dict]:
    if engine := get_engine():
        return pg_store.all_users(engine)
    _seeded()
    return list(_users.values())


def get_user(user_id: str) -> dict | None:
    if engine := get_engine():
        return pg_store.get_user(engine, user_id)
    _seeded()
    return _users.get(user_id)


def users_with_role(role: str) -> list[dict]:
    return [u for u in all_users() if u["role"] == role and u.get("active", True)]


def save_user(data: dict, user_id: str | None = None) -> dict:
    if engine := get_engine():
        return pg_store.save_user(engine, data, user_id)
    _seeded()
    user = {**(_users.get(user_id) or {}), **data, "user_id": user_id or f"u-{uuid.uuid4().hex[:8]}"}
    _users[user["user_id"]] = user
    return user


def all_certifications() -> list[dict]:
    if engine := get_engine():
        return pg_store.all_certifications(engine)
    _seeded()
    return list(_certs.values())


def get_certification(cert_id: str) -> dict | None:
    if get_engine():
        return next((c for c in all_certifications() if c["cert_id"] == cert_id), None)
    _seeded()
    return _certs.get(cert_id)


def save_certification(data: dict, cert_id: str | None = None) -> dict:
    if engine := get_engine():
        return pg_store.save_certification(engine, data, get_certification(cert_id) if cert_id else None)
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


def authenticate(identifier: str, password: str | None, role: str | None = None, profile: str = "dev") -> dict | None:
    """Who is this? Everyone signs in with their email OR phone number and their password. A second step (passkey)
    follows when auth.passkey_mode asks for it.

    Returns the user or None. Every refusal looks the same to the caller, so nobody can probe which contacts exist.
    Users come from app.users. Without a database they come from the fixtures, and only outside production.
    """
    if engine := get_engine():
        user = pg_store.user_by_identifier(engine, identifier)
    elif profile == "production":
        return None  # the fixture users must never log in on a real system
    else:
        user = next((u for u in load("users") if _same_email(u.get("email"), identifier)
                     or _same_phone(u.get("phone"), identifier)), None)
    ok = verify_password(password or "", (user or {}).get("password_hash"))
    if user is None or not ok or (role is not None and role != user["role"]):
        return None
    return user


# ---------------- lockout ----------------
def _lockout_rule() -> tuple[int, timedelta] | None:
    """(attempts, window), or None while the admin has not set the lockout time (no default, registry.yaml)."""
    config = get_config_service()
    minutes = config.get("auth.lockout_minutes")
    return (config.require("auth.lockout_attempts"), timedelta(minutes=minutes)) if minutes else None


def is_locked(email: str) -> bool:
    rule = _lockout_rule()
    if rule is None:
        return False
    attempts, window = rule
    key = email.strip().lower()
    with _lock:
        recent = [t for t in _failures.get(key, []) if datetime.now(UTC) - t < window]
        _failures[key] = recent
    return len(recent) >= attempts


def record_login(email: str, ok: bool) -> None:
    key = email.strip().lower()
    with _lock:
        if ok:
            _failures.pop(key, None)
        else:
            _failures.setdefault(key, []).append(datetime.now(UTC))


# ---------------- refresh tokens ----------------
def use_refresh(token: str, settings: Settings) -> dict:
    """Spend a refresh token and return its user. Each token works once; a disabled user is refused."""
    claims = read_token(settings, token, "refresh")
    token_id = token_id_of(settings, token)
    grace = timedelta(seconds=get_config_service().require("auth.refresh_reuse_grace_seconds"))
    if engine := get_engine():
        state = pg_store.PgTokenStore(engine).use(token_id or "", claims.sub, token, grace)
        # never stored: only a dev-login user (no row in app.users) may pass, and never in production
        synthetic = state is None and settings.app_profile != "production" and get_user(claims.sub) is None
        ok = state is True or synthetic
    else:
        with _lock:
            known = (token_id or "") in _tokens
            spent = _tokens.get(token_id or "")
            ok = known and (spent is None or datetime.now(UTC) - spent <= grace)
            if ok and spent is None:
                _tokens[token_id] = datetime.now(UTC)
    user = user_from_claims(claims) if ok else None
    if user is None or user.get("active") is False:
        raise HTTPException(401, "Invalid or expired token")
    return user


def revoke_refresh(token: str, settings: Settings) -> None:
    if not (token_id := token_id_of(settings, token)):
        return
    if engine := get_engine():
        pg_store.PgTokenStore(engine).revoke(token_id)
    else:
        with _lock:
            _tokens[token_id] = datetime.min.replace(tzinfo=UTC)  # long ago: no grace for a signed-out token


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


def session_view(user: dict) -> dict:
    """The signed-in person, for the screens: the role's stored permissions plus every operation the API contract
    allows that role. The screens ask by operation name, and the routes are guarded by the same contract."""
    view = me_view(user)
    allowed = [name for name, operation in operations().items() if user["role"] in operation["roles"]]
    view["permissions"] = sorted(set(view["permissions"]) | set(allowed))
    return view


def token_response(user: dict, settings: Settings, response: Response, cookie: str = REFRESH_COOKIE) -> dict:
    """Access token in the body, refresh token only in an httpOnly cookie."""
    config = get_config_service()
    access_minutes = config.require("auth.access_token_minutes")
    refresh_days = config.require("auth.refresh_token_days")
    claims = Claims(sub=user["user_id"], role=user["role"], name=user["name"],
                    customer_id=user.get("customer_id"), engineer_id=user.get("engineer_id"))
    access = make_token(settings, claims, "access", timedelta(minutes=access_minutes))
    token_id, lifetime = uuid.uuid4().hex, timedelta(days=refresh_days)
    refresh = make_token(settings, claims, "refresh", lifetime, token_id)
    if engine := get_engine():
        pg_store.PgTokenStore(engine).add(token_id, claims.sub, refresh, datetime.now(UTC) + lifetime)
    else:
        with _lock:
            _tokens[token_id] = None
    set_refresh_cookie(response, settings, refresh, refresh_days * 86400, cookie)
    return {"access_token": access, "token_type": "bearer", "expires_in": access_minutes * 60, "role": user["role"]}
