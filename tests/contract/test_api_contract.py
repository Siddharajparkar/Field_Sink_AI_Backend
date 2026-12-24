"""Contract test: every endpoint in contracts/openapi/fieldserve.v1.yaml must exist, answer with a
declared status and a body that matches its schema, and obey the roles the contract lists.

It reads the contract file, so a NEW endpoint added to the file but not built makes it FAIL.
"""
import json

import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

from app.core import deps
from app.core.contract import load_openapi, operations
from app.core.module_loader import API_PREFIX
from app.core.settings import Settings
from app.main import create_app
from app.providers import registry
from tests.support import to_jsonschema

SPEC = load_openapi()
COMPONENTS = to_jsonschema(SPEC["components"])
ROLES = ["customer", "engineer", "lead"]

PATH_VALUES = {
    "/tickets/{id}": "t-1", "/tickets/{id}/timeline": "t-1", "/tickets/{id}/feedback": "t-1",
    "/engineer/jobs/{id}/visit-pack": "wo-1", "/engineer/jobs/{id}/start": "wo-1", "/engineer/jobs/{id}/hand-back": "wo-1", "/engineer/jobs/{id}/hold": "wo-1", "/engineer/jobs/{id}/resume": "wo-1",
    "/jobs/{id}/notes": "wo-1", "/kb/documents/{id}/reingest": "man-x100", "/jobs/{id}/draft-log": "wo-1", "/jobs/{id}/confirm-log": "wo-1",
    "/jobs/{id}/request-review": "wo-1", "/jobs/{id}/review": "wo-1", "/jobs/{id}/fix-failed": "wo-1",
    "/admin/config/{key}": "review.deadline_hours", "/kb/sections/{chunk_id}": "man-x100:4.2:0",
}
BODIES = {
    "putConfigValue": {"value": 24},
    "reviewJob": {"stars": 5, "fixed": True},
    "login": {"email": "not-registered@example.invalid"},
    "devLogin": {"role": "customer"},
    "syncBatch": {"items": [{"op_id": "o1", "type": "note", "payload": {}}]},
}

def _tiny_png() -> bytes:
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (4, 4), (200, 30, 30)).save(out, format="PNG")
    return out.getvalue()


# multipart operations: role -> (form fields, files). Each role gets a ticket it may use in the fixtures.
UPLOAD_TICKET_BY_ROLE = {"customer": "t-1", "engineer": "t-2"}
MULTIPART = {
    "createUpload": lambda role: ({"ticket_id": UPLOAD_TICKET_BY_ROLE.get(role, "t-1")},
                                  {"file": ("photo.png", _tiny_png(), "image/png")}),
}

@pytest.fixture
def client():
    deps.reset_deps()
    registry.reset_instances()
    return TestClient(create_app(settings=Settings(app_profile="dev")))


def token(client, role):
    r = client.post(f"{API_PREFIX}/auth/dev-login", json={"role": role})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def token_for_operation(client, op_id, role):
    if op_id == "reviewJob" and role == "customer":
        r = client.post(f"{API_PREFIX}/auth/login",
                        json={"identifier": "placeholder2@example.invalid", "password": "fieldserve-dev"})
        assert r.status_code == 200, r.text
        return r.json()["access_token"]
    return token(client, role)


def resolve(node):
    while isinstance(node, dict) and "$ref" in node and node["$ref"].startswith("#/components/responses/"):
        node = SPEC["components"]["responses"][node["$ref"].rsplit("/", 1)[1]]
    return node


def example(schema):
    if "$ref" in schema:
        return example(SPEC["components"]["schemas"][schema["$ref"].rsplit("/", 1)[1]])
    if "allOf" in schema:
        merged = {}
        for part in schema["allOf"]:
            merged.update(example(part))
        return merged
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if kind == "object":
        props = schema.get("properties", {})
        return {name: example(props[name]) for name in schema.get("required", [])}
    if kind == "array":
        return []
    if kind == "integer":
        return schema.get("minimum", 1)
    if kind == "number":
        return 1.0
    if kind == "boolean":
        return True
    if schema.get("format") == "date-time":
        return "2026-11-29T00:00:00Z"
    if schema.get("format") == "date":
        return "2026-11-29"
    return "x"


def validate(instance, schema_ref):
    wrapper = {"$ref": schema_ref, "components": COMPONENTS}
    errors = list(Draft202012Validator(wrapper).iter_errors(instance))
    assert not errors, errors[0].message


