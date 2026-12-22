"""Auth routes: login (customer: phone and email; staff: email and password), refresh, logout, /me, dev-login."""
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel

from app.core.contract import contract_roles
from app.core.security import REFRESH_COOKIE, Claims, clear_refresh_cookie
from app.core.settings import Settings, request_settings
from app.modules.auth import passkeys, service
from app.modules.auth.admin_router import router as admin_router

LOGOUT_ROLES = contract_roles("logout")
ME_ROLES = contract_roles("getMe")
router = APIRouter(tags=["auth"])
dev_router = APIRouter(tags=["auth"])  # mounted only when the profile is not production


class LoginRequest(BaseModel):
    email: str
    phone: str | None = None
    password: str | None = None
    role: str | None = None


class DevLoginRequest(BaseModel):
    role: str


@router.post("/auth/login", operation_id="login")
def login(body: LoginRequest, response: Response, settings: Settings = Depends(request_settings)):
    """Customer: the registered phone AND email. Staff: email and password. No code (decision D-023).

    The optional role is the entry the person used (one login entry per role, no role cards): a customer
    cannot use the lead entry. Every refusal gives the same 401, so nobody can probe which contacts exist.
    """
    if service.is_locked(body.email):
        raise HTTPException(429, "Too many failed attempts. Try again later.")
    user = service.authenticate(body.email, body.phone, body.password, body.role, settings.app_profile)
    service.record_login(body.email, user is not None)
    if user is None:
        raise HTTPException(401, "These details do not match a registered account for this entry")
    if step := passkeys.second_step(user, settings):  # the password is right; a passkey is still to be confirmed
        return step
    return service.token_response(user, settings, response)


class PasskeyOptionsRequest(BaseModel):
    mfa_token: str


class PasskeyVerifyRequest(BaseModel):
    step_token: str
    credential: dict


@router.post("/auth/passkey/options", operation_id="passkeyOptions")
def passkey_options(body: PasskeyOptionsRequest, settings: Settings = Depends(request_settings)):
    """What the browser's authenticator must sign (or register), after a good password."""
    return passkeys.begin(settings, body.mfa_token)


@router.post("/auth/passkey/verify", operation_id="passkeyVerify")
def passkey_verify(body: PasskeyVerifyRequest, response: Response, settings: Settings = Depends(request_settings)):
    """The signed answer: the session starts here."""
    return passkeys.finish(settings, body.step_token, body.credential, response)


@router.post("/auth/refresh", operation_id="refreshToken")
def refresh_token(response: Response, refresh: str | None = Cookie(None, alias=REFRESH_COOKIE),
                  settings: Settings = Depends(request_settings)):
    if not refresh:
        raise HTTPException(401, "Missing refresh cookie")
    return service.token_response(service.use_refresh(refresh, settings), settings, response)


@router.post("/auth/logout", operation_id="logout", status_code=204)
def logout(response: Response, refresh: str | None = Cookie(None, alias=REFRESH_COOKIE),
           settings: Settings = Depends(request_settings), _: Claims = Depends(LOGOUT_ROLES)):
    if refresh:
        service.revoke_refresh(refresh, settings)
    clear_refresh_cookie(response)
    response.status_code = 204


@router.get("/me", operation_id="getMe")
def get_me(claims: Claims = Depends(ME_ROLES)):
    return service.session_view(service.user_from_claims(claims))


@dev_router.post("/auth/dev-login", operation_id="devLogin")
def dev_login(body: DevLoginRequest, response: Response, settings: Settings = Depends(request_settings)):
    """DEV AND TEST ONLY. A token for any role that exists in the role data."""
    if body.role not in service.known_roles():
        raise HTTPException(422, f"Unknown role: {body.role}")
    user = service.user_by_role(body.role) or {"user_id": f"u-{body.role}", "role": body.role, "name": f"Dev {body.role}"}
    return service.token_response(user, settings, response)


router.include_router(admin_router)
