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
