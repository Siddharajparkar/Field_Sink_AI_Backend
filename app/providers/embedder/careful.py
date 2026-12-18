"""An embedder for one question: it remembers what it already embedded, and retries a short failure.

The Copilot searches the proven cases (tier 2) and then the manuals (tier 3) with the same text. With this wrapper
the text is embedded once (K9, C-2). A short error of the embedding service is tried again after a growing wait, the
same way the ingestion pipeline does it (C-4).
"""
import logging
import time

log = logging.getLogger(__name__)


class CarefulEmbedder:
    def __init__(self, embedder, retries: int = 2, first_wait: float = 0.5, sleep=time.sleep):
        self.embedder = embedder
        self.dimensions = getattr(embedder, "dimensions", 0)
        self.retries = retries
        self.first_wait = first_wait
        self.sleep = sleep
        self.remembered = {}
        self.calls = 0  # how many times the real embedder was asked, for tests and the trace

    def embed(self, texts: list[str]) -> list[list[float]]:
        missing = [t for t in dict.fromkeys(texts) if t not in self.remembered]
        if missing:
            for text_, vector in zip(missing, self._embed_with_retries(missing), strict=True):
                self.remembered[text_] = vector
        return [self.remembered[t] for t in texts]

    def _embed_with_retries(self, texts: list[str]) -> list[list[float]]:
        attempt = 0
        while True:
            self.calls += 1
            try:
                return self.embedder.embed(texts)
            except Exception:
                if attempt >= self.retries:
                    raise
                wait = self.first_wait * 2 ** attempt
                log.warning("embedding failed, trying again in %.1f s", wait)
                self.sleep(wait)
                attempt += 1
