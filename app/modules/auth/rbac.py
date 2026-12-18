"""Permission checks. A route asks for a permission; the role data (fixtures/roles.json) says who holds it."""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import Claims, read_token
from app.core.settings import Settings, get_settings
from app.modules.auth.service import permissions_for

_bearer = HTTPBearer(auto_error=False)


def current_claims(creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
                   settings: Settings = Depends(get_settings)) -> Claims:
    if creds is None:
        raise HTTPException(401, "Missing bearer token")
    return read_token(settings, creds.credentials, "access")


def has_permission(role: str, permission: str) -> bool:
    return permission in permissions_for(role)


def require_permission(permission: str):
    """Dependency: a valid access token whose role holds `permission`. Otherwise 401 or 403."""

    def check(claims: Claims = Depends(current_claims)) -> Claims:
        if not has_permission(claims.role, permission):
            raise HTTPException(403, f"This role lacks the permission: {permission}")
        return claims

    return check
