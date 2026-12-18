"""VectorStore port: vector and keyword search over knowledge chunks (PostgreSQL pgvector, decision D-019)."""
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class VectorDoc:
    id: str  # chunk id: doc:section:chunk
    vector: list[float]
    fields: dict = field(default_factory=dict)  # text, acl_role, product_id, doc_type, ...


@dataclass(frozen=True)
class VectorHit:
    id: str
    score: float
    fields: dict


class VectorStorePort(Protocol):
    def upsert(self, docs: list[VectorDoc]) -> None: ...

    def search(self, vector: list[float], top_k: int = 5, filters: dict | None = None) -> list[VectorHit]: ...

    def search_keyword(self, query: str, top_k: int = 5, filters: dict | None = None) -> list[VectorHit]:
        """Keyword (full-text) search. The retrieval module fuses this with search() for hybrid results."""

    def delete(self, ids: list[str]) -> None: ...
