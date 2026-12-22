"""Config service: typed values with bounds, versioned, hot reload, audited.

Nobody hard-codes a business value: ask the service. A value changed in the store (by any
process) is seen here within `reload_seconds` (never more than 60) without a restart.
"""
import os
import time
from collections.abc import Callable

from app.core.audit import AuditEntry, AuditWriter
from app.core.config_service.registry_file import (
    ConfigNotSetError,
    KeySpec,
    UnknownKeyError,
    load_registry,
    parse_env,
    validate_value,
)
from app.core.config_service.store import ConfigStore, StoredValue

MAX_RELOAD_SECONDS = 60


class ConfigService:
    def __init__(self, specs: dict[str, KeySpec], store: ConfigStore, audit: AuditWriter,
                 reload_seconds: float | None = None, clock: Callable[[], float] = time.monotonic):
        self.specs = specs
        self.store = store
        self.audit = audit
        default_reload = specs["config.reload_seconds"].default if "config.reload_seconds" in specs else 60
        self.reload_seconds = min(reload_seconds or default_reload, MAX_RELOAD_SECONDS)
        self._clock = clock
        self._cache: dict[str, StoredValue] = {}
        self._loaded_at: float | None = None
        # developer settings come from the server's environment (.env) and win over anything stored
        self.from_env = {key: parse_env(spec, os.environ[spec.env_name]) for key, spec in specs.items()
                         if spec.developer_only and os.environ.get(spec.env_name)}

    def _spec(self, key: str) -> KeySpec:
        if key not in self.specs:
            raise UnknownKeyError(key)
        return self.specs[key]

    def _refresh(self, force: bool = False) -> None:
        now = self._clock()
        if force or self._loaded_at is None or now - self._loaded_at >= self.reload_seconds:
            self._cache = self.store.load_all()
            self._loaded_at = now

    def get(self, key: str):
        spec = self._spec(key)
        if key in self.from_env:
            return self.from_env[key]
        self._refresh()
        stored = self._cache.get(key)
        return stored.value if stored else spec.default

    def version(self, key: str) -> int:
        self._spec(key)
        self._refresh()
        stored = self._cache.get(key)
        return stored.version if stored else 0

    def require(self, key: str):
        """Like get, but raises if there is no value and no default (a TODO-M1 key)."""
        value = self.get(key)
        if value is None:
            raise ConfigNotSetError(f"{key} has no default and has not been set (TODO-M1)")
        return value

    def set(self, key: str, value, actor: str, reason: str | None = None) -> StoredValue:
        spec = self._spec(key)
        validate_value(spec, value)
        self._refresh(force=True)
        before = self._cache.get(key)
        before_value = before.value if before else spec.default
        new = StoredValue(value, (before.version if before else 0) + 1)
        self.store.save(key, value, new.version, actor, reason)
        self._cache[key] = new
        self.audit.write(AuditEntry(
            actor=actor, action="config.set", entity=key,
            before={"value": before_value, "version": before.version if before else 0},
            after={"value": value, "version": new.version},
            inverse_op={"op": "config.set", "key": key, "value": before_value}))
        return new

    def describe(self, key: str) -> dict:
        return {"key": key, "value": self.get(key), "version": self.version(key)}


def build_config_service(registry_path: str, store: ConfigStore, audit: AuditWriter, **kw) -> ConfigService:
    return ConfigService(load_registry(registry_path), store, audit, **kw)
