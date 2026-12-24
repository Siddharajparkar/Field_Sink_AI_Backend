"""Change drills (master plan Part 4.7). Each drill adds a small throwaway thing and proves it works.

A drill FAILS if any existing foundation file had to change. The foundation paths come from
docs/FOUNDATION.md. (There is no git commit yet, so the check compares file hashes before and after.
New files are allowed: adding a file is how an extension point works.)
Drill (e), a new role with a screen, is a frontend drill. Its backend side, a new role as data, is
tests/unit/test_auth_flows.py::test_a_new_role_is_data_not_code.
"""
import hashlib
import re
import shutil
import sys
from contextlib import contextmanager

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient

from app.core.audit import MemoryAuditWriter
from app.core.config_service import ConfigService, MemoryConfigStore, StoredValue, load_registry
from app.core.module_loader import API_PREFIX
from app.core.settings import Settings
from app.core.startup_guard import StartupError
from app.main import create_app
from app.modules.agents import registry as graph_registry
from app.providers import registry as provider_registry
from app.providers.llm.fake import FakeLLM
from tests.support import ROOT, Clock


def foundation_snapshot() -> dict[str, str]:
    text = (ROOT / "docs" / "FOUNDATION.md").read_text(encoding="utf-8")
    snapshot = {}
    for entry in re.findall(r"^- `([^`]+)`$", text, flags=re.MULTILINE):
        target = ROOT / entry
        files = [p for p in target.rglob("*") if p.is_file()] if entry.endswith("/") else [target]
        for f in files:
            if "__pycache__" not in f.parts and f.is_file():
                snapshot[str(f.relative_to(ROOT))] = hashlib.sha256(f.read_bytes()).hexdigest()
    return snapshot


@contextmanager
def drill():
    """Fails the drill if an existing foundation file changed or vanished."""
    before = foundation_snapshot()
    yield
    after = foundation_snapshot()
    changed = sorted(p for p in before if after.get(p) != before[p])
    assert not changed, f"DRILL FAILED: foundation files changed: {changed}"


# ---------------- (a) a new endpoint in a new module ----------------
def test_drill_a_new_endpoint_in_a_new_module(tmp_path, monkeypatch):
    pkg = tmp_path / "drill_modules"
    (pkg / "widgets").mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "widgets" / "__init__.py").write_text("")
    (pkg / "widgets" / "router.py").write_text(
        "from fastapi import APIRouter\nrouter = APIRouter()\n"
        "@router.get('/widgets')\ndef widgets():\n    return {'widgets': []}\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    with drill():
        client = TestClient(create_app(module_packages=("app.modules", "drill_modules")))
        assert client.get(f"{API_PREFIX}/widgets").json() == {"widgets": []}
        assert client.get("/health").status_code == 200
    sys.modules.pop("drill_modules", None)


# ---------------- (b) a new table and migration, up and down, on a scratch database ----------------
def _alembic_config(migrations, url):
    cfg = Config()
    cfg.set_main_option("script_location", str(migrations))
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))  # a socket path on Linux is %-encoded
    return cfg


def test_drill_b_new_table_and_migration(scratch_db, tmp_path):
    migrations = tmp_path / "migrations"
    shutil.copytree(ROOT / "app" / "db" / "migrations", migrations, ignore=shutil.ignore_patterns("__pycache__"))
    head = ScriptDirectory.from_config(_alembic_config(migrations, scratch_db)).get_current_head()
    (migrations / "versions" / "9999_drill_widgets.py").write_text(
        'import sqlalchemy as sa\nfrom alembic import op\n\n'
        f'revision = "drill"\ndown_revision = "{head}"\n'
        'branch_labels = None\ndepends_on = None\n\n\ndef upgrade():\n'
        '    op.create_table("drill_widgets", sa.Column("widget_id", sa.Text, primary_key=True), schema="app")\n\n\n'
        'def downgrade():\n    op.drop_table("drill_widgets", schema="app")\n', encoding="utf-8")
    from scripts import db_init

    with psycopg.connect(scratch_db, autocommit=True) as conn:
        for stmt in db_init.statements({r: "x" for r in db_init.ROLES}):
            conn.execute(stmt)
    cfg = _alembic_config(migrations, scratch_db)

    def has_table():
        with psycopg.connect(scratch_db) as conn:
            return conn.execute("SELECT to_regclass('app.drill_widgets')").fetchone()[0] is not None

    with drill():
        command.upgrade(cfg, "head")
        assert has_table()
        command.downgrade(cfg, head)
        assert not has_table()


