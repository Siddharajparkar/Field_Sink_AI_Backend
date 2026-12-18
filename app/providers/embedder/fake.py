"""Fake embedder: same text always gives the same vector, with the same size as kb.chunks.embedding (1536)."""
import hashlib
import math

IS_FAKE = True
DIMENSIONS = 1536


class FakeEmbedder:
    dimensions = DIMENSIONS

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._one(t) for t in texts]

    def _one(self, text: str) -> list[float]:
        raw = b""
        counter = 0
        while len(raw) < self.dimensions:  # sha256 in counter mode gives as many bytes as needed
            raw += hashlib.sha256(f"{counter}:{text}".encode()).digest()
            counter += 1
        vec = [b - 127.5 for b in raw[: self.dimensions]]
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


def create() -> FakeEmbedder:
    return FakeEmbedder()
