"""Reads the API contract (C1) so routes take their allowed roles from it, not from a copy in code."""
from functools import lru_cache
from pathlib import Path

import yaml

from app.core.security import require_roles

ROOT = Path(__file__).resolve().parents[2]
OPENAPI_PATH = ROOT / "contracts" / "openapi" / "fieldserve.v1.yaml"
HTTP_METHODS = ("get", "post", "put", "patch", "delete")


@lru_cache
def load_openapi() -> dict:
    return yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))


@lru_cache
def operations() -> dict[str, dict]:
    """operationId -> {method, path, roles}"""
    out = {}
    for path, item in load_openapi()["paths"].items():
        for method in HTTP_METHODS:
            if method in item:
                op = item[method]
                out[op["operationId"]] = {"method": method.upper(), "path": path, "roles": op.get("x-roles", [])}
    return out


def roles_for(operation_id: str) -> list[str]:
    return operations()[operation_id]["roles"]


def contract_roles(operation_id: str):
    """Dependency that enforces the roles the contract lists for this operation."""
    return require_roles(*roles_for(operation_id))


def guard(operation_id: str) -> list:
    """For a route: dependencies=guard("listTickets")"""
    from fastapi import Depends

    return [Depends(contract_roles(operation_id))]
