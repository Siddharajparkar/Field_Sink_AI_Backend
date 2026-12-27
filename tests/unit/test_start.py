"""The server must not keep services that were built before the database address was known."""
import os

from app import __main__ as start
from app.core import deps
from app.core.settings import get_settings
from scripts import localdb


def test_services_built_while_preparing_are_forgotten(monkeypatch):
    for name in ("DATABASE_URL", "DATABASE_URL_INGEST", "ADMIN_DATABASE_URL", "APP_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    seen = {}

    def prepare(reseed=False):
        get_settings.cache_clear()
        deps.reset_deps()
        assert deps.get_engine() is None  # as happens when settings are read during the first load
        return None, {"DATABASE_URL": "postgresql+psycopg://app:x@127.0.0.1:1/x"}, "ready"

    monkeypatch.setattr(localdb, "load_env_file", lambda: None)
    monkeypatch.setattr(localdb, "start", prepare)
    monkeypatch.setattr(start.uvicorn, "run", lambda *a, **k: seen.update(engine=deps.get_engine()))
    try:
        assert start.main([]) == 0
        assert seen["engine"] is not None
    finally:
        os.environ.pop("DATABASE_URL", None)  # main() set it; monkeypatch would put it back
        get_settings.cache_clear()
        deps.reset_deps()


def test_demo_values_are_set_for_what_was_never_stored_and_never_over_what_the_lead_set():
    from app.core.audit import MemoryAuditWriter
    from app.core.config_service import build_config_service
    from app.core.config_service.store import MemoryConfigStore

    store = MemoryConfigStore()
    config = build_config_service(str(localdb.ROOT / "config" / "registry.yaml"), store, MemoryAuditWriter())
    assert config.get("flags.learning_enabled") is False  # the registry default is off
    localdb.apply_demo_config(config, store)
    assert config.get("flags.learning_enabled") is True and config.get("auth.lockout_minutes") == 15
    config.set("flags.learning_enabled", False, "lead")
    config.set("approval.cost_threshold", 5, "lead")
    localdb.apply_demo_config(config, store)  # the next start
    assert config.get("flags.learning_enabled") is False and config.get("approval.cost_threshold") == 5


def test_setup_only_prepares_the_database_and_does_not_start_the_server(monkeypatch):
    for name in ("DATABASE_URL", "DATABASE_URL_INGEST", "ADMIN_DATABASE_URL", "APP_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    calls = []
    monkeypatch.setattr(localdb, "load_env_file", lambda: None)
    monkeypatch.setattr(localdb, "start", lambda reseed=False: (None, {"DATABASE_URL": "postgresql+psycopg://app:x@127.0.0.1:1/x"}, "ready"))
    monkeypatch.setattr(start.uvicorn, "run", lambda *a, **k: calls.append("served"))
    try:
        assert start.main(["--setup-only"]) == 0
        assert calls == []  # the first setup on the VM must end, not keep serving
    finally:
        os.environ.pop("DATABASE_URL", None)
        get_settings.cache_clear()
        deps.reset_deps()


def test_the_passkey_step_is_set_back_to_off_at_every_start():
    from app.core.audit import MemoryAuditWriter
    from app.core.config_service import build_config_service
    from app.core.config_service.store import MemoryConfigStore

    store = MemoryConfigStore()
    config = build_config_service(str(localdb.ROOT / "config" / "registry.yaml"), store, MemoryAuditWriter())
    config.set("auth.passkey_mode", "required", "lead")
    localdb.apply_demo_config(config, store)
    assert config.get("auth.passkey_mode") == "off"
