"""Auth routes: login (phone or email), one-time codes, refresh, logout, /me, dev-login."""
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel

from app.core.contract import contract_roles
from app.core.deps import get_config_service, get_otp_service
from app.core.otp import OtpResult
from app.core.security import REFRESH_COOKIE, Claims, clear_refresh_cookie, read_token
from app.core.settings import Settings, get_settings
from app.modules.auth import service
from app.modules.auth.admin_router import router as admin_router

LOGOUT_ROLES = contract_roles("logout")
ME_ROLES = contract_roles("getMe")
router = APIRouter(tags=["auth"])
dev_router = APIRouter(tags=["auth"])  # mounted only when the profile is not production


class LoginRequest(BaseModel):
    identifier: str
    password: str


class OtpRequest(BaseModel):
    identifier: str
    purpose: str


class OtpVerify(BaseModel):
    identifier: str
    code: str
    purpose: str


class DevLoginRequest(BaseModel):
    role: str


@router.post("/auth/login", operation_id="login", dependencies=[Depends(contract_roles("login"))])
def login(body: LoginRequest):
    # Password login is not built in Phase 0 (no password store yet). Phone/email codes work.
    raise HTTPException(401, "Invalid credentials")


@router.post("/auth/refresh", operation_id="refreshToken")
def refresh_token(response: Response, refresh: str | None = Cookie(None, alias=REFRESH_COOKIE),
                  settings: Settings = Depends(get_settings)):
    if not refresh:
        raise HTTPException(401, "Missing refresh cookie")
    claims = read_token(settings, refresh, "refresh")
    return service.token_response(service.user_from_claims(claims), settings, response)


@router.post("/auth/logout", operation_id="logout", status_code=204)
def logout(response: Response, _: Claims = Depends(LOGOUT_ROLES)):
    clear_refresh_cookie(response)
    response.status_code = 204


@router.get("/me", operation_id="getMe")
def get_me(claims: Claims = Depends(ME_ROLES)):
    return service.me_view(service.user_from_claims(claims))


@router.post("/auth/otp/request", operation_id="requestOtp", status_code=202)
def request_otp(body: OtpRequest):
    otp = get_otp_service()
    user = service.find_user(body.identifier)
    # The same reply whether or not the identifier is known (no account probing).
    if user is not None and body.purpose == "login":
        otp.issue(body.identifier, "login", user_id=user["user_id"])
    return {"accepted": True, "expires_in": get_config_service().require("otp.expiry_seconds")}


@router.post("/auth/otp/verify", operation_id="verifyOtp")
def verify_otp(body: OtpVerify, response: Response, settings: Settings = Depends(get_settings)):
    user = service.find_user(body.identifier)
    result = get_otp_service().verify_latest(body.identifier, "login", body.code) if body.purpose == "login" \
        else OtpResult.NOT_FOUND
    if user is None or result != OtpResult.OK:
        raise HTTPException(401, "Invalid or expired code")
    return service.token_response(user, settings, response)


@dev_router.post("/auth/dev-login", operation_id="devLogin")
def dev_login(body: DevLoginRequest, response: Response, settings: Settings = Depends(get_settings)):
    """DEV AND TEST ONLY. A token for any role that exists in the role data."""
    if body.role not in service.known_roles():
        raise HTTPException(422, f"Unknown role: {body.role}")
    user = service.user_by_role(body.role) or {"user_id": f"u-{body.role}", "role": body.role, "name": f"Dev {body.role}"}
    return service.token_response(user, settings, response)


router.include_router(admin_router)
