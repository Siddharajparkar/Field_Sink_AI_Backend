"""Where config values are kept. Versioned: every change adds a history row."""
import json
import uuid
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import Engine, text


@dataclass(frozen=True)
class StoredValue:
    value: object
    version: int


class ConfigStore(Protocol):
    def load_all(self) -> dict[str, StoredValue]: ...

    def save(self, key: str, value: object, version: int, actor: str, reason: str | None) -> None: ...


class MemoryConfigStore:
    def __init__(self):
        self.values: dict[str, StoredValue] = {}
        self.history: list[dict] = []

    def load_all(self) -> dict[str, StoredValue]:
        return dict(self.values)

    def save(self, key, value, version, actor, reason):
        self.values[key] = StoredValue(value, version)
        self.history.append({"key": key, "value": value, "version": version, "actor": actor, "reason": reason})


class PgConfigStore:
    """app.config_values (current) and app.config_history (every change)."""

    def __init__(self, engine: Engine):
        self.engine = engine

    def load_all(self) -> dict[str, StoredValue]:
        with self.engine.connect() as conn:
            rows = conn.execute(text("SELECT key, value, version FROM app.config_values WHERE scope = 'global'"))
            return {r.key: StoredValue(r.value, r.version) for r in rows}

    def save(self, key, value, version, actor, reason):
        payload = json.dumps(value)
        with self.engine.begin() as conn:
            conn.execute(
                text("INSERT INTO app.config_values (key, scope, value, version, updated_by) "
                     "VALUES (:k, 'global', CAST(:v AS jsonb), :ver, :actor) "
                     "ON CONFLICT (key, scope) DO UPDATE SET value = EXCLUDED.value, "
                     "version = EXCLUDED.version, updated_by = EXCLUDED.updated_by, updated_at = now()"),
                {"k": key, "v": payload, "ver": version, "actor": actor})
            conn.execute(
                text("INSERT INTO app.config_history (history_id, key, scope, value, version, changed_by, reason) "
                     "VALUES (:id, :k, 'global', CAST(:v AS jsonb), :ver, :actor, :reason)"),
                {"id": uuid.uuid4().hex, "k": key, "v": payload, "ver": version, "actor": actor, "reason": reason})