# ---------------- (c) a new config key ----------------
def test_drill_c_new_config_key_reads_changes_without_restart_and_is_audited(tmp_path):
    registry_copy = tmp_path / "registry.yaml"
    registry_copy.write_text(
        (ROOT / "config" / "registry.yaml").read_text(encoding="utf-8")
        + "  drill.new_limit:\n    {type: integer, min: 1, max: 10, default: 3, owner: M1}\n", encoding="utf-8")
    clock, store, audit = Clock(), MemoryConfigStore(), MemoryAuditWriter()
    with drill():
        svc = ConfigService(load_registry(registry_copy), store, audit, clock=clock.monotonic)
        assert svc.get("drill.new_limit") == 3  # the default, no code written
        svc.set("drill.new_limit", 7, actor="drill")
        store.values["drill.new_limit"] = StoredValue(9, 2)  # another process changes it
        clock.advance(60)
        assert svc.get("drill.new_limit") == 9  # seen without a restart
        assert audit.entries[0].entity == "drill.new_limit"


# ---------------- (d) a new Notifier adapter, selected by config ----------------
def test_drill_d_new_notifier_adapter_selected_by_config():
    adapter_file = ROOT / "app" / "providers" / "notifier" / "drill_email.py"
    adapter_file.write_text(
        'IS_FAKE = False\n\n\nclass DrillEmailNotifier:\n    def send(self, message):\n        return "sent"\n\n\n'
        "def create():\n    return DrillEmailNotifier()\n", encoding="utf-8")
    try:
        with drill():
            provider_registry.reset_instances()
            chosen = Settings(adapters={"notifier": "drill_email"})
            assert type(provider_registry.get_adapter("notifier", chosen)).__name__ == "DrillEmailNotifier"
            # production: the new adapter is allowed, a Fake still refuses to start
            from tests.support import register_real_adapters, unregister_real_adapters

            ports = register_real_adapters()
            try:
                prod = {"app_profile": "production", "jwt_secret": "j", "database_url": "postgresql://x"}
                create_app(settings=Settings(adapters={**ports, "notifier": "drill_email"}, **prod))
                with pytest.raises(StartupError):
                    create_app(settings=Settings(adapters={**ports, "notifier": "fake"}, **prod))
            finally:
                unregister_real_adapters()
    finally:
        adapter_file.unlink(missing_ok=True)
        provider_registry.reset_instances()
        sys.modules.pop("app.providers.notifier.drill_email", None)


# ---------------- (f) a new graph ----------------
def test_drill_f_new_graph_is_one_folder_and_one_registry_entry(tmp_path, monkeypatch):
    pkg = tmp_path / "drill_graphs" / "drill"
    pkg.mkdir(parents=True)
    (tmp_path / "drill_graphs" / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (pkg / "graph.py").write_text(
        "from app.modules.agents.nodes.shell import build_shell\n\n\n"
        "def build(llm, checkpointer=None):\n    return build_shell('drill', ['only'], llm, checkpointer)\n")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setitem(graph_registry.GRAPHS, "drill", "drill_graphs.drill.graph")  # the one registry line
    with drill():
        graph = graph_registry.get_graph("drill", llm=FakeLLM())
        assert graph.invoke({"input": "hello"})["output"] == "FAKE-LLM: hello"
