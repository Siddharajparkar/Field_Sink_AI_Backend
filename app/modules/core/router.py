"""Core module: runtime config for the app, config admin, admin users, certifications, contacts."""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.config_service import InvalidValueError, UnknownKeyError
from app.core.contract import contract_roles, guard
from app.core.deps import get_config_service
from app.core.fixtures import NOW, cursor_param, limit_param, load, paginate
from app.core.security import Claims

PUT_CONFIG_ROLES = contract_roles("putConfigValue")
router = APIRouter(tags=["config", "admin"])


class ConfigUpdate(BaseModel):
    value: Any
    reason: str | None = None


@router.get("/config/runtime", operation_id="getRuntimeConfig", dependencies=guard("getRuntimeConfig"))
def get_runtime_config():
    config = get_config_service()
    flags = {k.removeprefix("flags."): bool(config.get(k)) for k in config.specs if k.startswith("flags.")}
    limit_keys = ("images.max_upload_mb", "review.deadline_hours")
    return {"flags": flags, "languages": config.get("languages.supported") or [],
            "limits": {k: config.get(k) for k in limit_keys if config.get(k) is not None}}


@router.get("/admin/config/{key}", operation_id="getConfigValue", dependencies=guard("getConfigValue"))
def get_config_value(key: str):
    try:
        return {**get_config_service().describe(key), "updated_at": NOW}
    except UnknownKeyError as exc:
        raise HTTPException(404, f"Unknown config key: {key}") from exc


@router.put("/admin/config/{key}", operation_id="putConfigValue")
def put_config_value(key: str, body: ConfigUpdate, claims: Claims = Depends(PUT_CONFIG_ROLES)):
    config = get_config_service()
    try:
        stored = config.set(key, body.value, actor=claims.sub, reason=body.reason)
    except UnknownKeyError as exc:
        raise HTTPException(404, f"Unknown config key: {key}") from exc
    except InvalidValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"key": key, "value": stored.value, "version": stored.version, "updated_at": NOW}


# ---- admin: users, certifications, contacts (answer from fixtures in Phase 0) ----
@router.get("/admin/users", operation_id="listUsers", dependencies=guard("listUsers"))
def list_users(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate([{k: v for k, v in u.items() if k != "password_hash"} for u in load("users")], limit, cursor)


@router.post("/admin/users", operation_id="createUser", status_code=201, dependencies=guard("createUser"))
def create_user(body: dict):
    return {"user_id": "u-new", "role": body.get("role", "customer"), "name": body.get("name", "New user"),
            "email": body.get("email"), "phone": body.get("phone"), "permissions": []}


@router.put("/admin/users/{id}", operation_id="updateUser", dependencies=guard("updateUser"))
def update_user(id: str, body: dict):
    return {"user_id": id, "role": body.get("role", "customer"), "name": body.get("name", "User"),
            "email": body.get("email"), "phone": body.get("phone"), "permissions": []}


def _certifications() -> list[dict]:
    return [{"cert_id": f"cert-{e['engineer_id']}-{m}", "engineer_id": e["engineer_id"], "model_id": m,
             "expires_on": "2027-12-31"} for e in load("engineers") for m in e["skills"]]


@router.get("/admin/certifications", operation_id="listCertifications", dependencies=guard("listCertifications"))
def list_certifications(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate(_certifications(), limit, cursor)


@router.post("/admin/certifications", operation_id="createCertification", status_code=201,
             dependencies=guard("createCertification"))
def create_certification(body: dict):
    return {"cert_id": "cert-new", **body}


@router.put("/admin/certifications/{id}", operation_id="updateCertification", dependencies=guard("updateCertification"))
def update_certification(id: str, body: dict):
    return {"cert_id": id, **body}


@router.get("/admin/contacts", operation_id="listContacts", dependencies=guard("listContacts"))
def list_contacts(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    return paginate(load("contacts"), limit, cursor)


@router.post("/admin/contacts", operation_id="createContact", status_code=201, dependencies=guard("createContact"))
def create_contact(body: dict):
    return {"contact_id": "ct-new", **body}


@router.put("/admin/contacts/{id}", operation_id="updateContact", dependencies=guard("updateContact"))
def update_contact(id: str, body: dict):
    return {"contact_id": id, **body}
