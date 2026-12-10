"""Small helpers shared by tests."""
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.core.audit import MemoryAuditWriter
from app.core.config_service import ConfigService, MemoryConfigStore, load_registry

ROOT = Path(__file__).resolve().parents[1]


def database_url_for_role(database_url: str, role: str, password: str = "x") -> str:
    """Keep the database connection options while switching to a test role."""
    conninfo = conninfo_to_dict(database_url)
    conninfo.update(user=role, password=password)
    return make_conninfo(**conninfo)


class Clock:
    """A clock the test moves by hand. Works as seconds (config) or datetime."""

    def __init__(self):
        self.seconds = 0.0
        self.start = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)

    def monotonic(self) -> float:
        return self.seconds

    def now(self) -> datetime:
        return self.start + timedelta(seconds=self.seconds)

    def advance(self, seconds: float) -> None:
        self.seconds += seconds


def make_config(clock: Clock | None = None, store: MemoryConfigStore | None = None, **initial):
    """A config service on the real registry file, with an in-memory store."""
    clock = clock or Clock()
    store = store or MemoryConfigStore()
    audit = MemoryAuditWriter()
    service = ConfigService(load_registry(ROOT / "config" / "registry.yaml"), store, audit, clock=clock.monotonic)
    for key, value in initial.items():
        service.set(key.replace("__", "."), value, actor="test")
    audit.entries.clear()
    return service, store, audit


def to_jsonschema(node):
    """OpenAPI 3.0 'nullable' is not JSON Schema. Convert it (returns a copy)."""
    import copy

    node = copy.deepcopy(node)

    def walk(n):
        if isinstance(n, dict):
            if n.pop("nullable", False) and isinstance(n.get("type"), str):
                n["type"] = [n["type"], "null"]
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)

    walk(node)
    return node


def register_real_adapters():
    """Stand-ins that are not Fakes, so the production profile can start in tests."""
    from app.providers import registry

    for port in registry.PORTS:
        registry.register(port, "real_test", lambda: object(), is_fake=False)
    return {port: "real_test" for port in registry.PORTS}


def unregister_real_adapters():
    from app.providers import registry

    for port in registry.PORTS:
        registry.unregister(port, "real_test")


def run_alembic(url: str, *args: str):
    env = {**os.environ, "DATABASE_URL": url}
    return subprocess.run([sys.executable, "-m", "alembic", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, check=False)
