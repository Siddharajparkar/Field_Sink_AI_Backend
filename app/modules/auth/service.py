"""Auth module logic. In Phase 0 users and roles come from the fixtures; the tables take over later.

Roles are DATA (fixtures/roles.json now, app.roles later). A new role is a new row, not new code.
"""
from datetime import timedelta

from fastapi import Response

from app.core.deps import get_config_service
from app.core.fixtures import load
from app.core.security import Claims, make_token, set_refresh_cookie
from app.core.settings import Settings


def known_roles() -> dict[str, dict]:
    return {r["role"]: r for r in load("roles")}


def permissions_for(role: str) -> list[str]:
    return known_roles().get(role, {}).get("permissions", [])


def find_user(identifier: str) -> dict | None:
    """Look up by phone number or email."""
    for user in load("users"):
        if identifier in (user.get("phone"), user.get("email")):
            return user
    return None


def user_by_role(role: str) -> dict | None:
    return next((u for u in load("users") if u["role"] == role), None)


def user_from_claims(claims: Claims) -> dict:
    """The fixture user if there is one; otherwise what the token says (a role added as data)."""
    found = next((u for u in load("users") if u["user_id"] == claims.sub), None)
    return found or {"user_id": claims.sub, "role": claims.role, "name": claims.name}


def me_view(user: dict) -> dict:
    return {**user, "permissions": permissions_for(user["role"])}


def token_response(user: dict, settings: Settings, response: Response) -> dict:
    """Access token in the body, refresh token only in an httpOnly cookie."""
    config = get_config_service()
    access_minutes = config.require("auth.access_token_minutes")
    refresh_days = config.require("auth.refresh_token_days")
    claims = Claims(sub=user["user_id"], role=user["role"], name=user["name"])
    access = make_token(settings, claims, "access", timedelta(minutes=access_minutes))
    refresh = make_token(settings, claims, "refresh", timedelta(days=refresh_days))
    set_refresh_cookie(response, settings, refresh, refresh_days * 86400)
    return {"access_token": access, "token_type": "bearer", "expires_in": access_minutes * 60, "role": user["role"]}
