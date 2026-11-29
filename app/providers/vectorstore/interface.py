"""VectorStore port: the search index (Azure AI Search in production)."""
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

    def delete(self, ids: list[str]) -> None: ...
