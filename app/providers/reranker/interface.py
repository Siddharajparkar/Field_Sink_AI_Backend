"""Reranker port: put the found passages in a better order for the question (K11, C-7).

It gets more passages than will be used (the search fetches a wider pool) and returns at most `top_k`, best first.
It may drop a passage (a near-copy of a better one) but never adds one, so it cannot widen what the caller may read.
"""
from typing import Protocol


class RerankerPort(Protocol):
    def rerank(self, question: str, hits: list, top_k: int, product_id: str | None = None) -> list: ...
