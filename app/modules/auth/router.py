"""Auth routes: login (email or phone, and password), refresh, logout, /me, dev-login."""
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pydantic import BaseModel

from app.core.contract import contract_roles
from app.core.deps import get_config_service
from app.core.security import Claims, clear_refresh_cookie, refresh_cookie_name
from app.core.settings import Settings, request_settings
from app.modules.auth import passkeys, service
from app.modules.auth.admin_router import router as admin_router

LOGOUT_ROLES = contract_roles("logout")
ME_ROLES = contract_roles("getMe")
router = APIRouter(tags=["auth"])
dev_router = APIRouter(tags=["auth"])  # mounted only when the profile is not production


def session_cookie(x_session_tab: str | None = Header(None)) -> str:
    """Name of this tab's refresh cookie (see core.security.refresh_cookie_name)."""
    return refresh_cookie_name(x_session_tab, bool(get_config_service().get("auth.session_per_tab")))


class LoginRequest(BaseModel):
    identifier: str | None = None  # the email OR the phone number
    email: str | None = None  # the old name of the same field
    password: str | None = None
    role: str | None = None

    def who(self) -> str:
        return (self.identifier or self.email or "").strip()


class DevLoginRequest(BaseModel):
    role: str


@router.post("/auth/login", operation_id="login")
def login(body: LoginRequest, response: Response, settings: Settings = Depends(request_settings),
          cookie: str = Depends(session_cookie)):
    """Everyone: email or phone number, and password; then the passkey step when auth.passkey_mode asks for it.

    The optional role is the entry the person used (one login entry per role, no role cards): a customer
    cannot use the lead entry. Every refusal gives the same 401, so nobody can probe which contacts exist.
    """
    who = body.who()
    if not who:
        raise HTTPException(422, "Give your email or phone number")
    if service.is_locked(who):
        raise HTTPException(429, "Too many failed attempts. Try again later.")
    user = service.authenticate(who, body.password, body.role, settings.app_profile)
    service.record_login(who, user is not None)
    if user is None:
        raise HTTPException(401, "These details do not match a registered account for this entry")
    if step := passkeys.second_step(user, settings):  # the password is right; a passkey is still to be confirmed
        return step
    return service.token_response(user, settings, response, cookie)


class PasskeyOptionsRequest(BaseModel):
    mfa_token: str


class PasskeyVerifyRequest(BaseModel):
    step_token: str
    credential: dict


@router.post("/auth/passkey/options", operation_id="passkeyOptions")
def passkey_options(body: PasskeyOptionsRequest, request: Request, settings: Settings = Depends(request_settings)):
    """What the browser's authenticator must sign (or register), after a good password."""
    return passkeys.begin(settings, body.mfa_token, request.headers.get("origin"))


@router.post("/auth/passkey/verify", operation_id="passkeyVerify")
def passkey_verify(body: PasskeyVerifyRequest, request: Request, response: Response,
                   settings: Settings = Depends(request_settings), cookie: str = Depends(session_cookie)):
    """The signed answer: the session starts here."""
    return passkeys.finish(settings, body.step_token, body.credential, response, cookie, request.headers.get("origin"))


@router.post("/auth/refresh", operation_id="refreshToken")
def refresh_token(request: Request, response: Response, settings: Settings = Depends(request_settings),
                  cookie: str = Depends(session_cookie)):
    refresh = request.cookies.get(cookie)
    if not refresh:
        raise HTTPException(401, "Missing refresh cookie")
    return service.token_response(service.use_refresh(refresh, settings), settings, response, cookie)


@router.post("/auth/logout", operation_id="logout", status_code=204)
def logout(request: Request, response: Response, settings: Settings = Depends(request_settings),
           cookie: str = Depends(session_cookie), _: Claims = Depends(LOGOUT_ROLES)):
    if refresh := request.cookies.get(cookie):
        service.revoke_refresh(refresh, settings)
    clear_refresh_cookie(response, cookie)
    response.status_code = 204


@router.get("/me", operation_id="getMe")
def get_me(claims: Claims = Depends(ME_ROLES)):
    return service.session_view(service.user_from_claims(claims))


@dev_router.post("/auth/dev-login", operation_id="devLogin")
def dev_login(body: DevLoginRequest, response: Response, settings: Settings = Depends(request_settings),
              cookie: str = Depends(session_cookie)):
    """DEV AND TEST ONLY. A token for any role that exists in the role data."""
    if body.role not in service.known_roles():
        raise HTTPException(422, f"Unknown role: {body.role}")
    user = service.user_by_role(body.role) or {"user_id": f"u-{body.role}", "role": body.role, "name": f"Dev {body.role}"}
    return service.token_response(user, settings, response, cookie)


router.include_router(admin_router)
