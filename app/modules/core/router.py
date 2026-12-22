"""Core module: runtime config for the app, config admin, contacts."""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text

from app.core.config_service import InvalidValueError, UnknownKeyError
from app.core.contract import contract_roles, guard
from app.core.deps import get_config_service, get_engine
from app.core.fixtures import cursor_param, limit_param, load, paginate
from app.core.security import Claims
from app.modules.core import contacts

PUT_CONFIG_ROLES = contract_roles("putConfigValue")
router = APIRouter(tags=["config", "admin"])


class ConfigUpdate(BaseModel):
    value: Any
    reason: str | None = None


@router.get("/config/runtime", operation_id="getRuntimeConfig", dependencies=guard("getRuntimeConfig"))
def get_runtime_config():
    config = get_config_service()
    flags = {k.removeprefix("flags."): bool(config.get(k)) for k in config.specs if k.startswith("flags.")}
    limit_keys = ("images.max_upload_mb", "review.deadline_hours", "learning.min_successes_to_activate",
                  "learning.probation_days", "learning.demote_after_failures", "learning.demote_failure_rate")
    return {"flags": flags, "languages": config.get("languages.supported") or [],
            "limits": {k: config.get(k) for k in limit_keys if config.get(k) is not None}}


def _changed_at(key: str) -> dict:
    """When the value was last saved. Nothing for a value nobody has changed (it still comes from the registry)."""
    if (engine := get_engine()) is None:
        return {}
    with engine.connect() as conn:
        at = conn.execute(text("SELECT updated_at FROM app.config_values WHERE key = :k AND scope = 'global'"),
                          {"k": key}).scalar()
    return {"updated_at": at.isoformat()} if at else {}


def _refuse_developer_setting(key: str) -> None:
    """Model names, AI prices and budgets belong to the developer who runs the server, not to the client."""
    spec = get_config_service().specs.get(key)
    if spec and spec.developer_only:
        raise HTTPException(403, f"{key} is a developer setting: set {spec.env_name} on the server")


@router.get("/admin/config/{key}", operation_id="getConfigValue", dependencies=guard("getConfigValue"))
def get_config_value(key: str):
    _refuse_developer_setting(key)
    try:
        return {**get_config_service().describe(key), **_changed_at(key)}
    except UnknownKeyError as exc:
        raise HTTPException(404, f"Unknown config key: {key}") from exc


@router.put("/admin/config/{key}", operation_id="putConfigValue")
def put_config_value(key: str, body: ConfigUpdate, claims: Claims = Depends(PUT_CONFIG_ROLES)):
    _refuse_developer_setting(key)
    config = get_config_service()
    try:
        stored = config.set(key, body.value, actor=claims.sub, reason=body.reason)
    except UnknownKeyError as exc:
        raise HTTPException(404, f"Unknown config key: {key}") from exc
    except InvalidValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {"key": key, "value": stored.value, "version": stored.version, **_changed_at(key)}


# ---- admin: contacts. Users and certifications live in auth. ----
def _contact(call):
    try:
        return call()
    except contacts.Invalid as exc:
        raise HTTPException(422, str(exc)) from exc
    except contacts.NotFound as exc:
        raise HTTPException(404, str(exc)) from exc

@router.get("/admin/contacts", operation_id="listContacts", dependencies=guard("listContacts"))
def list_contacts(limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    if engine := get_engine():
        return paginate(contacts.all_contacts(engine), limit, cursor)
    return paginate(load("contacts"), limit, cursor)


@router.post("/admin/contacts", operation_id="createContact", status_code=201, dependencies=guard("createContact"))
def create_contact(body: dict):
    if engine := get_engine():
        return _contact(lambda: contacts.create(engine, body))
    return {"contact_id": "ct-new", **body}


@router.put("/admin/contacts/{id}", operation_id="updateContact", dependencies=guard("updateContact"))
def update_contact(id: str, body: dict):
    if engine := get_engine():
        return _contact(lambda: contacts.update(engine, id, body))
    return {"contact_id": id, **body}
