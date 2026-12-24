"""Tokens, cookies and role checks.

Access token: short-lived bearer token. Refresh token: httpOnly cookie, never in the body.
Roles are data (they come from the role store); this file only checks the role named in a token.
"""
import re
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.settings import Settings, get_settings

REFRESH_COOKIE = "refresh_token"
_TAB_ID = re.compile(r"^[A-Za-z0-9]{8,64}$")
_process_secret = secrets.token_hex(32)
_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Claims:
    sub: str
    role: str
    name: str
    customer_id: str | None = None
    engineer_id: str | None = None


def signing_secret(settings: Settings) -> str:
    """The configured secret, or a random one per process (dev and tests only)."""
    return settings.jwt_secret or _process_secret


def make_token(settings: Settings, claims: Claims, kind: str, lifetime: timedelta, token_id: str | None = None) -> str:
    payload = {"sub": claims.sub, "role": claims.role, "name": claims.name, "typ": kind,
               "exp": datetime.now(UTC) + lifetime}
    if token_id is not None:
        payload["jti"] = token_id
    if claims.customer_id is not None:
        payload["customer_id"] = claims.customer_id
    if claims.engineer_id is not None:
        payload["engineer_id"] = claims.engineer_id
    return jwt.encode(payload, signing_secret(settings), algorithm="HS256")


def read_token(settings: Settings, token: str, kind: str) -> Claims:
    try:
        data = jwt.decode(token, signing_secret(settings), algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Invalid or expired token") from exc
    if data.get("typ") != kind:
        raise HTTPException(401, "Wrong token type")
    return Claims(sub=data["sub"], role=data["role"], name=data["name"],
                  customer_id=data.get("customer_id"), engineer_id=data.get("engineer_id"))


def token_id_of(settings: Settings, token: str) -> str | None:
    """The id of a validly signed token, or None."""
    try:
        return jwt.decode(token, signing_secret(settings), algorithms=["HS256"]).get("jti")
    except jwt.PyJWTError:
        return None


def refresh_cookie_name(tab: str | None, per_tab: bool) -> str:
    """The refresh cookie's name. With one session per tab (auth.session_per_tab) each browser tab sends its own random
    id in X-Session-Tab and gets its own cookie, so a customer, an engineer and a lead can be signed in side by side.
    No header: the single shared cookie. A header that is not 8 to 64 letters or digits is refused."""
    if not per_tab or tab is None:
        return REFRESH_COOKIE
    if not _TAB_ID.fullmatch(tab):
        raise HTTPException(400, "X-Session-Tab must be 8 to 64 letters or digits")
    return f"{REFRESH_COOKIE}_{tab}"


def set_refresh_cookie(response: Response, settings: Settings, token: str, max_age_seconds: int,
                       name: str = REFRESH_COOKIE) -> None:
    # A tab's cookie is a session cookie: it goes when the browser closes, so closed tabs leave nothing behind.
    # The token inside it still expires by its own date.
    response.set_cookie(name, token, max_age=max_age_seconds if name == REFRESH_COOKIE else None, httponly=True,
                        secure=settings.app_profile == "production", samesite="lax", path="/api/v1/auth")


def clear_refresh_cookie(response: Response, name: str = REFRESH_COOKIE) -> None:
    response.delete_cookie(name, path="/api/v1/auth")


def require_roles(*roles: str):
    """Dependency: a valid access token whose role is one of `roles`. No roles means public."""

    def check(creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
              settings: Settings = Depends(get_settings)) -> Claims | None:
        if not roles:
            return None
        if creds is None:
            raise HTTPException(401, "Missing bearer token")
        claims = read_token(settings, creds.credentials, "access")
        if claims.role not in roles:
            raise HTTPException(403, "This role may not call this endpoint")
        return claims

    return check
