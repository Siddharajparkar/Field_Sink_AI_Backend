"""Shared services, built once. Postgres when DATABASE_URL is set, memory otherwise (dev, tests)."""
from functools import lru_cache
from pathlib import Path

from app.core.audit import AuditWriter, MemoryAuditWriter
from app.core.audit.pg import PgAuditWriter
from app.core.config_service import (
    ConfigService,
    MemoryConfigStore,
    PgConfigStore,
    build_config_service,
)
from app.core.settings import get_settings
from app.db.session import make_engine

ROOT = Path(__file__).resolve().parents[2]


@lru_cache
def get_engine():
    url = get_settings().database_url
    return make_engine(url) if url else None


@lru_cache
def get_audit_writer() -> AuditWriter:
    engine = get_engine()
    return PgAuditWriter(engine) if engine else MemoryAuditWriter()


@lru_cache
def get_config_service() -> ConfigService:
    engine = get_engine()
    store = PgConfigStore(engine) if engine else MemoryConfigStore()
    path = Path(get_settings().config_registry_path)
    return build_config_service(str(path if path.is_absolute() else ROOT / path), store, get_audit_writer())


def reset_deps() -> None:
    """For tests: forget every shared service."""
    for fn in (get_engine, get_audit_writer, get_config_service):
        fn.cache_clear()
