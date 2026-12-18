"""No reranking: the search order is kept. The default, so nothing changes until a reranker is chosen."""

IS_FAKE = True


class KeepOrder:
    def rerank(self, question: str, hits: list, top_k: int, product_id: str | None = None) -> list:
        return list(hits)[:top_k]


def create() -> KeepOrder:
    return KeepOrder()
