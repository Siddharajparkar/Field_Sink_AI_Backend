"""Fake embedder: same text always gives the same small vector."""
import hashlib
import math

IS_FAKE = True


class FakeEmbedder:
    dimensions = 8

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(t) for t in texts]

    def _one(self, text: str) -> list[float]:
        raw = hashlib.sha256(text.encode("utf-8")).digest()[: self.dimensions]
        vec = [b - 127.5 for b in raw]
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


def create() -> FakeEmbedder:
    return FakeEmbedder()
