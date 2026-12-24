"""Admin APIs: users and engineer certifications. Mounted by the auth router."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.core.audit import AuditEntry
from app.core.contract import contract_roles, guard
from app.core.deps import get_audit_writer
from app.core.fixtures import cursor_param, limit_param, paginate
from app.core.security import Claims
from app.modules.auth import passkeys, service
from app.modules.auth.pg_store import Duplicate
from app.modules.auth.rbac import require_permission

ADMIN_USERS = "admin.users"
RESET_ROLES = contract_roles("resetPasskeys")
router = APIRouter(tags=["admin"])


def admin(operation_id: str) -> list:
    return [*guard(operation_id), Depends(require_permission(ADMIN_USERS))]


class UserWrite(BaseModel):
    name: str
    role: str
    email: str | None = None
    phone: str | None = None
    active: bool = True


class CertificationWrite(BaseModel):
    engineer_id: str
    model_id: str
    expires_on: date


def _check_role(role: str) -> None:
    if role not in service.known_roles():
        raise HTTPException(422, f"Unknown role: {role}")


def _save(call, *args, **kwargs) -> dict:
    try:
        return call(*args, **kwargs)
    except Duplicate as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/admin/users", operation_id="listUsers", dependencies=admin("listUsers"))
def list_users(role: str | None = Query(None), limit: int = Depends(limit_param),
               cursor: str | None = Depends(cursor_param)):
    users = [u for u in service.all_users() if role is None or u["role"] == role]
    return paginate([service.me_view(u) for u in users], limit, cursor)


@router.post("/admin/users", operation_id="createUser", status_code=201, dependencies=admin("createUser"))
def create_user(body: UserWrite):
    _check_role(body.role)
    return service.me_view(_save(service.save_user, body.model_dump()))


@router.put("/admin/users/{id}", operation_id="updateUser", dependencies=admin("updateUser"))
def update_user(id: str, body: UserWrite):
    if service.get_user(id) is None:
        raise HTTPException(404, f"Unknown user: {id}")
    _check_role(body.role)
    return service.me_view(_save(service.save_user, body.model_dump(exclude_unset=True), user_id=id))


@router.delete("/admin/users/{id}/passkeys", operation_id="resetPasskeys", dependencies=admin("resetPasskeys"))
def reset_passkeys(id: str, claims: Claims = Depends(RESET_ROLES)):
    """The person lost the device that holds their passkey: they register a new one at the next sign-in."""
    if service.get_user(id) is None:
        raise HTTPException(404, f"Unknown user: {id}")
    removed = passkeys.reset(id)
    get_audit_writer().write(AuditEntry(actor=claims.sub, action="auth.passkeys_reset", entity=id, before={"passkeys": removed},
                                        after={"passkeys": 0}, inverse_op=None))
    return {"user_id": id, "removed": removed}


@router.get("/admin/certifications", operation_id="listCertifications", dependencies=admin("listCertifications"))
def list_certifications(engineer_id: str | None = Query(None), valid_only: bool = Query(False),
                        limit: int = Depends(limit_param), cursor: str | None = Depends(cursor_param)):
    today = date.today()
    certs = [c for c in service.all_certifications()
             if (engineer_id is None or c["engineer_id"] == engineer_id)
             and (not valid_only or date.fromisoformat(str(c["expires_on"])) >= today)]
    return paginate(certs, limit, cursor)


@router.post("/admin/certifications", operation_id="createCertification", status_code=201,
             dependencies=admin("createCertification"))
def create_certification(body: CertificationWrite):
    return _save(service.save_certification, body.model_dump(mode="json"))


@router.put("/admin/certifications/{id}", operation_id="updateCertification",
            dependencies=admin("updateCertification"))
def update_certification(id: str, body: CertificationWrite):
    if service.get_certification(id) is None:
        raise HTTPException(404, f"Unknown certification: {id}")
    return _save(service.save_certification, body.model_dump(mode="json"), cert_id=id)
