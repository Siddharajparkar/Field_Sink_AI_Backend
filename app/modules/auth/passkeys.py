"""Passkeys: the second step after the password (WebAuthn, no third-party service).

Setting auth.passkey_mode: off (password only), optional (a user who has registered a passkey must use it) or required
(everyone; a user with none registers one first). After a good password the login answers with a short-lived "mfa
token" instead of the session; the passkey screen trades it for options, the browser's authenticator signs them, and
verify returns the session. A step token is spent once.
"""
import json
import logging
import uuid
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import jwt
from fastapi import HTTPException, Response
from sqlalchemy import text
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    UserVerificationRequirement,
)

from app.core.deps import get_config_service, get_engine
from app.core.security import signing_secret
from app.core.settings import Settings
from app.modules.auth import service

log = logging.getLogger(__name__)
_memory: dict[str, dict] = {}  # credential_id -> row, without a database
_spent: set[str] = set()


def _config(key: str):
    return get_config_service().require(key)


MODES = ("off", "optional", "required")


def mode() -> str:
    chosen = str(_config("auth.passkey_mode"))
    if chosen not in MODES:  # a typo must never switch the second step off by accident
        raise HTTPException(503, f"auth.passkey_mode must be one of: {', '.join(MODES)}")
    return chosen


# ---------------- storage ----------------
def credentials_of(user_id: str) -> list[dict]:
    if engine := get_engine():
        with engine.connect() as conn:
            rows = conn.execute(text("SELECT credential_id, public_key, sign_count FROM app.passkeys WHERE user_id = :u"),
                                {"u": user_id}).all()
        return [{"credential_id": r.credential_id, "public_key": bytes(r.public_key), "sign_count": r.sign_count} for r in rows]
    return [c for c in _memory.values() if c["user_id"] == user_id]


def _save(user_id: str, credential_id: str, public_key: bytes, sign_count: int, name: str | None) -> None:
    if engine := get_engine():
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO app.passkeys (credential_id, user_id, public_key, sign_count, name) "
                              "VALUES (:c, :u, :k, :n, :name)"),
                         {"c": credential_id, "u": user_id, "k": public_key, "n": sign_count, "name": name})
    else:
        _memory[credential_id] = {"credential_id": credential_id, "user_id": user_id, "public_key": public_key,
                                  "sign_count": sign_count}


def _touch(credential_id: str, sign_count: int) -> None:
    if engine := get_engine():
        with engine.begin() as conn:
            conn.execute(text("UPDATE app.passkeys SET sign_count = :n, last_used_at = now() WHERE credential_id = :c"),
                         {"n": sign_count, "c": credential_id})
    elif credential_id in _memory:
        _memory[credential_id]["sign_count"] = sign_count


def _spend(step_id: str) -> bool:
    """True the first time a step token is used."""
    if engine := get_engine():
        with engine.begin() as conn:
            return bool(conn.execute(text("INSERT INTO app.passkey_steps (step_id) VALUES (:s) ON CONFLICT DO NOTHING"),
                                     {"s": step_id}).rowcount)
    if step_id in _spent:
        return False
    _spent.add(step_id)
    return True


# ---------------- tokens ----------------
def _sign(settings: Settings, typ: str, user_id: str, minutes: int, **extra) -> str:
    return jwt.encode({"typ": typ, "sub": user_id, "jti": uuid.uuid4().hex,
                       "exp": datetime.now(UTC) + timedelta(minutes=minutes), **extra},
                      signing_secret(settings), algorithm="HS256")


def _read(settings: Settings, token: str, kind: str) -> dict:
    try:
        data = jwt.decode(token, signing_secret(settings), algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "This step has expired. Sign in again.") from exc
    if data.get("typ") != kind:
        raise HTTPException(401, "Wrong token type")
    return data


# ---------------- login: is a second step needed? ----------------
def second_step(user: dict, settings: Settings) -> dict | None:
    """None: the password is enough. Otherwise what the login answers instead of the session."""
    chosen = mode()
    if chosen == "off":
        return None
    has = bool(credentials_of(user["user_id"]))
    if chosen == "optional" and not has:
        return None
    minutes = int(_config("auth.passkey_step_minutes"))
    return {"mfa_required": True, "enroll": not has,
            "mfa_token": _sign(settings, "mfa", user["user_id"], minutes)}


