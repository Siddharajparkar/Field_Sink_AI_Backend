import ast
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

ROOT = Path(__file__).resolve().parents[2]


def test_health_ok():
    client = TestClient(create_app())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_errors_are_rfc7807():
    client = TestClient(create_app())
    r = client.get("/does-not-exist")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert {"type", "title", "status", "instance"} <= body.keys()


def test_router_discovery_mounts_throwaway_module(tmp_path, monkeypatch):
    # A throwaway module lives only in the test folder: proves main.py needs no edit.
    pkg = tmp_path / "throwaway_modules"
    (pkg / "demo").mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "demo" / "__init__.py").write_text("")
    (pkg / "demo" / "router.py").write_text(
        "from fastapi import APIRouter\n"
        "router = APIRouter()\n"
        "@router.get('/demo-ping')\n"
        "def ping():\n    return {'pong': True}\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    client = TestClient(create_app(module_packages=("app.modules", "throwaway_modules")))
    assert client.get("/api/v1/demo-ping").json() == {"pong": True}
    sys.modules.pop("throwaway_modules", None)


def _foundation_files() -> list[Path]:
    text = (ROOT / "docs" / "FOUNDATION.md").read_text(encoding="utf-8")
    paths = re.findall(r"^- `([^`]+)`$", text, flags=re.MULTILINE)
    files = []
    for p in paths:
        target = ROOT / p
        if p.endswith("/"):
            files += list(target.rglob("*.py"))
        elif target.suffix == ".py":
            files.append(target)
    return files


def test_foundation_never_imports_modules():
    files = _foundation_files()
    assert files, "FOUNDATION.md lists no python files"
    bad = []
    for f in files:
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            if any(n == "app.modules" or n.startswith("app.modules.") for n in names):
                bad.append(str(f.relative_to(ROOT)))
    assert not bad, f"foundation files import domain modules: {bad}"


def test_cors_allows_the_vite_dev_server_with_credentials_and_nobody_else():
    from app.core.settings import Settings

    client = TestClient(create_app(settings=Settings(app_profile="dev")))
    ok = client.options("/api/v1/me", headers={"Origin": "http://localhost:5173",
                                              "Access-Control-Request-Method": "GET"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert ok.headers["access-control-allow-credentials"] == "true"
    other = client.options("/api/v1/me", headers={"Origin": "http://evil.example",
                                                 "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in other.headers


def test_cors_is_off_in_production_unless_configured():
    from app.core.settings import Settings
    from tests.support import register_real_adapters, unregister_real_adapters

    try:
        ports = register_real_adapters()
        base = {"app_profile": "production", "adapters": ports, "jwt_secret": "j", "database_url": "postgresql://x"}
        off = TestClient(create_app(settings=Settings(**base)))
        on = TestClient(create_app(settings=Settings(**base, cors_origins=["https://app.example.com"])))
    finally:
        unregister_real_adapters()
    probe = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"}
    assert "access-control-allow-origin" not in off.options("/api/v1/me", headers=probe).headers
    allowed = on.options("/api/v1/me", headers={**probe, "Origin": "https://app.example.com"})
    assert allowed.headers["access-control-allow-origin"] == "https://app.example.com"


def test_the_backend_serves_the_built_frontend_as_one_server(tmp_path):
    from app.core.settings import Settings

    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>APP</html>", encoding="utf-8")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    client = TestClient(create_app(settings=Settings(app_profile="dev", frontend_dist=str(tmp_path))))
    assert "APP" in client.get("/").text
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert "APP" in client.get("/lead/board").text  # the app's own route still works after a reload
    assert client.get("/health").json() == {"status": "ok"}  # the API wins over the app
    missing = client.get("/api/v1/nope")
    assert missing.status_code == 404 and missing.headers["content-type"].startswith("application/problem+json")


def test_no_frontend_folder_means_no_catch_all_route():
    from app.core.settings import Settings

    assert TestClient(create_app(settings=Settings(app_profile="dev"))).get("/lead/board").status_code == 404
