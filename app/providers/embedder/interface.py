"""Embedder port: text to vectors (vectors live in Azure AI Search, never in Postgres)."""
from typing import Protocol


class EmbedderPort(Protocol):
    dimensions: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...