# ---------------- the two steps of the ceremony ----------------
def _user(user_id: str) -> dict:
    user = service.get_user(user_id)
    if user is None:
        raise HTTPException(401, "Unknown user")
    return user


def _relying_party(settings: Settings, origin: str | None = None) -> tuple[str, str, list[str]]:
    """(site name, display name, the web addresses the sign-in page may be opened from).

    Outside production, a page opened on localhost at any port is accepted, so a dev server that picked another port
    (5175 because 5173 was busy) still works. In production only the addresses in auth.passkey_origins count."""
    rp_id, rp_name, origins = str(_config("auth.passkey_rp_id")), str(_config("auth.passkey_rp_name")), list(_config("auth.passkey_origins"))
    if settings.app_profile != "production" and origin and rp_id == "localhost" and origin not in origins:
        parts = urlsplit(origin)
        if parts.scheme in ("http", "https") and parts.hostname == "localhost":
            origins.append(origin)
    return rp_id, rp_name, origins


def reset(user_id: str) -> int:
    """Forget every passkey of this person; at the next sign-in they register a new one. How many were removed."""
    if engine := get_engine():
        with engine.begin() as conn:
            return conn.execute(text("DELETE FROM app.passkeys WHERE user_id = :u"), {"u": user_id}).rowcount
    gone = [k for k, c in _memory.items() if c["user_id"] == user_id]
    for k in gone:
        del _memory[k]
    return len(gone)


def begin(settings: Settings, mfa_token: str, origin: str | None = None) -> dict:
    data = _read(settings, mfa_token, "mfa")
    user = _user(data["sub"])
    rp_id, rp_name, _ = _relying_party(settings, origin)
    existing = credentials_of(user["user_id"])
    minutes = int(_config("auth.passkey_step_minutes"))
    if existing:
        options = generate_authentication_options(
            rp_id=rp_id, user_verification=UserVerificationRequirement.PREFERRED,
            allow_credentials=[PublicKeyCredentialDescriptor(id=base64url_to_bytes(c["credential_id"])) for c in existing])
        kind = "authenticate"
    else:
        options = generate_registration_options(
            rp_id=rp_id, rp_name=rp_name, user_id=user["user_id"].encode(),
            user_name=user.get("email") or user["user_id"], user_display_name=user.get("name"),
            authenticator_selection=AuthenticatorSelectionCriteria(user_verification=UserVerificationRequirement.PREFERRED))
        kind = "register"
    step = _sign(settings, "passkey_step", user["user_id"], minutes, kind=kind, challenge=bytes_to_base64url(options.challenge))
    return {"step_token": step, "kind": kind, "options": json.loads(options_to_json(options))}


def finish(settings: Settings, step_token: str, credential: dict, response: Response, cookie: str,
           origin: str | None = None) -> dict:
    data = _read(settings, step_token, "passkey_step")
    if not _spend(data["jti"]):
        raise HTTPException(401, "This step was already used. Sign in again.")
    user = _user(data["sub"])
    rp_id, _, origins = _relying_party(settings, origin)
    challenge = base64url_to_bytes(data["challenge"])
    try:
        if data["kind"] == "register":
            proof = verify_registration_response(credential=credential, expected_challenge=challenge,
                                                 expected_rp_id=rp_id, expected_origin=origins)
            _save(user["user_id"], bytes_to_base64url(proof.credential_id), proof.credential_public_key,
                  proof.sign_count, credential.get("name"))
        else:
            mine = {c["credential_id"]: c for c in credentials_of(user["user_id"])}
            used = mine.get(credential.get("id"))
            if used is None:
                raise HTTPException(401, "This passkey is not registered for this account")
            proof = verify_authentication_response(credential=credential, expected_challenge=challenge,
                                                   expected_rp_id=rp_id, expected_origin=origins,
                                                   credential_public_key=used["public_key"],
                                                   credential_current_sign_count=used["sign_count"])
            _touch(used["credential_id"], proof.new_sign_count)
    except HTTPException:
        raise
    except Exception as exc:  # a bad signature, wrong origin, a repeated counter: all the same answer to the caller
        log.warning("passkey refused for %s: %s: %s (expected rp_id=%s, origins=%s)", user["user_id"],
                    type(exc).__name__, exc, rp_id, origins)  # the reason is for the log, never for the caller
        raise HTTPException(401, "The passkey could not be checked") from exc
    return service.token_response(user, settings, response, cookie)
