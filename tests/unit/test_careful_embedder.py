"""The Copilot's embedder wrapper: one call per text, and a short failure is tried again (K9)."""
import pytest

from app.providers.embedder.careful import CarefulEmbedder
from app.providers.embedder.fake import FakeEmbedder


class Flaky:
    dimensions = 3

    def __init__(self, failures):
        self.failures = failures
        self.asked = 0

    def embed(self, texts):
        self.asked += 1
        if self.asked <= self.failures:
            raise ConnectionError("the service is busy")
        return [[1.0, 0.0, 0.0] for _ in texts]


def test_the_same_text_is_embedded_once():
    embedder = CarefulEmbedder(FakeEmbedder())
    first = embedder.embed(["belt stopped"])
    assert embedder.embed(["belt stopped"]) == first and embedder.calls == 1
    embedder.embed(["belt stopped", "a new text"])
    assert embedder.calls == 2


def test_a_short_failure_is_tried_again_with_growing_waits():
    waits = []
    embedder = CarefulEmbedder(Flaky(failures=2), retries=2, first_wait=0.5, sleep=waits.append)
    assert embedder.embed(["x"]) == [[1.0, 0.0, 0.0]]
    assert waits == [0.5, 1.0]


def test_it_gives_up_after_the_retries():
    embedder = CarefulEmbedder(Flaky(failures=5), retries=1, sleep=lambda s: None)
    with pytest.raises(ConnectionError):
        embedder.embed(["x"])
    assert embedder.calls == 2
