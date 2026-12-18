"""Audit log writer. Every config change, approval and undoable action goes through here."""
from dataclasses import dataclass
from typing import Protocol


@dataclass
class AuditEntry:
    actor: str
    action: str
    entity: str | None = None
    before: dict | None = None
    after: dict | None = None
    inverse_op: dict | None = None  # how to undo it, if undoable


class AuditWriter(Protocol):
    def write(self, entry: AuditEntry) -> None: ...


class MemoryAuditWriter:
    """For tests and dev without a database."""

    def __init__(self):
        self.entries: list[AuditEntry] = []

    def write(self, entry: AuditEntry) -> None:
        self.entries.append(entry)
