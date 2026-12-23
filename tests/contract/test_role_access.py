"""Every operation refuses every role its contract entry does not list (task 580)."""
import re
from datetime import timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from app.core.security import Claims, make_token
from app.core.settings import Settings, get_settings
from app.main import create_app

CONTRACT = yaml.safe_load((Path(__file__).parents[2] / "contracts/openapi/fieldserve.v1.yaml").read_text("utf-8"))
ROLES = ("customer", "engineer", "lead", "admin")
CASES = [(method.upper(), path, role)
         for path, item in CONTRACT["paths"].items() for method, op in item.items()
         if isinstance(op, dict) and op.get("x-roles") and path not in ("/auth/login", "/auth/refresh", "/auth/dev-login", "/auth/passkey/options", "/auth/passkey/verify")  # open: they sign in
         for role in ROLES if role not in op["x-roles"]]


@pytest.fixture(scope="module")
def client():
    settings = Settings(environment="test", jwt_secret="x" * 32)
    app = create_app(settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app, raise_server_exceptions=False) as running:
        yield running


@pytest.mark.parametrize("method,path,role", CASES)
def test_wrong_role_is_refused(client, method, path, role):
    claims = Claims(sub="u", role=role, name="n", customer_id="c", engineer_id="e")
    token = make_token(client.app.state.settings, claims, "access", timedelta(minutes=5))
    response = client.request(method, "/api/v1" + re.sub(r"\{[^}]+\}", "x", path),
                              headers={"Authorization": f"Bearer {token}", "Idempotency-Key": "k"})
    assert response.status_code == 403, response.text
