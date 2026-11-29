"""Fake vector store: in memory, cosine similarity, equality filters."""
import math

from app.providers.vectorstore.interface import VectorDoc, VectorHit

IS_FAKE = True


class FakeVectorStore:
    def __init__(self):
        self.docs: dict[str, VectorDoc] = {}

    def upsert(self, docs: list[VectorDoc]) -> None:
        for d in docs:
            self.docs[d.id] = d  # same id replaces: a re-run changes nothing

    def search(self, vector: list[float], top_k: int = 5, filters: dict | None = None) -> list[VectorHit]:
        hits = []
        for d in self.docs.values():
            if filters and any(d.fields.get(k) != v for k, v in filters.items()):
                continue
            hits.append(VectorHit(d.id, self._cosine(vector, d.vector), d.fields))
        return sorted(hits, key=lambda h: h.score, reverse=True)[:top_k]

    def delete(self, ids: list[str]) -> None:
        for i in ids:
            self.docs.pop(i, None)

    @staticmethod
    def _cosine(a: list[float], b: list[float]) -> float:
        na = math.sqrt(sum(x * x for x in a)) or 1.0
        nb = math.sqrt(sum(x * x for x in b)) or 1.0
        return sum(x * y for x, y in zip(a, b, strict=False)) / (na * nb)


def create() -> FakeVectorStore:
    return FakeVectorStore()