def request_for(client, op_id, role=None, with_token=True):
    info = operations()[op_id]
    path = PATH_VALUES.get(info["path"], "x-1")
    url = API_PREFIX + info["path"].replace("{id}", path).replace("{key}", path).replace("{chunk_id}", path)
    spec_op = SPEC["paths"][info["path"]][info["method"].lower()]
    headers = {}
    if with_token and spec_op.get("security") is None and info["roles"]:
        headers["Authorization"] = f"Bearer {token_for_operation(client, op_id, role or info['roles'][0])}"
    kwargs = {"headers": headers}
    body = spec_op.get("requestBody")
    if body and "multipart/form-data" in body["content"]:
        kwargs["data"], kwargs["files"] = MULTIPART[op_id](role or (info["roles"] or [None])[0])
    elif body:
        schema = body["content"]["application/json"]["schema"]
        kwargs["json"] = BODIES.get(op_id, example(schema))
    return client.request(info["method"], url, **kwargs), spec_op


OP_IDS = sorted(operations())


@pytest.mark.parametrize("op_id", OP_IDS)
def test_endpoint_answers_with_declared_status_and_schema(client, op_id):
    resp, spec_op = request_for(client, op_id)
    declared = {int(code): resolve(r) for code, r in spec_op["responses"].items()}
    assert resp.status_code in declared, f"{op_id}: got {resp.status_code}, contract declares {sorted(declared)}"
    content_type = resp.headers.get("content-type", "")
    if resp.status_code == 204:
        return
    if content_type.startswith("application/problem+json"):
        validate(resp.json(), "#/components/schemas/Problem")
    elif content_type.startswith("text/event-stream"):
        events = [block for block in resp.text.split("\n\n") if block.strip()]
        assert events, f"{op_id}: empty stream"
        for block in events:
            fields = dict(line.split(": ", 1) for line in block.splitlines())
            validate({"event": fields["event"], "data": json.loads(fields["data"])}, "#/components/schemas/SseEvent")
    else:
        schema = declared[resp.status_code]["content"]["application/json"]["schema"]
        validate(resp.json(), schema["$ref"])


def app_routes(app):
    """(METHOD, path) of everything the app really serves, read from its own OpenAPI document."""
    out = set()
    for path, item in app.openapi()["paths"].items():
        for method in item:
            out.add((method.upper(), path.removeprefix(API_PREFIX) if path.startswith(API_PREFIX) else path))
    return out


def test_every_endpoint_in_the_contract_is_implemented(client):
    have = app_routes(client.app)
    missing = [f"{i['method']} {i['path']}" for i in operations().values() if (i["method"], i["path"]) not in have]
    assert not missing, f"in the contract file but not implemented: {missing}"


def test_no_undocumented_endpoints(client):
    documented = {(i["method"], i["path"]) for i in operations().values()}
    extra = sorted(app_routes(client.app) - documented)
    assert not extra, f"implemented but not in the contract file (add them to C1): {extra}"


def is_refusal(resp):
    """True when the call was refused for its token or role (not for its body, for example a wrong code)."""
    if resp.status_code == 403:
        return True
    return resp.status_code == 401 and "token" in resp.json().get("detail", "")


@pytest.mark.parametrize("op_id", [o for o in OP_IDS if operations()[o]["roles"]
                                   and "security" not in SPEC["paths"][operations()[o]["path"]][operations()[o]["method"].lower()]])
def test_roles_follow_the_contract(client, op_id):
    allowed = operations()[op_id]["roles"]
    resp, _ = request_for(client, op_id, with_token=False)
    assert resp.status_code == 401 and "token" in resp.json()["detail"], f"{op_id}: no token must give 401"
    outsider = next((r for r in ROLES if r not in allowed), None)
    if outsider:
        resp, _ = request_for(client, op_id, role=outsider)
        assert resp.status_code == 403, f"{op_id}: role {outsider} must give 403"
    for role in allowed:
        resp, _ = request_for(client, op_id, role=role)
        assert not is_refusal(resp), f"{op_id}: role {role} was refused"


def test_dev_login_for_each_role_and_me(client):
    for role in ROLES:
        access = token(client, role)
        me = client.get(f"{API_PREFIX}/me", headers={"Authorization": f"Bearer {access}"}).json()
        assert me["role"] == role and me["permissions"]
    assert client.post(f"{API_PREFIX}/auth/dev-login", json={"role": "nope"}).status_code == 422


def test_dev_login_is_not_mounted_in_production():
    ports = register = None
    from tests.support import register_real_adapters, unregister_real_adapters

    try:
        ports = register_real_adapters()
        app = create_app(settings=Settings(app_profile="production", adapters=ports, jwt_secret="j", database_url="postgresql://x"))
    finally:
        unregister_real_adapters()
    paths = set(app.openapi()["paths"])
    assert f"{API_PREFIX}/auth/dev-login" not in paths
    assert f"{API_PREFIX}/auth/login" in paths and register is None
    assert TestClient(app).post(f"{API_PREFIX}/auth/dev-login", json={"role": "lead"}).status_code == 404
